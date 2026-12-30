"""Resolve a per-process language without changing Windows or Codex settings."""
import locale
import os
import sys


def resolve(request="auto"):
    code = request
    if code == "auto":
        code = os.environ.get("PCB_SKILL_LANG", "").strip()
    if not code or code.lower() == "auto":
        if sys.platform == "win32":
            import ctypes
            # Primary language ID 4 includes simplified and traditional Chinese.
            return "zh" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 4 else "en"
        code = (os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG")
                or locale.getlocale()[0] or "en")
    return "zh" if code.lower().replace("_", "-").split(".")[0].split("-")[0] == "zh" else "en"


def msg(zh, en):
    return zh if resolve() == "zh" else en
