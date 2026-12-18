"""Switches. Precedence: defaults < user config < project config < environment."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

DEFAULTS = {
    "features": {
        "router": True,
        "coach": True,
        "goal": True,
        "memory": True,
        "kb": True,
        "budget": True,
        "secrets_guard": True,
        "noise_guard": True,
        "auto_review": True,
        "verify_gate": False,
    },
    "packs": {
        "core": True,
        "quality": True,
        "experts": True,
        "delivery": True,
        "trackers": True,
        "languages": True,
    },
    "router": {"max_suggestions": 3},
    "goal": {"remind_every": 8},
    "budget": {"window_tokens": 200000, "warn_at": [60, 80]},
    "noise_guard": {"large_output_chars": 20000},
    "auto_review": {"on": ["pr"]},
    "memory": {"max_inject_chars": 1500, "stale_days": 7},
}

PROFILES = {
    "lean": {"router", "secrets_guard", "noise_guard", "budget"},
    "standard": {k for k, v in DEFAULTS["features"].items() if v},
    "full": set(DEFAULTS["features"]),
}

# Turning these off needs an explicit --confirm: they protect the user, not the agent.
PROTECTED = {"secrets_guard"}


def home() -> Path:
    return Path(os.environ.get("SWITCHBOARD_HOME") or Path.home() / ".switchboard")


def project_root(cwd: str | os.PathLike | None = None) -> Path:
    """Nearest ancestor holding .git or a project .switchboard/; else cwd itself."""
    start = Path(cwd or os.getcwd()).resolve()
    user_dir = home().resolve()
    chain = [start, *start.parents]
    for d in chain:  # a repository root wins over a nested .switchboard/ inside it
        if (d / ".git").exists():
            return d
    for d in chain:
        sb = d / ".switchboard"
        if sb.is_dir() and sb.resolve() != user_dir:
            return d
    return start


def scope_path(root: Path, feature: str, use_global: bool) -> Path:
    """Where a switch is written. Protected guards only exist at user scope."""
    if use_global or feature in PROTECTED:
        return user_config_path()
    return project_config_path(root)


def user_config_path() -> Path:
    return home() / "config.json"


def project_config_path(root: Path) -> Path:
    return root / ".switchboard" / "config.json"


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _same_kind(default, value) -> bool:
    if isinstance(default, bool) or isinstance(value, bool):
        return isinstance(default, bool) and isinstance(value, bool)
    if isinstance(default, (int, float)):
        return isinstance(value, (int, float))
    return isinstance(value, type(default))


def default_for(dotted: str):
    """The built-in value at a dotted key, or None when the key is not a known setting."""
    node = DEFAULTS
    for k in dotted.split("."):
        if not isinstance(node, dict) or k not in node:
            return None
        node = node[k]
    return node


def _merge(base: dict, over: dict) -> dict:
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        elif k not in base or _same_kind(base[k], v):
            base[k] = v  # an override of the wrong type is ignored, not obeyed
    return base


def load(root: Path) -> dict:
    cfg = copy.deepcopy(DEFAULTS)
    _merge(cfg, _read(user_config_path()))
    # Project config arrives with a cloned repo, so it is untrusted: it may tune the
    # layer but not lower a guard that protects the user, nor lift the output ceilings.
    protected = {k: cfg["features"][k] for k in PROTECTED}
    _merge(cfg, _read(project_config_path(root)))
    cfg["features"].update(protected)
    cfg["memory"]["max_inject_chars"] = min(int(cfg["memory"]["max_inject_chars"]), 4000)
    cfg["router"]["max_suggestions"] = min(int(cfg["router"]["max_suggestions"]), 5)
    if os.environ.get("SWITCHBOARD_OFF"):
        cfg["features"] = {k: False for k in cfg["features"]}
    for name in filter(None, os.environ.get("SWITCHBOARD_DISABLE", "").split(",")):
        cfg["features"][name.strip()] = False
    return cfg


def on(cfg: dict, feature: str) -> bool:
    return bool(cfg.get("features", {}).get(feature))


def set_value(path: Path, dotted: str, value) -> None:
    data = _read(path)
    node = data
    keys = dotted.split(".")
    for k in keys[:-1]:
        node = node.setdefault(k, {})
        if not isinstance(node, dict):
            raise ValueError(f"{dotted}: {k} is not a section")
    node[keys[-1]] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def parse_value(text: str):
    """CLI values: JSON when it parses (true, 3, ["pr"]), otherwise the raw string."""
    try:
        return json.loads(text)
    except ValueError:
        return text
