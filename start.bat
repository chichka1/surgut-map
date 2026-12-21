@echo off
setlocal
rem Let Windows PowerShell discover its own built-in modules.
set "PSModulePath="
cd /d "%~dp0" || exit /b 1
if not exist "scripts\launch.py" (
    echo Extract the entire project ZIP before running start.bat.
    goto failed
)
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" scripts\launch.py
    goto done
)
py -3.12 -V >nul 2>&1
if errorlevel 1 goto python
py -3.12 scripts\launch.py
goto done
:python
python -V >nul 2>&1
if errorlevel 1 (
    echo Install Python 3.12 with the Python Launcher or add Python to PATH.
    goto failed
)
python scripts\launch.py
:done
if not errorlevel 1 exit /b 0
:failed
echo See the error above and README.md.
pause
exit /b 1
