@echo off
chcp 65001 >nul
rem Compila ALBIOSTOCK en Windows.
rem
rem Antes de correrlo hace falta tener Python instalado (con Tcl/Tk).
rem Para Windows 7 usa Python 3.8; para Windows 8/10/11, Python 3.10 o superior.
rem
rem Uso:
rem   packaging\build_windows.bat
rem   packaging\build_windows.bat --onefile
setlocal

cd /d "%~dp0.."

where python >nul 2>nul
if errorlevel 1 (
    echo No se encontro Python en el PATH.
    echo Instala Python desde https://www.python.org/downloads/ y volve a intentar.
    pause
    exit /b 1
)

python -c "import tkinter" >nul 2>nul
if errorlevel 1 (
    echo Este Python no tiene Tkinter.
    echo Reinstala Python marcando la opcion "tcl/tk and IDLE".
    pause
    exit /b 1
)

if not exist ".venv-build" (
    python -m venv .venv-build
    if errorlevel 1 (
        echo No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
)
call .venv-build\Scripts\activate.bat

python -m pip install --upgrade pip
python -m pip install -r packaging\requirements-build.txt
if errorlevel 1 (
    echo Fallo la instalacion de PyInstaller.
    pause
    exit /b 1
)

python build.py %*
if errorlevel 1 (
    echo.
    echo La compilacion fallo.
    pause
    exit /b 1
)

echo.
echo Listo. El resultado esta en la carpeta dist\.
pause
