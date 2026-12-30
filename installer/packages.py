"""Content-verified package cache and private, replace-on-success installs."""
from __future__ import annotations

from language import msg
import contextlib
import http.client
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
import time
from urllib.parse import urlsplit
import urllib.request
import uuid
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STATE = ROOT / ".pcb"
LOCK = json.loads((HERE / "dependencies.lock.json").read_text("utf-8"))
ASSETS = LOCK["assets"]
WHEELS = LOCK["wheels"]
MARK = ".codex-pcb-package.json"


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + uuid.uuid4().hex)
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", "utf-8")
    tmp.replace(path)


def run(args, *, env=None, cwd=None, timeout=120, quiet=True, check=True, stdin=None):
    p = subprocess.run([str(v) for v in args], cwd=cwd or ROOT, env=env, timeout=timeout,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, input=stdin,
                       encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not quiet:
        print(p.stdout.rstrip(), flush=True)
    if check and p.returncode:
        raise RuntimeError(msg(f"{Path(args[0]).name} 退出码 {p.returncode}\n{p.stdout[-1800:]}", f"{Path(args[0]).name} exit code {p.returncode}\n{p.stdout[-1800:]}"))
    return p.stdout.strip()


def checked_name(name):
    # Reject absolute/drive paths, alternate streams, device names and traversal on Windows.
    parts = name.replace("\\", "/").rstrip("/").split("/")
    for part in parts:
        if (not part or part.endswith((" ", ".")) or ":" in part or "\x00" in part or
                re.fullmatch(r"(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part)):
            raise ValueError(msg(f"不安全的归档路径 {name!r}", f"Unsafe archive path {name!r}"))
    return Path(*parts)


def linked(path):
    return path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)())


class Cache:
    def __init__(self, folder, offline=False):
        self.folder = Path(folder)
        self.offline = offline

    def fetch(self, item):
        if isinstance(item, str):
            item = ASSETS[item]
        name = item.get("filename") or urlsplit(item["url"]).path.split("/")[-1]
        if checked_name(name).name != name:
            raise ValueError(name)
        path = self.folder / name
        if linked(path):
            raise ValueError(msg(f"缓存不能是链接 {name}", f"Cache entry must not be a link {name}"))
        if path.is_file():
            if path.stat().st_size == item["size"] and sha(path) == item["sha256"]:
                return path
            if self.offline:
                raise ValueError(msg(f"缓存校验失败 {name}。请联网重新运行。", f"Cache verification failed for {name}. Connect to the internet and retry."))
            print(msg(f"  校验失败，重新下载 {name}", f"  Verification failed. Downloading again {name}"), flush=True)
        if self.offline:
            raise FileNotFoundError(msg(f"离线缓存中缺少 {name}", f"Missing offline cache entry {name}"))
        self.folder.mkdir(parents=True, exist_ok=True)
        part = path.with_name(name + ".part")
        if linked(part):
            raise ValueError(msg(f"缓存不能是链接 {part.name}", f"Cache entry must not be a link {part.name}"))
        urls = [item["url"], *item.get("mirrors", [])]
        for attempt in range(3):
            url = urls[attempt % len(urls)]
            if urlsplit(url).scheme != "https":
                raise ValueError(msg("只允许 HTTPS", "HTTPS required"))
            try:
                print(msg(f"  下载 {name}  {item['size']/1048576:.1f} MiB", f"  Downloading {name}  {item['size']/1048576:.1f} MiB"), flush=True)
                n = part.stat().st_size if part.exists() else 0
                headers = {"User-Agent": "Codex-PCB-Design-Skills/1.0"}
                if 0 < n < item["size"]:
                    headers["Range"] = f"bytes={n}-"
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=150) as r:
                    if urlsplit(r.geturl()).scheme != "https":
                        raise ValueError(msg("不接受 HTTP 重定向", "HTTP redirect rejected"))
                    if r.status == 206:
                        if not r.headers.get("Content-Range", "").startswith(f"bytes {n}-"):
                            raise ValueError(msg("断点续传位置不匹配", "Download resume offset mismatch"))
                    else:
                        n = 0
                    progress = n // (64 << 20)
                    with part.open("ab" if n else "wb") as f:
                        while block := r.read(1 << 20):
                            n += len(block)
                            if n > item["size"]:
                                raise ValueError(msg("文件过大", "File exceeds the expected size"))
                            f.write(block)
                            if n // (64 << 20) > progress:
                                progress += 1
                                print(f"  {name}  {100*n/item['size']:.0f}%", flush=True)
                if n != item["size"] or sha(part) != item["sha256"]:
                    raise ValueError(msg("大小或 SHA-256 不匹配", "Size or SHA-256 mismatch"))
                part.replace(path)
                return path
            except (OSError, ValueError, http.client.HTTPException) as error:
                if isinstance(error, ValueError) or getattr(error, "code", None) == 416:
                    part.unlink(missing_ok=True)
                if attempt == 2:
                    raise RuntimeError(msg(f"{name} 下载失败，未使用该文件。{error}", f"{name} download failed. File discarded. {error}")) from error
                print(msg(f"  {error}，正在重试", f"  {error}. Retrying"), flush=True)
                time.sleep(1 + attempt)
        raise RuntimeError(name)


