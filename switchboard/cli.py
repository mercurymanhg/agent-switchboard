"""`sb` - the control surface. Everything a hook does can be inspected or switched here."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import config, features, install, state

INIT_FILES = {
    ".gitignore": "memory/SESSION.md\n",
    "config.json": "{}\n",
    "routes.json": "[]\n",
    "kb/INDEX.md": "# Knowledge base index\n\nOne line per entry: `- [title](file.md) - when it matters`.\n",
    "memory/NOTES.md": "# Notes\n\nDecisions and constraints worth keeping across sessions. Newest last.\n",
}


def _scope(args, root: Path) -> Path:
    return config.user_config_path() if args.glob else config.project_config_path(root)


def cmd_status(args, root: Path) -> int:
    cfg = config.load(root)
    if args.json:
        print(json.dumps(cfg, indent=2, sort_keys=True))
        return 0
    print(f"project   {root}")
    print(f"config    {config.project_config_path(root)} (project), {config.user_config_path()} (user)")
    print(f"state     {state.project_dir(root)}")
    for section in ("features", "packs"):
        on = [k for k, v in cfg[section].items() if v]
        off = [k for k, v in cfg[section].items() if not v]
        print(f"{section:9} on: {', '.join(on) or '-'}")
        if off:
            print(f"{'':9} off: {', '.join(off)}")
    return 0


def cmd_toggle(args, root: Path) -> int:
    value = args.cmd == "on"
    known = config.DEFAULTS["features"]
    packs = config.DEFAULTS["packs"]
    for name in args.names:
        if name.startswith("pack:") and name[5:] in packs:
            key = f"packs.{name[5:]}"
        elif name in known:
            key = f"features.{name}"
        else:
            print(f"unknown switch: {name}. Features: {', '.join(known)}. "
                  f"Packs: {', '.join('pack:' + p for p in packs)}", file=sys.stderr)
            return 2
        if not value and name in config.PROTECTED and not args.confirm:
            print(f"{name} protects the user. Turn it off only when the user asked, with --confirm.",
                  file=sys.stderr)
            return 2
        config.set_value(config.scope_path(root, name, args.glob), key, value)
        note = " (user scope: a guard cannot be changed per project)" if name in config.PROTECTED else ""
        print(f"{name}: {'on' if value else 'off'}{note}")
    return 0


def cmd_profile(args, root: Path) -> int:
    wanted = config.PROFILES[args.name]
    if "secrets_guard" not in wanted and not args.confirm:
        wanted = wanted | {"secrets_guard"}
    for feature in config.DEFAULTS["features"]:
        config.set_value(config.scope_path(root, feature, args.glob), f"features.{feature}",
                         feature in wanted)
    print(f"profile {args.name}: {', '.join(sorted(wanted))}")
    return 0


def cmd_set(args, root: Path) -> int:
    value = config.parse_value(args.value)
    default = config.default_for(args.key)
    if default is None or isinstance(default, dict):
        print(f"{args.key} is not a setting; see docs/CONFIGURATION.md", file=sys.stderr)
        return 2
    if not config._same_kind(default, value):
        print(f"{args.key} expects {type(default).__name__}, e.g. {json.dumps(default)}",
              file=sys.stderr)
        return 2
    feature = args.key.split(".", 1)[1] if args.key.startswith("features.") else ""
    if feature in config.PROTECTED and not value and not args.confirm:
        print(f"{feature} protects the user. Turn it off only when the user asked, with --confirm.",
              file=sys.stderr)
        return 2
    config.set_value(config.scope_path(root, feature, args.glob), args.key, value)
    print(f"{args.key} = {args.value}")
    return 0


def cmd_init(args, root: Path) -> int:
    base = root / ".switchboard"
    for rel, text in INIT_FILES.items():
        path = base / rel
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"created {path.relative_to(root)}")
    print("Commit .switchboard/ to share switches, routes and the knowledge base with the team.")
    return 0


def cmd_goal(args, root: Path) -> int:
    sess = state.latest_session(root)
    if sess is None:
        print("no session recorded for this project yet")
        return 1
    if args.action == "show":
        print(sess.get("goal") or "(no goal set)")
        return 0
    sess["goal"] = "" if args.action == "clear" else " ".join(args.text)[:240]
    state.save_session(root, sess)
    print(f"goal: {sess['goal'] or '(cleared)'}")
    return 0


def cmd_memory(args, root: Path) -> int:
    if args.action == "clear":
        print(f"removed {state.clear(root)} session file(s)")
        return 0
    if args.action == "path":
        print(state.project_dir(root))
        return 0
    sess = state.latest_session(root)
    text = features.digest(sess, f"Session {sess['id'][:8]}") if sess else ""
    print(text or "nothing recorded yet")
    return 0


def cmd_stats(args, root: Path) -> int:
    stats = state.stats(root)
    if args.json:
        print(json.dumps(stats, indent=2, sort_keys=True))
        return 0
    labels = [
        ("routes_suggested", "skill routes suggested"),
        ("prompts_coached", "prompts coached"),
        ("secrets_blocked", "credential leaks blocked"),
        ("noise_tips", "noisy commands flagged before running"),
        ("large_outputs", "oversized outputs seen"),
        ("large_output_tokens", "tokens spent on oversized outputs"),
        ("reviews_queued", "reviews queued"),
        ("verify_gates", "verify gates raised"),
    ]
    for key, label in labels:
        print(f"{stats.get(key, 0):>10,}  {label}")
    return 0


def cmd_route(args, root: Path) -> int:
    cfg = config.load(root)
    prompt = " ".join(args.prompt)
    hits = features.match_routes(prompt, features.load_routes(root), cfg)
    kind = features.classify_prompt(prompt)
    for r in hits:
        print(f"{r['skill']:20} {r.get('hint', '')}")
    print(f"coach: {kind or 'no comment'}")
    return 0


def cmd_guard(args, root: Path) -> int:
    command = " ".join(args.command)
    why = features.secret_exposure(command)
    print(f"secrets: {'DENY - ' + why if why else 'allow'}")
    for _, tip in features.noise_tips(command):
        print(f"noise:   {tip}")
    return 1 if why else 0


def cmd_watch(args, root: Path) -> int:
    """Run a command on an interval and speak only when its result changes."""
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        print("usage: sb watch [--every N] [--timeout N] [--until success|change|fail] -- <command>",
              file=sys.stderr)
        return 2
    deadline = time.time() + args.timeout
    last, runs = None, 0
    while True:
        # One argument is a shell line; several are an argv and keep their own quoting.
        proc = subprocess.run(command[0] if len(command) == 1 else command,
                              shell=len(command) == 1, capture_output=True, text=True)
        runs += 1
        out = (proc.stdout + proc.stderr).strip()
        sig = (proc.returncode, hashlib.sha1(out.encode()).hexdigest())
        changed = last is not None and sig != last
        done = ((args.until == "success" and proc.returncode == 0)
                or (args.until == "fail" and proc.returncode != 0)
                or (args.until == "change" and changed))
        if done or changed or last is None:
            tail = "\n".join(out.splitlines()[-args.lines:])
            print(f"[run {runs}] exit {proc.returncode}\n{tail}", flush=True)
        if done:
            print(f"watch: condition '{args.until}' met after {runs} run(s)")
            return 0
        last = sig
        if time.time() + args.every > deadline:
            print(f"watch: timed out after {runs} run(s); last exit {proc.returncode}")
            return 124
        time.sleep(args.every)


def cmd_doctor(args, root: Path) -> int:
    ok = True

    def check(label: str, good: bool, detail: str = "") -> None:
        nonlocal ok
        ok = ok and good
        print(f"{'ok  ' if good else 'FAIL'} {label}{' - ' + detail if detail else ''}")

    check("python >= 3.10", sys.version_info >= (3, 10), sys.version.split()[0])
    home = config.home()
    try:
        home.mkdir(parents=True, exist_ok=True)
        probe = home / ".probe"
        probe.write_text("x")
        probe.unlink()
        check("state directory writable", True, str(home))
    except OSError as exc:
        check("state directory writable", False, str(exc))
    try:
        routes = features.load_routes(root)
        skills = {p.parent.name for p in features.PLUGIN_ROOT.glob("skills/*/SKILL.md")}
        missing = sorted({r["skill"] for r in routes} - skills - _custom_skills(root))
        check("routes point at existing skills", not missing, ", ".join(missing))
    except (OSError, ValueError, KeyError) as exc:
        check("routes load", False, str(exc))
    errors = home / "errors.log"
    check("no hook errors logged", not errors.exists(), str(errors) if errors.exists() else "")
    hosts = [h for h, exe in install.BINARIES.items() if shutil.which(exe)]
    print(f"info agent CLIs on PATH: {', '.join(hosts) or 'none'}")
    return 0 if ok else 1


def _custom_skills(root: Path) -> set:
    try:
        custom = json.loads((root / ".switchboard" / "routes.json").read_text(encoding="utf-8"))
        return {r["skill"] for r in custom if isinstance(r, dict) and "skill" in r}
    except (OSError, ValueError):
        return set()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sb", description="Switchboard control surface.")
    p.add_argument("-C", dest="cwd", default=None, help="run as if started in this directory")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_):
        sp = sub.add_parser(name, help=help_)
        sp.set_defaults(fn=fn)
        return sp

    def scoped(sp):
        sp.add_argument("--global", dest="glob", action="store_true",
                        help="write the user config instead of the project config")
        sp.add_argument("--confirm", action="store_true",
                        help="required to switch off a protected guard")
        return sp

    add("status", cmd_status, "show switches and paths").add_argument("--json", action="store_true")
    for name in ("on", "off"):
        scoped(add(name, cmd_toggle, f"turn features or pack:<name> {name}")).add_argument(
            "names", nargs="+")
    scoped(add("profile", cmd_profile, "apply a preset")).add_argument(
        "name", choices=sorted(config.PROFILES))
    sp = scoped(add("set", cmd_set, "set a config value, e.g. budget.window_tokens 1000000"))
    sp.add_argument("key")
    sp.add_argument("value")
    add("init", cmd_init, "create .switchboard/ in this project (config, routes, kb, memory)")
    sp = add("goal", cmd_goal, "show, set or clear the session goal")
    sp.add_argument("action", choices=["show", "set", "clear"], nargs="?", default="show")
    sp.add_argument("text", nargs="*")
    add("memory", cmd_memory, "show or clear recorded session memory").add_argument(
        "action", choices=["show", "clear", "path"], nargs="?", default="show")
    add("stats", cmd_stats, "what the hooks did in this project").add_argument(
        "--json", action="store_true")
    add("route", cmd_route, "dry-run the router and coach on a prompt").add_argument(
        "prompt", nargs="+")
    add("guard", cmd_guard, "dry-run the guards on a shell command").add_argument(
        "command", nargs="+")
    sp = add("watch", cmd_watch, "poll a command; print only on change")
    sp.add_argument("--every", type=float, default=30, help="seconds between runs")
    sp.add_argument("--timeout", type=float, default=900, help="give up after this many seconds")
    sp.add_argument("--until", choices=["success", "change", "fail"], default="success")
    sp.add_argument("--lines", type=int, default=15, help="output lines to keep per report")
    sp.add_argument("command", nargs=argparse.REMAINDER)
    add("doctor", cmd_doctor, "check the installation")
    for name, fn in (("install", install.cmd_install), ("uninstall", install.cmd_uninstall)):
        sp = add(name, fn, f"{name} hooks and skills for a host")
        sp.add_argument("--host", default="auto",
                        choices=["auto", "all", *install.HOSTS])
        sp.add_argument("--rules", action="store_true",
                        help="also manage the always-on rules block in ./AGENTS.md")
        sp.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = config.project_root(args.cwd)
    return args.fn(args, root)


if __name__ == "__main__":
    sys.exit(main())
