: << 'BATCH'
@echo off
REM One file, two shells. cmd.exe runs this block; a POSIX shell skips it as a heredoc
REM and runs the lines after BATCH. Both find a Python 3 and run the hook entry script.
REM Each candidate is probed by running it: on Windows `python3` is often a Store alias
REM that exists on PATH but cannot run. A hook that cannot start must not break the
REM session, so every dead end exits 0.
setlocal
REM Never resolve an interpreter from the project directory the hook runs in.
set "NoDefaultCurrentDirectoryInExePath=1"
set "HOOK=%~dp0switchboard_hook.py"
py -3 -c "" <nul >nul 2>&1 && (py -3 "%HOOK%" %* & exit /b 0)
python -c "" <nul >nul 2>&1 && (python "%HOOK%" %* & exit /b 0)
python3 -c "" <nul >nul 2>&1 && (python3 "%HOOK%" %* & exit /b 0)
exit /b 0
BATCH

case "$0" in
  */*|*\\*) dir="${0%[/\\]*}" ;;
  *) dir="." ;;
esac
for py in python3 python; do
  command -v "$py" >/dev/null 2>&1 || continue
  # Probing costs a process, so do it only where stub interpreters exist.
  if [ "${OS:-}" = "Windows_NT" ] && ! "$py" -c "" </dev/null >/dev/null 2>&1; then
    continue
  fi
  exec "$py" "$dir/switchboard_hook.py" "$@"
done
exit 0
