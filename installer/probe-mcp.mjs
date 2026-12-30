// Start the pinned local stdio server, await its Python worker, then close it.
// No HTTP bridge, Codex registration or PCB project is needed for this check.
import { dirname, join } from "node:path";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";

const dist = dirname(process.env.KICAD_MCP_SERVER);
const pkg = JSON.parse(readFileSync(join(dist, "..", "package.json"), "utf8"));
if (pkg.version !== "2.10.0") throw Error("KiCad MCP 2.10.0 required");
const { KiCADMcpServer } = await import(pathToFileURL(join(dist, "server.js")));
const server = new KiCADMcpServer(join(dist, "..", "python", "kicad_interface.py"), "error");
if (process.argv.includes("--start")) {
  const deadline = setTimeout(async () => {
    await server.stop();
    console.error("KiCad MCP worker timed out");
    process.exit(1);
  }, 130000);
  try {
    // Resolving startup also waits for a potentially long full symbol-library
    // warm-up. The readiness event is sufficient for a dependency probe.
    let interval;
    const ready = new Promise(resolve => {
      interval = setInterval(() => {
        if (server.readyDetected) resolve();
      }, 100);
    });
    await Promise.race([server.start(), ready]);
    clearInterval(interval);
    if (!server.readyDetected) throw Error("Python worker is not ready");
  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  } finally {
    clearTimeout(deadline);
    await server.stop();
  }
}
if (!process.exitCode) console.log("MCP " + pkg.version + (process.argv.includes("--start") ? " / Python READY" : ""));
process.exit(process.exitCode || 0);
