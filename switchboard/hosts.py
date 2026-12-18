"""Host adapters: one normalised event in, one host-shaped reply out.

Dialects
  claude   Claude Code, Codex, and Copilot CLI when it is given PascalCase event names
           (all three use snake_case fields and the hookSpecificOutput reply shape)
  copilot  Copilot CLI native hooks (camelCase events and fields)
  gemini   Gemini CLI (BeforeAgent / BeforeTool / AfterTool ...)
  cursor   Cursor-style hooks.json (beforeSubmitPrompt / beforeShellExecution ...)
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

CANON = {
    "sessionstart": "session_start",
    "userpromptsubmit": "prompt",
    "userpromptsubmitted": "prompt",
    "beforeagent": "prompt",
    "beforesubmitprompt": "prompt",
    "pretooluse": "pre_tool",
    "beforetool": "pre_tool",
    "beforeshellexecution": "pre_tool",
    "posttooluse": "post_tool",
    "aftertool": "post_tool",
    "precompact": "pre_compact",
    "precompress": "pre_compact",
    "stop": "stop",
    "agentstop": "stop",
    "afteragent": "stop",
    "sessionend": "session_end",
}

SHELL_TOOLS = {
    "bash", "powershell", "shell", "run_shell_command", "local_shell", "exec_command",
    "terminal", "run_terminal_cmd", "run_in_terminal",
}
EDIT_TOOLS = {
    "edit", "write", "multiedit", "notebookedit", "apply_patch", "write_file", "replace",
    "create", "edit_file", "str_replace_editor", "str_replace_based_edit_tool", "create_file",
}

# Canonical events on which each dialect accepts model-visible context. Anything a
# feature says on another event is queued and delivered at the next one listed here.
CAN_INJECT = {
    "claude": {"session_start", "prompt", "pre_tool", "post_tool"},
    "gemini": {"session_start", "prompt", "post_tool"},
    "copilot": {"session_start", "post_tool"},
    "cursor": {"session_start", "post_tool"},
}

GEMINI_EVENTS = {"beforeagent", "beforetool", "aftertool", "afteragent", "precompress"}


@dataclass
class Event:
    host: str
    name: str            # canonical
    raw_name: str        # as the host spells it
    session_id: str = "default"
    cwd: str = ""
    prompt: str = ""
    tool: str = ""
    is_shell: bool = False
    is_edit: bool = False
    command: str = ""
    file_path: str = ""
    output: str = ""
    transcript_path: str = ""
    source: str = ""
    stop_active: bool = False
    raw: dict = field(default_factory=dict)


@dataclass
class Reply:
    context: list = field(default_factory=list)
    deny: str = ""        # pre_tool: refuse the call, with the reason
    followup: str = ""    # stop: keep going, with this instruction


def detect_host(payload: dict, raw_name: str) -> str:
    if "cursor_version" in payload or "conversation_id" in payload:
        return "cursor"
    if "sessionId" in payload or "toolName" in payload:
        return "copilot"
    if raw_name.lower() in GEMINI_EVENTS:
        return "gemini"
    return "claude"


def _text(value) -> str:
    if value is None:
        return ""
    return value if isinstance(value, str) else json.dumps(value, default=str)


def _as_dict(value) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {"command": value}
        except ValueError:
            return {"command": value}
    return {}


def _patched_file(patch: str) -> str:
    m = re.search(r"^\*\*\* (?:Update|Add|Delete) File: (.+)$", patch, re.M)
    return m.group(1).strip() if m else ""


def normalise(payload: dict, event_arg: str = "", host: str = "") -> Event | None:
    raw_name = event_arg or _text(payload.get("hook_event_name"))
    name = CANON.get(raw_name.lower())
    if not name:
        return None
    host = "claude" if host == "codex" else host
    if host not in CAN_INJECT:
        host = detect_host(payload, raw_name)

    roots = payload.get("workspace_roots") or []
    ev = Event(
        host=host,
        name=name,
        raw_name=raw_name,
        session_id=_text(payload.get("session_id") or payload.get("sessionId")
                         or payload.get("conversation_id")) or "default",
        cwd=_text(payload.get("cwd")) or (_text(roots[0]) if roots else ""),
        prompt=_text(payload.get("prompt") or payload.get("initialPrompt")),
        transcript_path=_text(payload.get("transcript_path")),
        source=_text(payload.get("source") or payload.get("trigger")),
        stop_active=bool(payload.get("stop_hook_active")),
        raw=payload,
    )

    if name in ("pre_tool", "post_tool"):
        tool_input = _as_dict(payload.get("tool_input") or payload.get("toolArgs"))
        ev.tool = _text(payload.get("tool_name") or payload.get("toolName"))
        if raw_name.lower() == "beforeshellexecution":
            ev.tool, tool_input = "shell", {"command": _text(payload.get("command"))}
        low = ev.tool.lower()
        ev.is_shell = low in SHELL_TOOLS
        ev.is_edit = low in EDIT_TOOLS
        ev.command = _text(tool_input.get("command") or tool_input.get("cmd")) if ev.is_shell else ""
        if ev.is_edit:
            ev.file_path = _text(
                tool_input.get("file_path") or tool_input.get("path")
                or tool_input.get("filePath") or tool_input.get("notebook_path")
            ) or _patched_file(_text(tool_input.get("command") or tool_input.get("input")))
        ev.output = _text(
            payload.get("tool_response") or payload.get("tool_output")
            or payload.get("toolResult") or payload.get("output")
        )
    return ev


def render(ev: Event, reply: Reply) -> str:
    """The JSON a host expects on stdout, or '' when there is nothing to say."""
    ctx = "\n".join(reply.context)
    out: dict = {}

    if ev.host == "claude":
        if reply.deny and ev.name == "pre_tool":
            out["hookSpecificOutput"] = {
                "hookEventName": ev.raw_name,
                "permissionDecision": "deny",
                "permissionDecisionReason": reply.deny,
            }
        elif reply.followup and ev.name == "stop":
            out = {"decision": "block", "reason": reply.followup}
        elif ctx:
            out["hookSpecificOutput"] = {"hookEventName": ev.raw_name, "additionalContext": ctx}

    elif ev.host == "gemini":
        if reply.deny and ev.name == "pre_tool":
            out = {"decision": "deny", "reason": reply.deny}
        elif reply.followup and ev.name == "stop":
            out = {"decision": "deny", "reason": reply.followup}
        elif ctx:
            out["hookSpecificOutput"] = {"hookEventName": ev.raw_name, "additionalContext": ctx}

    elif ev.host == "copilot":
        if reply.deny and ev.name == "pre_tool":
            out = {"permissionDecision": "deny", "permissionDecisionReason": reply.deny}
        elif ctx:
            out = {"additionalContext": ctx}

    elif ev.host == "cursor":
        if reply.deny and ev.name == "pre_tool":
            out = {"permission": "deny", "user_message": reply.deny, "agent_message": reply.deny}
        elif reply.followup and ev.name == "stop":
            out = {"followup_message": reply.followup}
        elif ctx:
            out = {"additional_context": ctx}

    return json.dumps(out) if out else ""