def unzip(file, target, *, strip=False):
    # The target is always an empty, newly created staging directory.
    with zipfile.ZipFile(file) as z:
        for entry in z.infolist():
            path = checked_name(entry.filename)
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError(msg(f"归档不能包含软链接 {path}", f"Symlink in archive {path}"))
            if entry.is_dir():
                continue
            if strip:
                if len(path.parts) < 2:
                    raise ValueError(path)
                path = Path(*path.parts[1:])
            dest = target / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as src, dest.open("xb") as out:
                shutil.copyfileobj(src, out, 1 << 20)


def conda(file, target):
    from compression import zstd
    with zipfile.ZipFile(file) as z:
        package, = [f for f in z.namelist() if f.startswith("pkg-") and f.endswith(".tar.zst")]
        for name in z.namelist():
            if not name.endswith(".tar.zst"):
                continue
            # Preserve package metadata and notices in separate directories.
            root = target if name == package else target / "notices" / file.stem
            with z.open(name) as record, zstd.open(record) as raw, tarfile.open(fileobj=raw, mode="r|") as tar:
                for entry in tar:
                    if entry.isdir():
                        continue
                    if not entry.isfile():
                        raise ValueError(entry.name)
                    base = target / "notices" / file.stem if entry.name.startswith("info/") else root
                    dest = base / checked_name(entry.name)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with tar.extractfile(entry) as src, dest.open("xb") as out:
                        shutil.copyfileobj(src, out, 1 << 20)


@contextlib.contextmanager
def stage(dest, identity):
    """Never merge into an existing directory. Preserve the previous managed copy."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    marker = dest / MARK
    if linked(dest) or (dest.exists() and
            (not marker.is_file() or linked(marker) or json.loads(marker.read_text("utf-8")).get("owner") != "codex-pcb")):
        raise RuntimeError(msg(f"保留已有目录 {dest}。可用 -ToolsDir 指定新的空目录。", f"Existing directory preserved {dest}. Choose an empty directory with -ToolsDir."))
    with tempfile.TemporaryDirectory(prefix=".pcb-", dir=dest.parent) as temp:
        new = Path(temp) / "pkg"
        new.mkdir()
        yield new
        write_json(new / MARK, {"owner": "codex-pcb", "fingerprint": fingerprint(identity)})
        saved = dest.with_name(dest.name + ".previous-" + uuid.uuid4().hex[:8])
        if dest.exists():
            dest.rename(saved)
        try:
            new.rename(dest)
        except Exception:
            if saved.exists() and not dest.exists():
                saved.rename(dest)
            raise
        if saved.exists():
            print(msg(f"  保留上一版 {saved}", f"  Previous version saved at {saved}"), flush=True)


def installed(dest, identity, required):
    if not all((dest / name).is_file() for name in required):
        return False
    marker = dest / MARK
    if not marker.exists():
        return True  # A compatible pre-existing installation must still pass runtime checks.
    data = json.loads(marker.read_text("utf-8"))
    return data.get("owner") == "codex-pcb" and data.get("fingerprint") == fingerprint(identity)
