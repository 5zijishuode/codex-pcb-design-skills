"""Localize report labels and solver messages offline. No online translation."""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "installer"))
from language import resolve

TERMS = json.loads((HERE / "english.json").read_text(encoding="utf8"))
PHRASES = re.compile("|".join(map(re.escape, sorted(TERMS, key=len, reverse=True))))
PUNCTUATION = str.maketrans({"。": ". ", "，": ", ", "、": ", ", "　": "  "})
EXAMPLES = {
    "六层电源板、降压开关、传输线与风道独立示例": "Six-layer power board, buck converter, transmission line and duct",
    "通风机箱、无风扇机箱与双端口板独立算例": "Ventilated enclosure, fanless enclosure and two-port PCB",
    "双端口测试板 · 几何与激励验证": "Two-port test board · Geometry and excitation",
    "独立风道验证 · 半网格": "Duct validation · Half grid spacing",
    "抗扰度预评估 · 双端口 PCB 与独立保护电路": "Immunity screening · Two-port PCB and protection circuit",
    "U1 上方": "Above U1", "挡板背面": "Behind baffle", "上排气口": "Top exhaust",
    "上部空气": "Upper air", "竖向挡板": "Vertical baffle", "上部横梁": "Upper beam"
}


def sample_name(value):
    return EXAMPLES.get(value, value)


def english(text):
    return PHRASES.sub(lambda match: TERMS[match.group()], text).translate(PUNCTUATION)
