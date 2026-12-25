@echo off
title Toontown
cd /d "%~dp0"

set "TEST=import sys; sys.exit(not ((3, 11) <= sys.version_info[:2] <= (3, 15) and sys.maxsize > 2**32))"
set "TRIED="

:find
set PY=venv\Scripts\python.exe
%PY% -c "%TEST%" >nul 2>&1 && goto run
set PY=py -3.14
%PY% -c "%TEST%" >nul 2>&1 && goto run
set PY=py -3
%PY% -c "%TEST%" >nul 2>&1 && goto run
set PY=python
%PY% -c "%TEST%" >nul 2>&1 && goto run
set PY="%LocalAppData%\Programs\Python\Python314\python.exe"
%PY% -c "%TEST%" >nul 2>&1 && goto run

if defined TRIED goto nopython
echo.
echo   Toontown needs Python 3.14 (64-bit), which is not on this PC.
echo.
choice /c YN /m "  Install it now with Windows Package Manager"
if errorlevel 2 goto nopython
winget install --exact --id Python.Python.3.14
set TRIED=1
goto find

:nopython
echo.
echo   Install Python 3.14 (64-bit) from https://www.python.org/downloads/
echo   and then open "Start Toontown.bat" again.
echo.
pause
exit /b 1

:run
%PY% -m starter
if errorlevel 1 (
    echo.
    echo   The starter closed because of the error above.
    pause
)
