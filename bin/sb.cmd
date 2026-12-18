@echo off
setlocal
set "NoDefaultCurrentDirectoryInExePath=1"
py -3 -c "" <nul >nul 2>&1 && goto :py
python -c "" <nul >nul 2>&1 && goto :python
python3 "%~dp0sb" %*
exit /b %ERRORLEVEL%
:py
py -3 "%~dp0sb" %*
exit /b %ERRORLEVEL%
:python
python "%~dp0sb" %*
exit /b %ERRORLEVEL%
