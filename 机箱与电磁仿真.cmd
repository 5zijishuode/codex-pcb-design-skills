@echo off
setlocal DisableDelayedExpansion
if not exist "%~dp0.pcb\runtime.json" goto manual
if "%~1"=="" "%~dp0pcb.cmd" sim --config "%~dp0examples\demo\advanced.json" --open
"%~dp0pcb.cmd" sim --config "%~f1" --open
:manual
if not defined KICAD_PYTHON set "KICAD_PYTHON=%ProgramFiles%\KiCad\10.0\bin\python.exe"
if not exist "%KICAD_PYTHON%" (
  echo Please set KICAD_PYTHON. See docs\setup.md.
  exit /b 2
)
set "PYTHONPATH="
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "CFG=%~dp0examples\demo\advanced.json"
if not "%~1"=="" set "CFG=%~f1"
"%KICAD_PYTHON%" "%~dp0skills\pcb-design-workflow\scripts\sim\run.py" --config "%CFG%" --open
if errorlevel 1 pause
