@echo off
setlocal
pushd "%~dp0app" || goto missing
if not exist wizard.py goto missing
for %%P in ("py -3.12" "py -3.11" "py -3" "python") do (
  %%~P -E -s -c "import sys, tkinter, venv; sys.exit(sys.version_info < (3,10))" >nul 2>&1
  if not errorlevel 1 (
    %%~P -E -s wizard.py
    if errorlevel 1 pause
    popd
    exit /b
  )
)
echo Install Windows Python 3.12 with Tcl/Tk and the Python launcher.
echo https://www.python.org/downloads/windows/
pause
exit /b 1
:missing
echo Extract the entire ZIP before opening Setup.cmd. Keep the app folder next to it.
pause
exit /b 1
