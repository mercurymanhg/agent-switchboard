"""Wire hooks and skills into hosts that do not load the plugin manifest directly.

Claude Code installs the plugin itself. For the others this writes each host's own hook
file with absolute paths and links the skills of the enabled packs into its skills folder.
Every change is reversible with `sb uninstall`.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

from . import config
from .features import PLUGIN_ROOT, load_routes

HOSTS = ["claude", "codex", "copilot", "cursor", "gemini"]
BINARIES = {"claude": "claude", "codex": "codex", "copilot": "copilot",
            "cursor": "cursor-agent", "gemini": "gemini"}
MARK = "switchboard"
RULES_BEGIN = "<!-- switchboard:begin -->"
RULES_END = "<!-- switchboard:end -->"

# canonical event -> the host's own event name
EVENTS = {
    "codex": {"session_start": "SessionStart", "prompt": "UserPromptSubmit",
              "pre_tool": "PreToolUse", "post_tool": "PostToolUse",
              "pre_compact": "PreCompact", "stop": "Stop"},
    "copilot": {"session_start": "sessionStart", "prompt": "userPromptSubmitted",
                "pre_tool": "preToolUse", "post_tool": "postToolUse",
                "pre_compact": "preCompact", "stop": "agentStop"},
    "cursor": {"session_start": "sessionStart", "prompt": "beforeSubmitPrompt",
               "pre_tool": "beforeShellExecution", "post_tool": "postToolUse",
               "pre_compact": "preCompact", "stop": "stop"},
    "gemini": {"session_start": "SessionStart", "prompt": "BeforeAgent",
               "pre_tool": "BeforeTool", "post_tool": "AfterTool",
               "pre_compact": "PreCompress", "stop": "AfterAgent"},
}


def _home() -> Path:
    return Path(os.environ.get("SWITCHBOARD_USER_HOME") or Path.home())


def hook_file(host: str) -> Path:
    return {
        "codex": _home() / ".codex" / "hooks.json",
        "copilot": _home() / ".copilot" / "hooks" / "switchboard.json",
        "cursor": _home() / ".cursor" / "hooks.json",
        "gemini": _home() / ".gemini" / "settings.json",
    }[host]


def skills_dir(host: str) -> Path:
    return {
        "codex": _home() / ".agents" / "skills",
        "copilot": _home() / ".copilot" / "skills",
        "cursor": _home() / ".cursor" / "skills",
        "gemini": _home() / ".gemini" / "skills",
    }[host]


def command(host: str, event: str) -> str:
    script = PLUGIN_ROOT / "hooks" / "switchboard_hook.py"
    return f'"{sys.executable}" "{script}" {event} --host {host}'


def _ours(entry) -> bool:
    return "switchboard_hook.py" in json.dumps(entry)


def hook_entries(host: str) -> dict:
    """The hooks section this host expects, in its own schema."""
    out = {}
    for canon, event in EVENTS[host].items():
        cmd = command(host, event)
        if host == "codex":
            group = {"hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
            if canon == "pre_tool":
                group["matcher"] = "Bash"
        elif host == "gemini":
            group = {"hooks": [{"type": "command", "command": cmd, "name": MARK, "timeout": 10000}]}
            if canon == "pre_tool":
                group["matcher"] = "run_shell_command"
        elif host == "copilot":
            group = {"type": "command", "bash": cmd, "powershell": "& " + cmd, "timeoutSec": 10}
        else:  # cursor
            group = {"command": cmd, "timeout": 10}
        out[event] = [group]
    return out


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except OSError:
        return {}
    except ValueError as exc:
        raise SystemExit(f"{path} is not valid JSON ({exc}); fix or move it, then retry")


def merge_hooks(existing: dict, host: str, remove_only: bool = False) -> dict:
    """Drop our previous entries, add the current ones, leave everything else as it was."""
    data = dict(existing)
    hooks = dict(data.get("hooks") or {}) if isinstance(data.get("hooks"), dict) else {}
    for event, groups in list(hooks.items()):
        if isinstance(groups, list) and any(_ours(g) for g in groups):
            hooks[event] = [g for g in groups if not _ours(g)]
            if not hooks[event]:
                del hooks[event]
    if not remove_only:
        for event, groups in hook_entries(host).items():
            current = hooks.get(event)
            hooks[event] = (current if isinstance(current, list) else []) + groups
        if host in ("copilot", "cursor"):
            data.setdefault("version", 1)
    if hooks or "hooks" in existing:
        data["hooks"] = hooks
    return data


def enabled_skills(root: Path) -> list:
    cfg = config.load(root)
    pack_of = {r["skill"]: r.get("pack", "core") for r in load_routes(Path("/nonexistent"))}
    names = sorted(p.parent.name for p in PLUGIN_ROOT.glob("skills/*/SKILL.md"))
    return [n for n in names if cfg["packs"].get(pack_of.get(n, "core"), True)]


COPY_MARK = "managed by switchboard\n"


def _is_ours(link: Path) -> bool:
    """Only a link into this install's skills, or a copy we marked, may be removed."""
    known = (PLUGIN_ROOT / "skills" / link.name / "SKILL.md").exists()
    if link.is_symlink():
        skills = (PLUGIN_ROOT / "skills").resolve()
        if skills in Path(os.path.realpath(link)).parents:
            return True
        # A dangling link named after one of our skills: the install directory moved.
        return known and not link.exists() and "switchboard" in os.readlink(link).lower()
    try:
        return known and (link / ".switchboard-copy").read_text() == COPY_MARK
    except OSError:
        return False


