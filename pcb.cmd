@echo off
setlocal DisableDelayedExpansion
set "BOOT=%~dp0.pcb\python-3.14.11\python.exe"
if not exist "%BOOT%" (
  echo setup.cmd / docs\setup.md / docs\setup.en.md
  exit /b 2
)
"%BOOT%" -I -B -X utf8 "%~dp0installer\launch.py" %*
exit /b %errorlevel%
