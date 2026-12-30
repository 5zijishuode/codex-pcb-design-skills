"""Run the three synthetic PCB revisions on isolated copies. Use KiCad's Python 3.11."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "examples/design-review"
VERIFY = ROOT / "skills/pcb-verify/scripts"
WORKFLOW = ROOT / "skills/pcb-design-workflow/scripts"


def run(script, *args, expected=0):
    p = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True,
                       encoding="utf8", errors="replace", timeout=180)
    if p.returncode != expected:
        raise RuntimeError(f"{script.name} returned {p.returncode}, expected {expected}\n{p.stdout}\n{p.stderr}")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(value, message):
    if not value:
        raise RuntimeError(message)


def test(root):
    boards = []
    for rev, drc_errors, rule_errors, width in [(1, 0, 1, .2), (2, 1, 0, .25), (3, 0, 0, .25)]:
        source, = DESIGN.glob(f"{rev:02d}-*/route6.kicad_pcb")
        folder = root / f"revision-{rev}"
        shutil.copytree(source.parent, folder)
        board = folder / source.name
        digest = hashlib.sha256(board.read_bytes()).hexdigest()
        boards.append(board)
        drc = folder / "drc"
        geo = folder / "geometry"
        run(VERIFY / "check_reports.py", board, "--mode", "pcb", "--out", drc, expected=drc_errors)
        run(VERIFY / "review_design.py", board, "--rules", DESIGN / "rules.json", "--out", geo, expected=rule_errors)
        summary = load(drc / "summary.json")
        result = load(geo / "geometry.json")
        check(summary["unconnected"] == 0 and summary["drc"]["error"] == drc_errors, "Unexpected DRC")
        check(summary["drc"]["warning"] == 0 and summary["parity"] is None, "Check PCB-only scope")
        net = result["nets"]["SIG0"]
        check(net["min_width_mm"] == width and net["vias"] == 2, "Unexpected SIG0 geometry")
        check(result["sha256"] == digest == hashlib.sha256(board.read_bytes()).hexdigest(), "Inputs changed")
        if rev == 2:
            check(load(drc / "drc.json")["violations"][0]["type"] == "clearance", "Expected clearance violation")
        print(f"{rev}: SIG0 {width:.2f} mm, DRC {drc_errors}, geometric misses {rule_errors}")
    check(load(DESIGN / "geometry.json")["sha256"] == digest, "Stale example data")
    for case in (0, 1, 2):
        inputs = load(DESIGN / "expect.json")
        if case == 1:
            inputs[0]["net"] = "POWER"
        if case == 2:
            inputs[0]["pad"] = "77"
        path = root / "pins.json"
        path.write_text(json.dumps(inputs), encoding="utf8")
        dest = root / f"evidence-{case}"
        run(VERIFY / "design_evidence.py", boards[2], "--base", boards[0],
            "--expect", path, "--out", dest, expected=case)
        evidence = load(dest / "evidence.json")
        check(evidence["exit_code"] == case and len(evidence["expectations"]) == 8, "Expected eight checks")
        check(len(evidence["component_changes"]) == 8 and
              all(row[1] == ["ref_silk"] for row in evidence["component_changes"]), "Unexpected component changes")
    run(WORKFLOW / "audit_trace_finish.py", boards[-1], "--out", root / "bends.json")
    check(load(root / "bends.json").get("counts") is not None, "Missing trace audit")
    print("Pin expectations, deliberate mismatch, missing pad and read-only trace audit verified.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="pcb-review-") as tmp:
        test(Path(tmp))
