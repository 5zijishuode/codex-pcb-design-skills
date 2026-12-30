@echo off
setlocal DisableDelayedExpansion
if not exist "%~dp0.pcb\runtime.json" goto manual
if /i "%~1"=="--advanced" "%~dp0pcb.cmd" sim --config "%~dp0examples\demo\advanced.json" --open
if /i "%~1"=="--test" "%~dp0pcb.cmd" sim --demo
if "%~1"=="" "%~dp0pcb.cmd" sim --demo --open
"%~dp0pcb.cmd" sim --config "%~f1" --open
:manual
if not defined KICAD_PYTHON set "KICAD_PYTHON=%ProgramFiles%\KiCad\10.0\bin\python.exe"
if not exist "%KICAD_PYTHON%" (
  echo Please set KICAD_PYTHON. See docs\setup.md.
  exit /b 2
)
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
set "PYTHONPATH="
set "PY=%KICAD_PYTHON%"
set "RUN=%~dp0skills\pcb-design-workflow\scripts\sim\run.py"
if /i "%~1"=="--advanced" (
  "%PY%" "%RUN%" --config "%~dp0examples\demo\advanced.json" --open
  exit /b
)
if /i "%~1"=="--test" (
  "%PY%" "%RUN%" --demo
  exit /b
)
if "%~1"=="" (
  "%PY%" "%RUN%" --demo --open
) else (
  "%PY%" "%RUN%" --config "%~f1" --open
)
if errorlevel 1 pause
