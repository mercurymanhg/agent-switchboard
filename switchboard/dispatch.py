"""Hook entry point: `dispatch.py <EventName> [--host claude|codex|copilot|gemini|cursor]`.

Reads the host's JSON on stdin, runs the enabled features, writes the host's reply shape.
A hook must never break the session it serves, so every failure ends in exit 0.
"""
from __future__ import annotations

import json
import sys
import time
import traceback

from . import config, features, state
from .hosts import CAN_INJECT, Reply, normalise, render


def handle(payload: dict, event_arg: str = "", host: str = "") -> str:
    ev = normalise(payload, event_arg, host)
    if ev is None:
        return ""
    root = config.project_root(ev.cwd or None)
    cfg = config.load(root)
    if not any(cfg["features"].values()):
        return ""
    if ev.name == "prompt" and ev.prompt.lstrip().startswith("!raw"):
        return ""

    sess = state.load_session(root, ev.session_id)
    if ev.name == "session_start" and ev.session_id == "default" \
            and ev.source not in ("resume", "compact"):
        # No id from the host: a session start is the only boundary we get.
        sess = state.new_session("default")
    if ev.name == "session_start" and ev.source in ("compact", "clear"):
        features.after_compact(ev, cfg, sess, Reply(), root)
    reply = Reply()
    for switch, feature in features.PIPELINE.get(ev.name, []):
        if switch is None or config.on(cfg, switch):
            feature(ev, cfg, sess, reply, root)
        if reply.deny:
            break

    if reply.deny:
        reply.context = []  # the deny is the whole reply; queued notes wait for the next event
    elif ev.name in CAN_INJECT[ev.host]:
        reply.context = sess["pending"] + reply.context
        sess["pending"] = []
    elif reply.context:
        sess["pending"] = (sess["pending"] + reply.context)[-6:]
        reply.context = []
    state.save_session(root, sess)
    return render(ev, reply)


def main(argv: list | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    event_arg = argv[0] if argv and not argv[0].startswith("-") else ""
    host = argv[argv.index("--host") + 1] if "--host" in argv[:-1] else ""
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        out = handle(payload if isinstance(payload, dict) else {}, event_arg, host)
        if out:
            sys.stdout.write(out)
    except Exception:  # noqa: BLE001 - fail open by design, but leave a trace
        try:
            log = config.home() / "errors.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            if log.exists() and log.stat().st_size > 262144:
                log.unlink()
            with log.open("a", encoding="utf-8") as fh:
                fh.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} {event_arg}\n{traceback.format_exc()}")
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
