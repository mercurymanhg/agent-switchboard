"""Shell-command checks: would this print a credential, and is its output unbounded?

The command is split into pipeline segments on unquoted separators, and each segment is
judged by its own command word and arguments. A safe segment never excuses an unsafe one.
"""
from __future__ import annotations

import re
import shlex

SAFE_ENV_SUFFIX = r"(?:example|sample|template|dist|defaults)"
ENV_FILE = re.compile(rf"^(?:[\w-]*\.)?env(?:\.(?!{SAFE_ENV_SUFFIX}\b)[\w-]+)*$|^\.envrc$", re.I)
CRED_FILE = re.compile(
    r"(^|[/\\])(\.aws[/\\]credentials|\.netrc|\.pypirc|\.git-credentials|\.kube[/\\]config|"
    r"\.docker[/\\]config\.json|\.npmrc|\.config[/\\]gh[/\\]hosts\.yml|"
    r"id_(rsa|ed25519|ecdsa|dsa))$|\.(pem|p12|pfx|key|tfvars)$", re.I)

READERS = {"cat", "less", "more", "head", "tail", "bat", "nl", "strings", "xxd", "od", "sed",
           "awk", "grep", "egrep", "fgrep", "rg", "type", "get-content", "gc", "base64",
           "pbcopy", "tac", "cut", "sort", "uniq", "jq", "yq", "diff", "select-string", "sls"}
