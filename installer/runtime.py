"""Session-scoped environment and health probes. No global configuration is changed."""
from __future__ import annotations

import os
from pathlib import Path
import re

from language import msg
from packages import ASSETS, HERE, ROOT, run, sha

FAST_SHA = "9aa21b3110e36abf5f892118d3e97871cbfdd41aedb4f000e0ed1f53d7e9ea08"
PROFILES = ("core", "full")
SKILLS = ("pcb-design-workflow", "kicad-mcp", "pcb-schematic", "pcb-placement", "pcb-routing",
          "pcb-current-check", "pcb-verify", "pcb-fab-export")
SCRIPTS = ROOT / "skills/pcb-design-workflow/scripts"


def clean_env():
    env = dict(os.environ)
    for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "NODE_OPTIONS", "NODE_PATH",
                "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS"):
        env.pop(key, None)
    env.update(PYTHONNOUSERSITE="1", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    return env


def kicad_env(bin_dir):
    env = clean_env()
    env["KICAD_CLI"] = str(bin_dir / "kicad-cli.exe")
    env["PATH"] = str(bin_dir) + os.pathsep + env["PATH"]
    for var, folder in (("SYMBOL", "symbols"), ("FOOTPRINT", "footprints"),
                        ("3DMODEL", "3dmodels"), ("TEMPLATE", "template")):
        lib = bin_dir.parent / "share/kicad" / folder
        if lib.is_dir():
            env.setdefault(f"KICAD10_{var}_DIR", str(lib))
    return env


def valid_kicad(path):
    if not all((path / name).is_file() for name in ["kicad-cli.exe", "python.exe"]):
        return False
    env = kicad_env(path)
    cli = run([env["KICAD_CLI"], "version"], env=env, timeout=35)
    result = run([path / "python.exe", "-I", "-B", "-c",
                  "import pcbnew,sys,struct,pip; print(sys.version_info[:2],struct.calcsize('P'),pcbnew.GetBuildVersion())"],
                 env=env, timeout=45)
    return bool(re.search(r"(?m)^10\.0\.", cli) and "(3, 11) 8 10.0." in result)


def session_env(state):
    env = kicad_env(Path(state["bin"]))
    env.update(PCB_SKILL_ROOT=str(ROOT), PCB_SKILL_TOOLS=state["tools"], KICAD_PYTHON=state["python"],
               KICAD_MCP_SERVER=state["server"], FASTROUTE_EXE=state["fast"],
               FREEROUTING_JAR=state["jar"], FREEROUTING_JAVA=state["java"],
               JAVA_HOME=str(Path(state["java"]).parent.parent))
    if state.get("font"):
        env["PCB_SKILL_FONT"] = state["font"]
    paths = [Path(state[key]).parent for key in ("python", "node", "java")]
    env["PATH"] = os.pathsep.join([*map(str, paths), env["PATH"]])
    return env


def check_links(state):
    bad = []
    for name in SKILLS:
        link = Path(state["skills"]) / name
        if not link.is_junction() or not (link / "SKILL.md").is_file() or\
                link.resolve() != (ROOT / "skills" / name).resolve():
            bad.append(name)
    if bad:
        raise ValueError(msg("技能注册不完整 ", "Incomplete skill registration ") + ", ".join(bad))
    return "8/8"


def require(value, message):
    if not value:
        raise ValueError(message)


def doctor(state, *, links=True, review=False):
    env = session_env(state)
    tools = Path(state["tools"])
    items = []
    def probe(name, test):
        try:
            result = test()
            require(result, msg(f"{name} 检查没有返回结果", f"{name} check returned no result"))
            items.append({"name": name, "ok": True, "result": str(result)})
            print(f"  [OK] {name}    {result}", flush=True)
        except Exception as e:
            items.append({"name": name, "ok": False, "result": str(e)})
            print(msg(f"  [失败] {name}    {e}", f"  [Failed] {name}    {e}"), flush=True)

    def python(source, *args, extra=None):
        return run([state["python"], "-B", "-c", source, *args],
                   env={**env, **(extra or {})}, cwd=HERE, timeout=180).splitlines()[-1]

    if links:
        probe(msg("技能目录", "Skill directory"), lambda: check_links(state))
    probe("Codex CLI", lambda: run([state["codex"], "--version"], env=clean_env()))
    probe("KiCad CLI", lambda: valid_kicad(Path(state["bin"])) and run([env["KICAD_CLI"], "version"], env=env))
    probe(msg("pcbnew、图形与原理图", "pcbnew, graphics and schematics"), lambda: python(
        "import pcbnew,sexpdata,numpy,PIL,shapely,pymupdf,cairosvg,kipy,skip; "
        "print(pcbnew.GetBuildVersion(), 'NumPy',numpy.__version__,'Shapely',shapely.__version__)"))
    probe(msg("中文报告字体", "Chinese font for reports"), lambda: python(
        "import os; from PIL import ImageFont; print(ImageFont.truetype(os.environ['PCB_SKILL_FONT'],16).getname()[0])"))
    probe("SciPy / PyAMG", lambda: python(
        "import sys; sys.path.insert(0,sys.argv[1]); import scipy,pyamg; print(scipy.__version__,pyamg.__version__)",
        tools / "pcb-dc"))
    probe("FastRoute", lambda: sha(state["fast"]) == FAST_SHA and "0.2.0")
    probe("Freerouting + Java", lambda: sha(state["jar"]) == ASSETS["freerouting"]["sha256"] and
          re.search(r'version "25[."]', run([state["java"], "-version"], env=env)) and "2.6.0 / Java 25")
    probe("Node.js", lambda: run([state["node"], "--version"], env=env))
    probe("KiCad MCP", lambda: run([state["node"], HERE / "probe-mcp.mjs", *(["--start"] if review else [])],
          env=env, timeout=150).splitlines()[-1])
    if state["profile"] == "full":
        probe(msg("信号完整性、热流体、抗扰度", "Signal integrity, thermal flow and immunity"), lambda: python(
            "import sys; sys.path.insert(0,sys.argv[1]); import common,signal_si,cfd3d,immunity; "
            "from PIL import ImageFont; common.font(16); print('scikit-rf / lbmpy / spicelib')", SCRIPTS / "sim"))
        probe("ngspice", lambda: "ngspice-41" in run([tools / "ngspice/Library/bin/ngspice_con.exe", "--version"],
              env=env) and "41")
        fds = tools / "FDS/firemodels/FDS6/bin"
        fenv = dict(env, I_MPI_ROOT=str(fds / "mpi"), PATH=f"{fds};{fds / 'mpi'};{env['PATH']}")
        probe("FDS + Smokeview", lambda: "FDS-6.11.2" in run([fds / "fds_openmp.exe", "-v"], env=fenv) and
              (tools / "FDS/firemodels/SMV6/smokeview.exe").is_file() and "6.11.2 / 6.11.3")
        em = tools / "openEMS"
        def em_version():
            # 0.0.36 prints the version in its no-input usage banner and returns -1.
            banner = run([em / "openEMS.exe"], check=False, env=env)
            return "version v0.0.36" in banner and "Usage: openEMS" in banner and "0.0.36"
        probe("openEMS", em_version)
        probe(msg("独立电磁环境", "Isolated EM environment"), lambda: python(
            "import sys; sys.path.insert(0,sys.argv[1]); import h5py,numpy,scipy; "
            "from CSXCAD import ContinuousStructure; from openEMS import openEMS; "
            "print('NumPy',numpy.__version__,'SciPy',scipy.__version__)", em / "py",
            extra={"OPENEMS_INSTALL_PATH": str(em)}))
    if review:
        probe(msg("六层板 DRC 和引脚复核", "Six-layer DRC and pin checks"), lambda: run([state["python"], ROOT / "tests/check_review.py"],
              env=env, timeout=600).splitlines()[-1])
    return {"ok": all(item["ok"] for item in items), "profile": state["profile"], "checks": items}
