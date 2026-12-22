@echo off
setlocal
cd /d "%~dp0.."
where py >nul 2>&1
if not errorlevel 1 (set "PYTHON_CMD=py -3.12") else (set "PYTHON_CMD=python")
%PYTHON_CMD% -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))"
if errorlevel 1 (
    echo FEHLER: Fuer den EXE-Build wird Python 3.12 benoetigt.
    goto :error
)
%PYTHON_CMD% packaging\build.py all --local
if errorlevel 1 goto :error
if /i "%~1"=="/nopause" exit /b 0
explorer "%~dp0..\dist"
pause
exit /b 0
:error
echo FEHLER: Build fehlgeschlagen.
if /i "%~1"=="/nopause" exit /b 1
pause
exit /b 1
