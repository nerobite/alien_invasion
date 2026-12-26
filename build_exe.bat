@echo off
cd /d "%~dp0"
set PY=python
python --version >nul 2>&1 || set PY=py
%PY% -c "import pygame" >nul 2>&1 || %PY% -m pip install pygame
%PY% -m pip install pyinstaller || goto fail
%PY% -m PyInstaller --noconfirm --clean alien_invasion.spec || goto fail
echo.
echo DONE: dist\alien_invasion.exe
pause
exit /b 0
:fail
echo.
echo BUILD FAILED - send this window text to Claude
pause
exit /b 1
