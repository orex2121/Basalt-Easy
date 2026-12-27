@echo off
cd /d "%~dp0"
set "PYTHONNOUSERSITE=1"
set "PYTHONHOME="
set "PYTHONPATH="
set "BASALT_PYW=%~dp0.runtime\python\pythonw.exe"
if not exist "%BASALT_PYW%" set "BASALT_PYW=%~dp0.venv\Scripts\pythonw.exe"
if not exist "%BASALT_PYW%" (echo Run _Install.bat first. & pause & exit /b 1)
start "" "%BASALT_PYW%" "%~dp0Basalt Settings.pyw"
