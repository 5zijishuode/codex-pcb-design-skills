"""Provision the Windows x64 PCB toolchain. Run via setup.cmd or install.ps1."""
from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from language import msg
from packages import (ASSETS, WHEELS, ROOT, STATE, Cache, MARK, checked_name, conda, installed, run, sha,
                      stage, unzip, write_json)
from runtime import clean_env, doctor, valid_kicad, FAST_SHA, PROFILES


def registry_installs():
    import winreg
    for hive in [winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE]:
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                                    0, winreg.KEY_READ | view) as top:
                    for i in range(winreg.QueryInfoKey(top)[0]):
                        key = winreg.EnumKey(top, i)
                        if "kicad" not in key.lower():
                            continue
                        with contextlib.suppress(OSError), winreg.OpenKey(top, key) as app:
                            loc = winreg.QueryValueEx(app, "InstallLocation")[0]
                            if loc:
                                yield Path(loc.strip('"')) / "bin"
            except OSError:
                pass


def system_kicad():
    for key in ("KICAD_CLI", "KICAD_PYTHON"):
        if os.getenv(key):
            yield Path(os.environ[key]).parent
    cli = shutil.which("kicad-cli.exe")
    if cli:
        yield Path(cli).parent
    yield from registry_installs()
    for name in ("ProgramW6432", "ProgramFiles", "LOCALAPPDATA"):
        if os.getenv(name):
            for part in ("KiCad", "Programs/KiCad"):
                yield Path(os.environ[name]) / part / "10.0/bin"


def first_matching(candidates, predicate):
    seen = set()
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser().resolve()
        if not path.exists() or path in seen:
            continue
        seen.add(path)
        try:
            if predicate(path):
                return path
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            print(msg(f"  跳过不可用的 {path}  {str(error)[:180]}", f"  Skipping unavailable {path}  {str(error)[:180]}"))
    return None


