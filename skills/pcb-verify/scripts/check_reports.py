"""KiCad 10 native reports, in a fresh output directory. No PCB save."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET


def require(condition, message):
    if not condition:
        raise ValueError(message)


def items(obj, key):
    value = obj.get(key) if isinstance(obj, dict) else None
    require(isinstance(value, list), f"报告缺项或类型错误: {key}")
    return value


def counts(rows):
    require(all(isinstance(row, dict) and row.get("severity") in
                ("error", "warning", "exclusion") for row in rows), "缺少或未知严重度")
    counter = Counter(row["severity"] for row in rows)
    return {key: counter[key] for key in ("error", "warning", "exclusion")}


def read_report(path, source):
    doc = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(doc, dict) and Path(doc.get("source", "")).name == source.name,
            f"{path.name} 来源与输入不符")
    require(set(items(doc, "included_severities")) >= {"error", "warning", "exclusion"},
            "严重度覆盖不完整")
    items(doc, "ignored_checks")
    return doc


def run_checks(args, out, summary):
    base = args.project.resolve(strict=True)
    require(base.suffix in {".kicad_pro", ".kicad_sch", ".kicad_pcb"} and base.is_file(),
            "请指定 .kicad_pro、.kicad_sch 或 .kicad_pcb 文件")
    sch, pcb = base.with_suffix(".kicad_sch"), base.with_suffix(".kicad_pcb")
    targets = []
    if args.mode != "pcb":
        targets.append(sch)
    if args.mode != "sch":
        targets.append(pcb)
    if args.mode == "full":
        targets.append(base.with_suffix(".kicad_pro"))
    for p in targets:
        require(p.is_file(), f"缺少输入 {p}")
    for suffix in (".kicad_pro", ".kicad_dru"):
        other = base.with_suffix(suffix)
        if other.is_file() and other not in targets:
            targets.append(other)

    def fingerprints():
        return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in targets}

    summary["input_sha256"] = fingerprints()
    cli = args.cli or os.getenv("KICAD_CLI") or shutil.which("kicad-cli")
    if not cli and os.name == "nt":
        candidate = Path(sys.executable).with_name("kicad-cli.exe")
        if not candidate.is_file():
            candidate = Path(os.environ.get("ProgramFiles", "C:/Program Files"))/"KiCad/10.0/bin/kicad-cli.exe"
        cli = str(candidate) if candidate.is_file() else None
    require(cli, "未找到 kicad-cli，请指定 --cli")

    def command(*options):
        argv = [str(cli), *map(str, options)]
        summary["commands"].append(argv)
        result = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=600, check=False)
        (out / f"command-{len(summary['commands'])}.log").write_text(
            result.stdout + "\n" + result.stderr, encoding="utf-8")
        require(result.returncode == 0, f"命令返回 {result.returncode}，见命令日志")
        return result.stdout.strip()

    version = command("version")
    summary["version"] = version
    require(version.startswith("10."), "此解析器仅验证过 KiCad 10，其他版本请按原生报告复核")
    opts = ("--severity-all", "--format", "json")
    blocked = False
    if args.mode != "pcb":
        rp = out / "erc.json"
        command("sch", "erc", *opts, "-o", rp, sch)
        doc = read_report(rp, sch)
        sheets = items(doc, "sheets")
        require(sheets, "ERC 无图页")
        summary["erc"] = counts([v for sheet in sheets for v in items(sheet, "violations")])
        summary["erc_ignored"] = doc["ignored_checks"]
        blocked |= summary["erc"]["error"] > 0
        net = out / "net.xml"
        command("sch", "export", "netlist", "--format", "kicadxml", "-o", net, sch)
        xml = ET.parse(net).getroot()
        require(xml.tag == "export" and xml.find("nets") is not None, "网表不完整")
        summary["net_count"] = len(xml.findall("nets/net"))
    if args.mode != "sch":
        rp = out / "drc.json"
        parity = ["--schematic-parity"] if args.mode == "full" else []
        command("pcb", "drc", "--refill-zones", *parity, *opts, "-o", rp, pcb)
        doc = read_report(rp, pcb)
        summary["drc"] = counts(items(doc, "violations"))
        summary["drc_ignored"] = doc["ignored_checks"]
        summary["unconnected"] = len(items(doc, "unconnected_items"))
        blocked |= summary["drc"]["error"] > 0 or summary["unconnected"] > 0
        if args.mode == "full":
            rows = items(doc, "schematic_parity")
            summary["parity"] = counts(rows)
            blocked |= bool(rows)
    require(summary["input_sha256"] == fingerprints(), "检查时输入发生变化，请在稳定副本重新执行")
    summary["status"] = "发现阻断项" if blocked else "所选范围未发现硬阻断，仍需工程复核"
    return int(blocked)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("full", "sch", "pcb"), default="full")
    parser.add_argument("--cli")
    args = parser.parse_args()
    out = args.out.resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        print(f"请用新的可写报告目录: {exc}", file=sys.stderr)
        return 2
    summary = dict(mode=args.mode, commands=[], erc=None, drc=None, unconnected=None,
                   parity=None, status="未验证")
    try:
        code = run_checks(args, out, summary)
    except (ValueError, OSError, TypeError, ET.ParseError, subprocess.SubprocessError) as exc:
        summary["error"] = str(exc)
        code = 2
    summary["exit_code"] = code
    try:
        (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(summary["status"], summary.get("error", ""), out)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
