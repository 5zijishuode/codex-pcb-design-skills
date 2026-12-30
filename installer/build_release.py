"""Package only a clean, committed Git tree. No uploads or credentials."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf8").strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(tag, dest):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("Expected vMAJOR.MINOR.PATCH")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Build from a clean checkout")
    dest.mkdir(parents=True, exist_ok=True)
    name = "Codex-PCB-" + tag
    bundle = dest / (name + "-windows-x64.zip")
    git("archive", "--format=zip", "--prefix=" + name + "/", "--output=" + str(bundle), "HEAD")
    with zipfile.ZipFile(bundle) as z:
        if z.testzip() or z.comment.decode("ascii") != git("rev-parse", "HEAD"):
            raise ValueError("Archive verification failed")
        entries = [n[len(name)+1:] for n in z.namelist() if not n.endswith("/")]
        if (sum(n.endswith("/SKILL.md") for n in entries) != 8 or
                sum(n.endswith("/instructions.en.md") for n in entries) != 8 or
                not {"installer/language.py", "skills/pcb-design-workflow/scripts/sim/english.json",
                     "skills/pcb-design-workflow/scripts/sim/bilingual.py", "setup.cmd", "install.ps1", "一键安装.cmd", "installer/dependencies.lock.json"}.issubset(entries) or
                any(n.startswith((".pcb/", "tools/", "reports/", "projects/", ".codex/", ".agents/")) or
                    n.lower().endswith((".exe", ".dll", ".whl", ".jar", ".log", ".pem", ".key")) for n in entries)):
            raise ValueError("Unexpected release contents")
    standalone = dest / ("Install-" + name + ".cmd")
    template = (ROOT / "installer/download.cmd.in").read_text("ascii")
    standalone.write_text(template.replace("@TAG@", tag).replace("@SHA@", digest(bundle)),
                          encoding="ascii", newline="\r\n")
    sums = "".join(f"{digest(p)}  {p.name}\n" for p in (bundle, standalone))
    (dest / "SHA256SUMS.txt").write_text(sums, encoding="ascii", newline="\n")
    print(git("rev-parse", "HEAD"), len(entries), "files")
    print(sums)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("python installer/build_release.py v1.1.1 OUTPUT_DIRECTORY")
    build(sys.argv[1], Path(sys.argv[2]).resolve())
