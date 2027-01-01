@echo off
rem Execute toute la chaine sous Windows.
rem Si QGIS n'est pas detecte : set "QGIS_ROOT=D:\QGIS" avant de lancer ce script.
setlocal
cd /d "%~dp0.."
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYQGIS="

if defined QGIS_ROOT call :chercher "%QGIS_ROOT%"
if not defined PYQGIS for /d %%D in ("%ProgramFiles%\QGIS 3.*") do call :chercher "%%~D"
if not defined PYQGIS call :chercher "C:\OSGeo4W"
if not defined PYQGIS (
  echo ARRET : python-qgis-ltr.bat introuvable. Definissez QGIS_ROOT, voir README.
  exit /b 1
)
echo Python de QGIS : %PYQGIS%

for %%S in (pipeline_swellendam finalize fix) do (
  echo == %%S.py
  call "%PYQGIS%" "scripts\%%S.py" || exit /b 1
)
echo TERMINE
exit /b 0

:chercher
if exist "%~1\bin\python-qgis.bat" set "PYQGIS=%~1\bin\python-qgis.bat"
if exist "%~1\bin\python-qgis-ltr.bat" set "PYQGIS=%~1\bin\python-qgis-ltr.bat"
exit /b 0
