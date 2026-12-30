@echo off
setlocal DisableDelayedExpansion
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
set "RC=%errorlevel%"
if not "%RC%"=="0" echo Setup incomplete. See docs\setup.md and .pcb\install.log if available.
if "%~1"=="" pause
exit /b %RC%
