@echo off
setlocal DisableDelayedExpansion
if not exist "%~dp0.pcb\runtime.json" (
  echo Run setup.cmd first.
  pause
  exit /b 2
)
if "%~1"=="" goto start
if not exist "%~f1\." (
  echo Drop a project folder onto this launcher.
  pause
  exit /b 2
)
cd /d "%~f1" || exit /b 2
:start
echo In Codex, start your request with $pcb-design-workflow
"%~dp0pcb.cmd" codex
