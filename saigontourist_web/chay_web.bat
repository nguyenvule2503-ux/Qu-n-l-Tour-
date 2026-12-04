@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Saigontourist CRM - Khoi chay Website

echo ============================================================
echo   SAIGONTOURIST CRM - KHOI CHAY WEBSITE QUAN TRI
echo ============================================================
echo.

:: Tim trinh thong dich Python (python hoac py)
set "PY_CMD="
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=py"
    )
)

if "%PY_CMD%"=="" (
    echo [LOI] May tinh nay chua cai Python hoac chua them vao PATH.
    echo Vui long tai Python 3.10+ tai https://www.python.org/downloads/
    echo Luu y: Tich chon "Add Python to PATH" khi cai dat.
    echo.
    pause
    exit /b 1
)

:: Kiem tra thu vien web, tu dong cai dat neu con thieu
%PY_CMD% -c "import starlette, uvicorn, jinja2, itsdangerous, multipart" >nul 2>nul
if not %errorlevel%==0 (
    echo [1/2] Dang cai dat cac thu vien web can thiet...
    %PY_CMD% -m pip install starlette uvicorn Jinja2 itsdangerous python-multipart
    if not %errorlevel%==0 (
        echo.
        echo [LOI] Khong the cai dat thu vien. Vui long kiem tra ket noi mang.
        pause
        exit /b 1
    )
) else (
    echo [1/2] Thu vien da san sang.
)

echo [2/2] Dang khoi dong may chu tai http://127.0.0.1:8000 ...
echo       Tai khoan mac dinh: admin / admin123
echo       (Giu cua so nay mo trong suot qua trinh su dung web)
echo.

:: Mo trinh duyet sau 2 giay
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"

%PY_CMD% server.py
if not %errorlevel%==0 (
    echo.
    echo [THONG BAO] May chu da dung hoac cong 8000 dang duoc su dung.
    pause
)