PATTERN_FIRST = {"sed", "awk", "grep", "egrep", "fgrep", "rg", "jq", "yq", "select-string", "sls"}
CONTAINER_TOOLS = {"docker", "podman", "kubectl", "ssh"}
# Inputs are attacker-influenceable and a hook has seconds, so every scan is bounded.
MAX_COMMAND, MAX_SEGMENT, MAX_SEGMENTS = 20000, 2000, 60
PRINTERS = {"echo", "printf", "print", "write-output", "write-host"}
WRAPPERS = {"sudo", "xargs", "time", "command", "exec", "nohup", "env", "builtin"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd", "eval"}

# SECRET/PASSWORD anywhere in a variable name; TOKEN/KEY only as its last word, so that
# MAX_TOKENS and KEYBOARD_LAYOUT are not treated as secrets.
SECRET_NAME = (r"(?:\w*(?:SECRET|PASSWORD|PASSWD|CREDENTIAL)\w*"
               r"|\w*(?:TOKEN|_KEY|APIKEY)\d*(?![A-Za-z0-9_]))")
SECRET_VAR = re.compile(r"\$\{?(?:env:)?" + SECRET_NAME, re.I)
SECRET_WORD = re.compile(r"^" + SECRET_NAME + r"$", re.I)

TOKEN_PRINTERS = re.compile(
    r"\bgh\s+auth\s+token\b|\bgh\s+auth\s+status\b.*(--show-token|\s-t\b)|"
    r"\baws\s+configure\s+(get\s+\S*(secret|session_token)|export-credentials)|"
    r"\bgcloud\s+auth\s+(application-default\s+)?print-(access|identity)-token\b|"
    r"\baz\s+account\s+get-access-token\b|"
    r"\bsecurity\s+find-(generic|internet)-password\b.*\s-w\b|"
    r"\bkubectl\s+get\s+secrets?\b.*-o\s*(yaml|json|jsonpath|go-template)|"
    r"\bvault\s+(kv\s+get|read)\b|\bop\s+(read|item\s+get)\b|"
    r"\baws\s+secretsmanager\s+get-secret-value\b|"
    r"\baws\s+ssm\s+get-parameters?\b.*--with-decryption", re.I)
SUBSTITUTION = re.compile(r"\$\([^()]*\)|`[^`]*`")


def segments(command: str) -> list:
    """Split on unquoted ; | & and newlines, leaving quotes and $(...) intact."""
    out, buf, quote, depth, i = [], [], "", 0, 0
    while i < len(command):
        ch = command[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < len(command):
                i += 1
                buf.append(command[i])
            elif ch == quote:
                quote = ""
        elif ch in "'\"`":
            quote = ch
            buf.append(ch)
        elif ch == "$" and command[i + 1:i + 2] == "(":
            depth += 1
            buf.append("$(")
            i += 1
        elif ch == ")" and depth:
            depth -= 1
            buf.append(ch)
        elif ch in ";|&\n" and not depth:
            out.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    out.append("".join(buf))
    cleaned = []
    for seg in out:
        seg = seg.strip()
        while len(seg) > 1 and seg[0] + seg[-1] in ("()", "{}"):  # subshell or group
            seg = seg[1:-1].strip()
        if seg:
            cleaned.append(seg)
    return cleaned


def argv(segment: str) -> list:
    """Tokens of one segment with quotes removed and wrappers such as sudo stripped."""
    try:
        tokens = shlex.split(segment, posix=False)
    except ValueError:
        tokens = segment.split()
    tokens = [t[1:-1] if len(t) > 1 and t[0] == t[-1] and t[0] in "'\"" else t for t in tokens]
    while tokens:
        if re.match(r"^[A-Za-z_]\w*=", tokens[0]):
            tokens = tokens[1:]
        elif tokens[0].lower() in WRAPPERS and len(tokens) > 1:
            tokens = tokens[1:]
        else:
            break
    return tokens


def _basename(token: str) -> str:
    return re.split(r"[/\\]", token)[-1]


def _names_only(cmd: str, tokens: list, segment: str) -> bool:
    """Forms that reveal presence or key names but never a value."""
    flags = "".join(t[1:] for t in tokens[1:] if re.match(r"^-[A-Za-z]+$", t))
    if cmd in ("grep", "egrep", "fgrep", "rg"):
        return bool(set(flags) & set("cqlL"))
    if cmd == "sed":
        return "i" in flags
    if cmd == "cut":
        return bool(re.search(r"-d\s*'?=?'?\s*-f\s*1\b", segment))
    if cmd == "awk":
        return bool(re.search(r"print \$1\s*\}", segment))
    return False


def _segment_exposure(segment: str) -> str:
    tokens = argv(segment)
    if not tokens:
        return ""
    cmd = _basename(tokens[0]).lower()
    cmd = cmd[:-4] if cmd.endswith(".exe") else cmd
    args = [t for t in tokens[1:] if not t.startswith("-") and t not in ("<", "<<<")]
    args = [a[1:] if a.startswith("<") else a for a in args]

    if cmd in SHELLS:
        for token in tokens[1:]:
            if " " in token:
                inner = secret_exposure(token)
                if inner:
                    return inner
        return ""
    if [t.lower() for t in tokens] in (["env"], ["printenv"], ["export"], ["export", "-p"]):
        return "dumps the environment"
    if cmd in CONTAINER_TOOLS and tokens[-1] in ("env", "printenv"):
        return "dumps the environment"
    if cmd in ("gci", "ls", "dir", "get-childitem") and any(a.lower().startswith("env:") for a in args):
        return "dumps the environment"
    if cmd == "printenv" and any(SECRET_WORD.match(a) for a in args):
        return "prints a secret variable"
    if cmd in PRINTERS:
        if SECRET_VAR.search(segment):
            return "prints a secret variable"
        if TOKEN_PRINTERS.search(segment):
            return "prints a live token"
        return ""
    if cmd in READERS:
        files = args[1:] if cmd in PATTERN_FIRST else args
        if not _names_only(cmd, tokens, segment):
            if any(ENV_FILE.match(_basename(f)) for f in files):
                return "reads an env file"
            if any(CRED_FILE.search(f) for f in files):
                return "reads a credential file"
    # A token consumed inside $(...) never reaches the transcript, unless the
    # substitution is the whole command.
    if TOKEN_PRINTERS.search(SUBSTITUTION.sub(" ", segment)):
        return "prints a live token"
    return ""


def secret_exposure(command: str) -> str:
    """Why this command would print a credential, or '' when it would not."""
    for segment in segments(command[:MAX_COMMAND])[:MAX_SEGMENTS]:
        why = _segment_exposure(segment[:MAX_SEGMENT])
        if why:
            return why
    return ""


BOUNDED = r"\|\s*(head|tail|wc|grep|rg|jq|less|sort\s*\|\s*head)"
START = r"(?:^|[;&|(]\s*)"
NOISE_RULES = [
    ("git-log", r"\bgit\s+log\b(?!.*(-n\s*\d|\s-\d+|--oneline|--max-count|" + BOUNDED + "))",
     "unbounded `git log`; add `--oneline -n 20`"),
    ("lock-dump", r"\b(cat|less|more|bat)\s+\S*(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|"
                  r"Cargo\.lock|poetry\.lock|uv\.lock|go\.sum|\.min\.(js|css)|\.map)\b",
     "dumping a lockfile or minified file; grep for the entry you need"),
    ("tree", START + r"(ls\s+(-\w+\s+)*-(?-i:\w*R\w*)|tree\b(?!.*\s-L\s*\d)|"
             r"find\s+[./~]\S*(?!.*(-maxdepth|-i?name|-i?path|" + BOUNDED + ")))",
     "unbounded recursive listing; use `git ls-files | head -50`, `tree -L 2` or `find -maxdepth 2`"),
    ("install", START + r"(npm\s+(install|ci|i)\b|yarn(\s+install)?\s*$|pnpm\s+(install|i)\b|"
                r"pip3?\s+install\b)(?!.*(\s-q\b|--quiet|--silent|--no-progress|>\s*\S+|" + BOUNDED + "))",
     "installer output is noise; add `--silent`/`-q` or pipe to `tail -5`"),
    ("logs", r"\b(docker|kubectl|podman)\s+(compose\s+)?logs\b(?!.*(--tail|--since|" + BOUNDED + "))",
     "unbounded logs; add `--tail 100`"),
    ("curl", START + r"curl\b(?!.*(\s-[a-zA-Z]*s|--silent|\s-o\b|--output|\|\s*\w))",
     "`curl` without `-s` prints a progress meter; add `-s` and pipe through `jq` or `head`"),
]
NOISE_RULES = [(k, re.compile(rx, re.I | re.M), tip) for k, rx, tip in NOISE_RULES]


def noise_tips(command: str) -> list:
    command = command[:MAX_SEGMENT]
    return [(key, tip) for key, rx, tip in NOISE_RULES if rx.search(command)]
