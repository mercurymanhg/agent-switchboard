"""Per-project, per-session state. Lives under the user's home, never inside the repo."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

from . import config


def project_dir(root: Path) -> Path:
    digest = hashlib.sha1(str(root).encode("utf-8")).hexdigest()[:10]
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", root.name)[:40] or "root"
    return config.home() / "state" / f"{slug}-{digest}"


def _session_path(root: Path, session_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_-]+", "-", session_id)[:80] or "default"
    return project_dir(root) / "sessions" / f"{safe}.json"


def _write(path: Path, data: dict) -> None:
    # ponytail: last-writer-wins. Parallel tool hooks can drop one update; the data is
    # advisory. Switch to a lock file if a feature ever needs exact counts.
    # State holds prompt text, so it is readable by its owner only.
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(data))
    os.replace(tmp, path)


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def new_session(session_id: str) -> dict:
    return {
        "id": session_id,
        "started": time.time(),
        "updated": time.time(),
        "goal": "",
        "prompts": [],
        "prompt_count": 0,
        "tool_count": 0,
        "files": [],
        "edits": 0,
        "gated_edits": 0,
        "said": {},
        "pending": [],
        "est_chars": 0,
    }


def load_session(root: Path, session_id: str) -> dict:
    sess = new_session(session_id)
    sess.update(_read(_session_path(root, session_id)))
    return sess


def save_session(root: Path, sess: dict) -> None:
    sess["updated"] = time.time()
    _write(_session_path(root, sess["id"]), sess)


def previous_session(root: Path, current_id: str, max_age_days: float) -> dict | None:
    """Most recently updated other session of this project that did real work."""
    best = None
    cutoff = time.time() - max_age_days * 86400
    for path in (project_dir(root) / "sessions").glob("*.json"):
        sess = _read(path)
        if sess.get("id") == current_id or not sess.get("prompt_count"):
            continue
        if sess.get("updated", 0) < cutoff:
            continue
        if best is None or sess["updated"] > best["updated"]:
            best = sess
    return best


def latest_session(root: Path) -> dict | None:
    return previous_session(root, current_id="", max_age_days=36500)


def prune(root: Path, max_age_days: float = 30) -> None:
    cutoff = time.time() - max_age_days * 86400
    for path in (project_dir(root) / "sessions").glob("*.json"):
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
        except OSError:
            pass


def bump(root: Path, key: str, n: int = 1) -> None:
    path = project_dir(root) / "stats.json"
    stats = _read(path)
    stats[key] = stats.get(key, 0) + n
    _write(path, stats)


def stats(root: Path) -> dict:
    return _read(project_dir(root) / "stats.json")


def clear(root: Path) -> int:
    n = 0
    for path in (project_dir(root) / "sessions").glob("*.json"):
        path.unlink()
        n += 1
    (project_dir(root) / "stats.json").unlink(missing_ok=True)
    return n
