@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONHOME="
set "PYTHONPATH="
set "BASALT_PY=%~dp0.runtime\python\python.exe"
if not exist "%BASALT_PY%" set "BASALT_PY=%~dp0.venv\Scripts\python.exe"
if not exist "%BASALT_PY%" (echo Run _Install.bat first. & pause & exit /b 1)
"%BASALT_PY%" "%~dp0basalt_manager.py" run "DeepSeek-V4.1-Flash"
pause