def link_skills(host: str, root: Path, dry: bool, remove_only: bool = False) -> list:
    target = skills_dir(host)
    log = []
    wanted = set() if remove_only else set(enabled_skills(root))
    if target.is_dir():
        for link in target.iterdir():
            if _is_ours(link) and link.name not in wanted:
                log.append(f"unlink {link}")
                if not dry:
                    link.unlink() if link.is_symlink() else shutil.rmtree(link)
    for name in sorted(wanted):
        link = target / name
        if link.exists() or link.is_symlink():
            if not _is_ours(link):
                log.append(f"skip   {link} (exists, not ours)")
                continue
            if link.exists():
                continue
            if not dry:
                link.unlink()  # ours but dangling: the install directory moved
        log.append(f"link   {link}")
        if dry:
            continue
        target.mkdir(parents=True, exist_ok=True)
        src = PLUGIN_ROOT / "skills" / name
        try:
            link.symlink_to(src, target_is_directory=True)
        except OSError:  # Windows without symlink privilege
            shutil.copytree(src, link)
            (link / ".switchboard-copy").write_text(COPY_MARK)
    return log


def manage_rules(path: Path, dry: bool, remove_only: bool = False) -> str:
    rules = (PLUGIN_ROOT / "adapters" / "RULES.md").read_text(encoding="utf-8").strip()
    if path.is_symlink():
        return f"skip   {path} is a symlink; edit its target yourself"
    if remove_only and not path.exists():
        return f"no rules block in {path}"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if RULES_BEGIN in text and RULES_END in text:
        head, rest = text.split(RULES_BEGIN, 1)
        head, tail = head.rstrip("\n"), rest.split(RULES_END, 1)[1].lstrip("\n")
        text = head + ("\n\n" if head and tail else "\n" if head else "") + tail
    if not remove_only:
        text = text.rstrip("\n") + ("\n\n" if text.strip() else "") + \
            f"{RULES_BEGIN}\n{rules}\n{RULES_END}\n"
    if not dry:
        path.write_text(text, encoding="utf-8")
    return f"{'remove' if remove_only else 'write '} rules block in {path}"


def _targets(choice: str) -> list:
    if choice == "all":
        return HOSTS
    if choice == "auto":
        return [h for h in HOSTS if shutil.which(BINARIES[h])]
    return [choice]


def _apply(args, root: Path, remove: bool) -> int:
    hosts = _targets(args.host)
    if not hosts:
        print("no supported agent CLI found on PATH; pass --host explicitly")
        return 1
    for host in hosts:
        print(f"[{host}]")
        if host == "claude":
            verb = "uninstall" if remove else "install"
            print("  Claude Code loads the plugin manifest directly:")
            if not remove:
                print(f"    claude plugin marketplace add {PLUGIN_ROOT}")
            print(f"    claude plugin {verb} switchboard@agent-switchboard")
            continue
        path = hook_file(host)
        merged = merge_hooks(_load(path), host, remove_only=remove)
        print(f"  {'remove' if remove else 'write '} hooks in {path}")
        if remove and not path.exists():
            pass  # nothing was installed; do not create the file just to empty it
        elif not args.dry_run:
            if path.exists() and not path.with_suffix(path.suffix + ".bak").exists():
                shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
            if remove and host == "copilot":
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        for line in link_skills(host, root, args.dry_run, remove_only=remove):
            print("  " + line)
    if args.rules:
        print(manage_rules(root / "AGENTS.md", args.dry_run, remove_only=remove))
    print("Restart the agent so it picks the hooks up." if not args.dry_run else "(dry run)")
    return 0


def cmd_install(args, root: Path) -> int:
    return _apply(args, root, remove=False)


def cmd_uninstall(args, root: Path) -> int:
    return _apply(args, root, remove=True)
