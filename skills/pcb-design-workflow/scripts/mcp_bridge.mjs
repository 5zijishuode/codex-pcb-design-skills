// Keeps one KiCad MCP server process alive and exposes its tools over HTTP on 127.0.0.1, so scripts (mcp.mjs,
// pads.mjs, gnd_graph.mjs --apply ...) and agents whose session started before the server was configured can call them.
//   node mcp_bridge.mjs [port] [--server <KiCAD-MCP-Server/dist/index.js>]
//   port: argument, else $KICAD_BRIDGE_PORT, else 8791 (clients read $KICAD_BRIDGE_PORT too)
// Supply a trusted server with --server or KICAD_MCP_SERVER. No project config is executed.
// Endpoints:
//   GET  /health                          -> {ok, tools, server}
//   GET  /schema?names=a,b                -> description + input schema of each tool
//   POST /call   {name, arguments}        -> {name, ok, text}: the tool's text result
//   POST /batch  [{name, arguments}, ...] -> [{name, ok, text}], stops at the first failure unless ?keep_going=1
// Long calls (autoroute: many minutes): the HTTP server has no request / socket timeout; mcp.mjs uses node:http,
// not fetch (fetch gives up after 300 s without response headers). A result with {"success": false} counts as an error.
// The bridge does not open a project: call open_project with the project's .kicad_pro first (mcp.mjs open does that).
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { createServer } from "node:http";
import { dirname, join, resolve } from "node:path";
import { kicadPython } from "./lib/kproj.mjs";

function takeArg(name) {
  const i = process.argv.indexOf(name);
  if (i < 0) return null;
  const v = process.argv[i + 1];
  process.argv.splice(i, 2);
  return v;
}
const serverArg = takeArg("--server");
if (process.argv.includes("--project")) takeArg("--project");
const port = Number(process.argv[2] || process.env.KICAD_BRIDGE_PORT || 8791);

function serverFromPath(p) {
  const env = {};
  try {
    const py = kicadPython();
    env.KICAD_PYTHON = py;
    const sp = join(dirname(py), "Lib", "site-packages");
    if (process.platform === "win32" && existsSync(sp)) env.PYTHONPATH = sp;
  } catch {}
  return { command: process.execPath, args: [resolve(p)], env, from: p };
}
const sp = serverArg || process.env.KICAD_MCP_SERVER;
if (!sp || !existsSync(sp)) {
  console.error("Supply a trusted KiCad MCP entry point with --server or KICAD_MCP_SERVER");
  process.exit(2);
}
const cfg = serverFromPath(sp);
const cmd = process.execPath;
const child = spawn(cmd, cfg.args || [], {
  env: { ...process.env, ...(cfg.env || {}) },
  stdio: ["pipe", "pipe", "pipe"],
  shell: false,
});
let buf = "";
let nextId = 0;
const pending = new Map();
child.stdout.on("data", (d) => {
  buf += d.toString("utf8");
  let i;
  while ((i = buf.indexOf("\n")) >= 0) {
    const line = buf.slice(0, i).trim();
    buf = buf.slice(i + 1);
    if (!line) continue;
    let msg;
    try {
      msg = JSON.parse(line);
    } catch {
      continue;
    }
    if (msg.id !== undefined && pending.has(msg.id)) {
      pending.get(msg.id)(msg);
      pending.delete(msg.id);
    }
  }
});
child.stderr.on("data", () => {});
child.on("exit", (code) => {
  console.log("kicad MCP server exited", code);
  process.exit(1);
});

const rpc = (method, params) =>
  new Promise((res) => {
    const id = ++nextId;
    pending.set(id, res);
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
  });

await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "kicad-pcb-workflow-bridge", version: "1" } });
child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
const tools = new Map();
for (let cursor; ; ) {
  const r = (await rpc("tools/list", cursor ? { cursor } : {})).result;
  for (const t of r.tools) tools.set(t.name, t);
  if (!(cursor = r.nextCursor)) break;
}

async function callTool(name, args) {
  if (!tools.has(name)) return { name, ok: false, text: `unknown tool ${name}` };
  const r = await rpc("tools/call", { name, arguments: args || {} });
  if (r.error) return { name, ok: false, text: JSON.stringify(r.error) };
  const text = (r.result.content || []).map((c) => (c.type === "text" ? c.text : `[${c.type}]`)).join("\n");
  let ok = !r.result.isError;
  try {
    const j = JSON.parse(text);
    if (j && j.success === false) ok = false;
  } catch {}
  return { name, ok, text };
}

const readBody = (req) =>
  new Promise((res) => {
    let s = "";
    req.on("data", (d) => (s += d));
    req.on("end", () => res(s));
  });

const server = createServer(async (req, res) => {
  if (req.headers.origin || req.headers["sec-fetch-site"] || !["127.0.0.1","localhost"].includes((req.headers.host || "").split(":")[0])) {
    res.writeHead(403);
    res.end("Only local command line clients are accepted.");
    return;
  }
  const url = new URL(req.url, "http://x");
  const send = (obj, code = 200) => {
    res.writeHead(code, { "content-type": "application/json; charset=utf-8" });
    res.end(JSON.stringify(obj));
  };
  try {
    if (url.pathname === "/health") return send({ ok: true, tools: tools.size, server: cfg.from });
    if (url.pathname === "/schema") {
      const names = (url.searchParams.get("names") || "").split(",").filter(Boolean);
      return send(names.map((n) => (tools.has(n) ? { name: n, description: tools.get(n).description, inputSchema: tools.get(n).inputSchema } : { name: n, missing: true })));
    }
    if (url.pathname === "/call") {
      const { name, arguments: args } = JSON.parse(await readBody(req));
      return send(await callTool(name, args));
    }
    if (url.pathname === "/batch") {
      const keepGoing = url.searchParams.get("keep_going") === "1";
      const out = [];
      for (const c of JSON.parse(await readBody(req))) {
        const r = await callTool(c.name, c.arguments);
        out.push(r);
        if (!r.ok && !keepGoing) break;
      }
      return send(out);
    }
    send({ error: "not found" }, 404);
  } catch (e) {
    send({ error: String(e && e.message) }, 500);
  }
});
// no time limit on a request: an autoroute call can run for many minutes
server.requestTimeout = 0;
server.headersTimeout = 0;
server.timeout = 0;
server.keepAliveTimeout = 0;
server.listen(port, "127.0.0.1", () => console.log(`kicad MCP bridge on 127.0.0.1:${port}, ${tools.size} tools (${cfg.from})`));
