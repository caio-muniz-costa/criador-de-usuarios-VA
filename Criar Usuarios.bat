@echo off
chcp 65001 >nul
title Criador de Usuarios - Volvo Academy
cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call "venv\Scripts\activate.bat"
) else (
    echo [Aviso] Ambiente virtual "venv" nao encontrado. Usando o Python do sistema.
)

python main.py

echo.
pause
