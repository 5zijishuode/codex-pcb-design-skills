@echo off
setlocal DisableDelayedExpansion
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
set "RC=%errorlevel%"
if not "%RC%"=="0" echo docs\setup.md / docs\setup.en.md / .pcb\install.log
if "%~1"=="" pause
exit /b %RC%
