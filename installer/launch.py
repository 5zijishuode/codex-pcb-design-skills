"""Run only the selected tool with its private environment."""
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from packages import ROOT, STATE
from runtime import SCRIPTS, check_links, doctor, session_env

HELP = """pcb.cmd codex [args]        从当前目录启动检测到的 Codex CLI\npcb.cmd doctor [--review]   检查工具和技能，可选六层板和 MCP 启动测试
pcb.cmd env                 打印本机工具路径（仅供本地诊断）
pcb.cmd review              在临时目录复现六层板审查
pcb.cmd sim --demo          运行基础仿真示例
pcb.cmd sim --config FILE   运行指定仿真
pcb.cmd route BOARD ...     运行自动布线候选生成器
pcb.cmd python SCRIPT ...   使用 KiCad Python 运行脚本
pcb.cmd cli ...             运行 kicad-cli
pcb.cmd node FILE ...       运行本地 Node 脚本
pcb.cmd mcp                 启动 KiCad MCP 标准输入输出服务
pcb.cmd bridge [PORT]       启动本机回环桥接，使用完关闭"""


def main(args):
    path = STATE / "runtime.json"
    if not args or args[0] in ["-h", "--help", "help"]:
        print(HELP)
        return 0
    if not path.is_file():
        print("未找到成功安装记录。请先运行 setup.cmd。", file=sys.stderr)
        return 2
    state = json.loads(path.read_text("utf-8"))
    env = session_env(state)
    action, rest = args[0], args[1:]
    if action == "env":
        print(json.dumps({k: v for k, v in env.items() if k in
            ("KICAD_CLI", "KICAD_PYTHON", "KICAD_MCP_SERVER", "FASTROUTE_EXE", "FREEROUTING_JAVA",
             "FREEROUTING_JAR", "PCB_SKILL_ROOT", "PCB_SKILL_TOOLS", "PCB_SKILL_FONT")}, indent=2, ensure_ascii=False))
        return 0
    if action == "links":
        print("Codex Skills  " + check_links(state))
        return 0
    if action == "doctor":
        if rest not in ([], ["--review"]):
            raise ValueError("doctor [--review]")
        report = doctor(state, review=bool(rest))
        print(f"{state['profile']}  {sum(c['ok'] for c in report['checks'])}/{len(report['checks'])}")
        return 0 if report["ok"] else 1
    if action == "sim" and state["profile"] != "full":
        print("请先运行 setup.cmd -Profile Full 补齐仿真依赖。", file=sys.stderr)
        return 2
    if action == "codex":
        # Use the caller's environment. Scope the EDA DLL search path to EDA processes.
        return subprocess.call([state["codex"], *rest])
    commands = {
        "python": [state["python"]], "cli": [env["KICAD_CLI"]], "node": [state["node"]],
        "mcp": [state["node"], state["server"]],
        "bridge": [state["node"], SCRIPTS / "mcp_bridge.mjs"],
        "sim": [state["python"], SCRIPTS / "sim/run.py"],
        "route": [state["python"], ROOT / "skills/pcb-routing/scripts/route_multilayer.py"],
        "review": [state["python"], ROOT / "tests/check_review.py"]
    }
    if action not in commands:
        print(HELP, file=sys.stderr)
        return 2
    return subprocess.call([*commands[action], *rest], env=env)


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (KeyError, ValueError, OSError) as e:
        print(f"启动失败  {e}。请重新运行 setup.cmd。", file=sys.stderr)
        raise SystemExit(2)