class Setup:
    def __init__(self, args):
        self.opts = args
        self.cache = Cache(args.cache.resolve(), args.offline)
        state_file = STATE / "runtime.json"
        self.old = json.loads(state_file.read_text("utf-8")) if state_file.is_file() else {}
        tools = args.tools or self.old.get("tools") or os.getenv("PCB_SKILL_TOOLS") or ROOT / "tools"
        self.tools = Path(tools).expanduser().resolve()
        if self.tools in (ROOT, STATE, ROOT / "skills", ROOT / "installer", self.cache.folder):
            raise ValueError(msg("请选择独立的工具目录", "Choose a separate tool folder"))
        self.tools.mkdir(parents=True, exist_ok=True)
        self.full = args.profile == "full"
        self.state = {"version": "1.1.1", "profile": args.profile, "tools": str(self.tools),
                      "skills": str(args.skills.resolve())}
        self.repair = None
        if args.repair:
            target = self.tools / args.repair
            if not (target / MARK).is_file():
                raise ValueError(msg(f"只能重建安装器管理的组件，保留原目录 {target}", f"Only managed components can be repaired. Preserved {target}"))
            if not self.full and args.repair in {"rf", "cfd", "immunity", "openEMS", "FDS", "ngspice"}:
                raise ValueError(msg("修复仿真组件需要 Full 模式", "Simulation repairs require the Full profile"))
            self.repair = target
        self.env = clean_env()
        os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
        self.env.update(PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1")
        self.extractor = None

    def external(self, key, *values):
        if self.opts.isolated:
            return []
        return [self.old.get(key), *values]

    def package(self, folder, keys, required, build, *, extra=None):
        dest = self.tools / folder
        identity = {"assets": [ASSETS[k] for k in keys], "extra": extra}
        if dest != self.repair and installed(dest, identity, required):
            print(msg(f"  已有 {folder}", f"  Reusing {folder}"))
            return dest
        with stage(dest, identity) as new:
            print(msg(f"  正在安装 {folder}", f"  Installing {folder}"))
            build(new, *[self.cache.fetch(k) for k in keys])
            missing = [n for n in required if not (new / n).is_file()]
            if missing:
                raise RuntimeError(msg(f"{folder} 缺少 {missing[0]}", f"{folder} missing {missing[0]}"))
        return dest

    def pick(self, folder, candidates, predicate):
        if self.repair == self.tools / folder:
            return None
        return first_matching(candidates, predicate)

    def nsis(self, target, file, *entries):
        if not self.extractor:
            helper = self.package("7zip", ["7zip"], ["bin/7z.exe", "bin/7z.dll"],
                                  lambda out, data: conda(data, out))
            self.extractor = helper / "bin/7z.exe"
        run([self.extractor, "x", "-y", "-bsp0", "-o" + str(target), file, *entries], timeout=3600)

    def codex(self):
        def unpack(new, file):
            with tarfile.open(file, mode="r|gz") as tar:
                for entry in tar:
                    if entry.isdir():
                        continue
                    if not entry.isfile():
                        raise ValueError(entry.name)
                    dest = new / checked_name(entry.name)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with tar.extractfile(entry) as src, dest.open("xb") as out:
                        shutil.copyfileobj(src, out, 1 << 20)

        exe = "package/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
        local = Path(os.environ["LOCALAPPDATA"]) / "OpenAI/Codex/bin"
        candidates = self.external("codex", shutil.which("codex.exe"), *local.glob("*/codex.exe"))
        candidates.append(self.tools / "codex" / exe)
        path = self.pick("codex", candidates, lambda p: "codex-cli " in run([p, "--version"], env=self.env))
        if not path:
            print(msg("  未找到可用的 Codex CLI，正在安装本地副本。登录由用户完成。", "  Installing a local Codex CLI. Sign in yourself when prompted."))
            path = self.package("codex", ["codex"], [exe], unpack) / exe
        self.state["codex"] = str(path)

    def kicad(self):
        print(msg("[1/5] 检查 KiCad 10、命令行和 pcbnew", "[1/5] Checking KiCad 10, CLI and pcbnew"))
        candidates = [self.tools / "kicad/bin"]
        if not self.opts.isolated:
            candidates.extend([self.old.get("bin"), *system_kicad()])
        path = self.pick("kicad", candidates, valid_kicad)
        if not path:
            print(msg("  未发现兼容版本，正在部署 KiCad 10.0.8 及原理图、封装、三维模型库", "  Installing KiCad 10.0.8 with symbols, footprints and 3D models"))
            path = self.package("kicad", ["kicad"], ["bin/python.exe", "bin/kicad-cli.exe",
                                "share/kicad/symbols/Device.kicad_sym", "share/kicad/schemas/api.v1.schema.json"],
                                lambda new, src: self.nsis(new, src, r"bin\*", r"etc\*", r"lib\*",
                                                           r"share\*", "COPYRIGHT.txt")) / "bin"
            if not valid_kicad(path):
                raise RuntimeError(msg("KiCad 命令行或 pcbnew 不可用", "KiCad CLI or pcbnew unavailable"))
        print(f"  KiCad  {path}")
        self.bin = path
        self.state["bin"] = str(path)
        self.env["PATH"] = str(path) + os.pathsep + self.env["PATH"]

    def wheels(self, name, dest, py=None, extra=()):
        packages = WHEELS[name]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            files = list(pool.map(self.cache.fetch, packages))
        # No dependency resolution or source builds. Only local, digest-verified wheels.
        run([py or self.bin / "python.exe", "-I", "-B", "-m", "pip", "--isolated",
             "--disable-pip-version-check", "install", "--no-index", "--no-deps", "--no-compile",
             "--only-binary=:all:", "--quiet", "--no-warn-script-location", "--ignore-installed",
             "--target", dest, *files, *extra], env=self.env, timeout=1200)

    def core(self):
        print(msg("[2/5] 配置独立 KiCad Python、几何、渲染和多层供电计算", "[2/5] Setting up KiCad Python, geometry, rendering and multilayer power tools"))
        def make_venv(new):
            run([self.bin / "python.exe", "-I", "-B", "-m", "venv", "--without-pip",
                 "--system-site-packages", new], env=self.env)
            self.wheels("core", new / "Lib/site-packages")
        venv = self.package("python", [], ["Scripts/python.exe", "Lib/site-packages/sexpdata.py",
                            "Lib/site-packages/pymupdf/__init__.py", "Lib/site-packages/numpy/__init__.py"],
                            make_venv, extra=[str(self.bin), WHEELS["core"]])
        self.state["python"] = str(venv / "Scripts/python.exe")
        self.package("pcb-dc", [], ["scipy/__init__.py", "pyamg/__init__.py"],
                     lambda new: self.wheels("pcb-dc", new), extra=WHEELS["pcb-dc"])

    def font(self):
        candidates = self.external("font", os.getenv("PCB_SKILL_FONT"),
                                   Path(os.environ["SystemRoot"]) / "Fonts/msyh.ttc",
                                   Path(os.environ["SystemRoot"]) / "Fonts/simhei.ttf")
        font = self.pick("fonts", candidates, lambda p: p.is_file())
        if not font:
            def copy_files(new, otf, license_file):
                shutil.copyfile(otf, new / otf.name)
                shutil.copyfile(license_file, new / license_file.name)
            names = [ASSETS[k]["filename"] for k in ("noto-sc", "noto-license")]
            folder = self.package("fonts", ["noto-sc", "noto-license"], names, copy_files)
            font = folder / names[0]
        self.state["font"] = str(font)

    def routers(self):
        print(msg("[3/5] 检查 FastRoute、Freerouting 和 Java 25", "[3/5] Checking FastRoute, Freerouting and Java 25"))
        fast = self.pick("fastroute-0.2.0", [self.tools / "fastroute-0.2.0/fastroute.exe",
                               *self.external("fast", os.getenv("FASTROUTE_EXE"), shutil.which("fastroute.exe"))],
                              lambda p: sha(p) == FAST_SHA)
        if not fast:
            fast = self.package("fastroute-0.2.0", ["fastroute"], ["fastroute.exe"],
                                lambda new, z: unzip(z, new, strip=True)) / "fastroute.exe"
        saved = self.tools / "kicad-mcp-2.10.0/runtime"
        jar = self.pick("freerouting", [self.tools / "freerouting/freerouting.jar", saved / "freerouting.jar",
                              *self.external("jar", os.getenv("FREEROUTING_JAR"))],
                             lambda p: sha(p) == ASSETS["freerouting"]["sha256"])
        if not jar:
            jar = self.package("freerouting", ["freerouting"], ["freerouting.jar"],
                               lambda new, f: shutil.copyfile(f, new / "freerouting.jar")) / "freerouting.jar"
        home = Path(os.environ["JAVA_HOME"]) / "bin/java.exe" if os.getenv("JAVA_HOME") else None
        java = self.pick("java", [self.tools / "java/bin/java.exe", *saved.glob("*/bin/java.exe"),
                               *self.external("java", os.getenv("FREEROUTING_JAVA"), home, shutil.which("java.exe"))],
                              lambda p: re.search(r'version "25[."]', run([p, "-version"], env=self.env)))
        if not java:
            java = self.package("java", ["temurin"], ["bin/java.exe"],
                                lambda new, z: unzip(z, new, strip=True)) / "bin/java.exe"
        self.state.update(fast=str(fast), java=str(java), jar=str(jar))

    def mcp(self):
        print(msg("[4/5] 检查 Node.js 和 KiCad MCP", "[4/5] Checking Node.js and KiCad MCP"))
        npm = "node_modules/npm/bin/npm-cli.js"
        def valid_node(exe):
            version = run([exe, "--version"], env=self.env)
            return (exe.parent / npm).is_file() and re.match(r"^v(?:22|24|26)\.", version)
        node = self.pick("node", [self.tools / "node/node.exe", *self.external("node", shutil.which("node.exe"))],
                              valid_node)
        if not node:
            node = self.package("node", ["node"], ["node.exe", npm],
                                lambda new, z: unzip(z, new, strip=True)) / "node.exe"
        self.state["node"] = str(node)
        def build(new, file):
            unzip(file, new, strip=True)
            lock = json.loads((new / "package-lock.json").read_text("utf-8"))
            for key, item in lock["packages"].items():
                if key and (not item.get("resolved", "").startswith("https://registry.npmjs.org/") or
                            not item.get("integrity", "").startswith("sha512-")):
                    raise ValueError(msg("拒绝无 npm 来源或完整性信息的包 ", "Rejected npm package with missing source or integrity data ") + key)
            env = {k: v for k, v in self.env.items() if not k.lower().startswith("npm_config_")}
            env.update(PATH=str(node.parent) + os.pathsep + env["PATH"],
                       NPM_CONFIG_USERCONFIG=str(new / "empty.npmrc"),
                       NPM_CONFIG_GLOBALCONFIG=str(new / "global.npmrc"))
            print(msg("  依据上游锁文件安装 npm 依赖并编译 MCP，已禁用安装脚本", "  Installing locked npm dependencies and building MCP with lifecycle scripts disabled"))
            run([node, node.parent / npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund",
                 "--offline" if self.opts.offline else "--prefer-offline", "--cache", self.cache.folder / "npm",
                 "--registry=https://registry.npmjs.org/", "--fetch-retries=2"],
                env=env, cwd=new, timeout=1200)
            run([node, new / "node_modules/typescript/bin/tsc", "--project", new / "tsconfig.json"],
                env=env, cwd=new, timeout=600)
        def valid_server(path):
            root = path.parent.parent
            return (path.name == "index.js" and (root / "python/kicad_interface.py").is_file() and
                    json.loads((root / "package.json").read_text("utf-8")).get("version") == "2.10.0")
        server = self.pick("kicad-mcp-2.10.0", self.external("server", os.getenv("KICAD_MCP_SERVER")), valid_server)
        if not server:
            server = self.package("kicad-mcp-2.10.0", ["mcp"], ["dist/index.js", "python/kicad_interface.py",
                                  "node_modules/@modelcontextprotocol/sdk/package.json"], build) / "dist/index.js"
        self.state["server"] = str(server)

    def simulation(self):
        print(msg("[5/5] 配置电路、信号完整性、热流体、三维电磁和抗扰度分析", "[5/5] Configuring circuits, signal integrity, thermal flow, 3D EM and immunity tools"))
        for group, required in [
            ("rf", ["skrf/__init__.py", "pandas/__init__.py"]),
            ("immunity", ["spicelib/__init__.py", "matplotlib/__init__.py"]),
            ("cfd", ["lbmpy/__init__.py", "numba/__init__.py", "pystencils-local.json"]),
        ]:
            def build(new):
                self.wheels(group, new)
                if group == "cfd":
                    shutil.copyfile(ROOT / "docs/pystencils-local.json", new / "pystencils-local.json")
            self.package(group, [], required, build, extra=WHEELS[group])
        def ng(new, lib, exe):
            conda(lib, new)
            conda(exe, new)
        self.package("ngspice", ["ngspice", "ngspice-exe"],
                     ["Library/bin/ngspice_con.exe", "Library/share/ngspice/scripts/spinit"], ng)
        self.package("FDS", ["fds"], ["firemodels/FDS6/bin/fds_openmp.exe", "firemodels/SMV6/smokeview.exe"],
                     lambda new, file: self.nsis(new, file, r"firemodels\*"))
        def em(new, file):
            unzip(file, new, strip=True)
            bindings = list((new / "python").glob("*-cp311-cp311-win_amd64.whl"))
            if len(bindings) != 2:
                raise ValueError(msg("找不到两套 CPython 3.11 电磁绑定", "Expected two CPython 3.11 EM bindings"))
            self.wheels("openEMS/py", new / "py", extra=bindings)
        self.package("openEMS", ["openems"], ["openEMS.exe", "py/openEMS/__init__.py",
                     "py/CSXCAD/__init__.py", "py/h5py/__init__.py"], em, extra=WHEELS["openEMS/py"])

    def install(self):
        print(msg(f"工具目录  {self.tools}", f"Tools  {self.tools}"))
        print(msg(f"下载缓存  {self.cache.folder}", f"Download cache  {self.cache.folder}"))
        if self.opts.repair == "7zip":
            self.package("7zip", ["7zip"], ["bin/7z.exe", "bin/7z.dll"], lambda out, data: conda(data, out))
        self.codex()
        self.kicad()
        self.core()
        self.font()
        self.routers()
        self.mcp()
        if self.full:
            self.simulation()
        else:
            print(msg("[5/5] Core 模式，略过专项仿真", "[5/5] Core profile selected. Skipping simulation tools"))
        print(msg("运行自检和六层示例板回归测试", "Running self-checks and the six-layer regression test"))
        result = doctor(self.state, links=False, review=True)
        write_json(STATE / "health.json", result)
        if not result["ok"]:
            raise RuntimeError(msg("至少一项检查失败。请查看 .pcb/health.json，处理后再次运行安装。", "Checks failed. Review .pcb/health.json, correct the issue and rerun setup."))
        write_json(STATE / "runtime.json", self.state)


class Tee:
    def __init__(self, stream, log):
        self.stream, self.log = stream, log

    def write(self, msg):
        self.stream.write(msg)
        self.log.write(msg)
        self.flush()

    def flush(self):
        self.stream.flush()
        self.log.flush()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--profile", choices=PROFILES, required=True)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--skills", type=Path, required=True)
    p.add_argument("--tools", type=Path)
    p.add_argument("--repair", choices=["7zip", "codex", "kicad", "python", "pcb-dc", "fonts",
                   "fastroute-0.2.0", "freerouting", "java", "node", "kicad-mcp-2.10.0",
                   "rf", "cfd", "immunity", "ngspice", "FDS", "openEMS"])
    p.add_argument("--offline", action="store_true")
    p.add_argument("--isolated", action="store_true")
    args = p.parse_args()
    STATE.mkdir(exist_ok=True)
    with (STATE / "install.log").open("a", encoding="utf-8") as log,\
            contextlib.redirect_stdout(Tee(sys.stdout, log)):
        print(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')}  Codex PCB 1.1.1  {args.profile}")
        try:
            Setup(args).install()
        except (Exception, KeyboardInterrupt) as e:
            print(msg(f"[未完成] {type(e).__name__}  {e}", f"[Incomplete] {type(e).__name__}  {e}"))
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
