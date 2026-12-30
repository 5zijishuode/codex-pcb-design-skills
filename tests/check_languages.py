"""Run after the three demo groups to verify offline bilingual artifacts."""
from pathlib import Path
import json
import os
import re
import sys
import tempfile
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "skills/pcb-design-workflow/scripts/sim"))
from run import keys, render, report
from bilingual import resolve, english

for tag, expected in (("zh-CN", "zh"), ("zh_TW", "zh"), ("en-US", "en"), ("fr", "en")):
    with patch.dict(os.environ, PCB_SKILL_LANG=tag):
        assert resolve() == expected
        assert resolve("zh") == "zh" and resolve("en") == "en"

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    record = {"demo": False, "title": "温度 <U1>", "jobs": {
        "emc": {"status": "未验证", "error": "频轴不符 <err>"}}}
    for lang in ("zh", "en"):
        report(path, record, lang)
        page = (path / "report.html").read_text("utf8")
        assert page == render(path, record, lang)
        assert "温度 &lt;U1&gt;" in page and "&lt;err&gt;" in page
        assert ("Unverified" if lang == "en" else "未验证") in page

found = set()
for filename, count, code in (("simulation.json", 6, 0), ("advanced.json", 5, 0), ("immunity.json", 5, 1)):
    for p in sorted((root / "reports").glob("*/summary.json"), reverse=True):
        data = json.loads(p.read_text("utf8"))
        if (data["demo"] and Path(data["source"]).name == filename
                and len(data["jobs"]) == count and "language" in data):
            break
    else:
        raise AssertionError("Run the complete demo first: " + filename)
    assert data["exit_code"] == code, p
    found.update(data["jobs"])
    numbers = []
    for lang in ("en", "zh"):
        page = (p.parent / f"report.{lang}.html").read_text("utf8")
        assert page == render(p.parent, data, lang), p
        if lang == data["language"]:
            assert page == (p.parent / "report.html").read_text("utf8")
        assert page.count("<section>") == count
        assert 'href="report.zh.html"' in page and 'href="report.en.html"' in page
        if lang == "en":
            assert not re.search("[一-龥]", page.replace("简体中文", ""))
            for key, job in data["jobs"].items():
                assert english(keys[key]) in page and job["status_en"] in page
        for link in re.findall(r'(?:href|src)="([^"]+)"', page):
            assert (p.parent / link).is_file(), link
            if link.endswith(".png"):
                assert link.endswith(".en.png") == (lang == "en")
        # Compare every displayed measurement in the table cells.
        numbers.append([re.findall(r"-?\d+(?:\.\d+)?(?:e[+-]?\d+)?", cell)
                        for cell in re.findall(r"<td>(.*?)</td>", page)])
    assert numbers[0] == numbers[1], p
    print(filename, count, "OK")
assert found == set(keys)
print("Language selection, escaping, links, plots and 16 bilingual sections verified.")
