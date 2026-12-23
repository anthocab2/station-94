@echo off
setlocal
cd /d "%~dp0"
where pyw.exe >nul 2>nul
if not errorlevel 1 (
  start "" pyw.exe -3.12 -I "%~dp0host\station.pyw"
  exit /b
)
where pythonw.exe >nul 2>nul
if not errorlevel 1 (
  start "" pythonw.exe -I "%~dp0host\station.pyw"
  exit /b
)
echo Install Python 3.12 for Windows with Tcl/Tk and the Python launcher.
pause
