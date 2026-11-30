@echo off
chcp 65001 >nul
setlocal

:: Script chạy web local dự phòng cho ngày thi (không cần Internet/hosting)
:: Yêu cầu: .venv đã được tạo và cài requirements

if not exist ".venv\Scripts\activate.bat" (
    echo Chua tim thay .venv. Vui long tao moi truong truoc khi chay script nay.
    pause
    exit /b 1
)

echo ============================================
echo  CHAY WEB LOCAL - TASK 5 (DEMO DU PHONG)
echo ============================================

:: Tao database moi neu chua co (khong xoa DB cu)
if not exist "game.db" (
    echo Tao database moi...
)

:: Dat bien moi truong (khong ghi secret vao source)
set SQLITE_DB_PATH=%CD%\game.db
set JWT_SECRET=%JWT_SECRET%
if "%JWT_SECRET%"=="" (
    echo Canh bao: JWT_SECRET chua duoc dat. Sẽ tao ngau nhien (se reset sau khi dong).
    for /f "usebackq delims=" %%j in (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) do set JWT_SECRET=%%j
    set JWT_SECRET=%JWT_SECRET%
)

set WEB_BUILD_DIR=%CD%\build\web-source\build\web
set ALLOWED_ORIGINS=http://127.0.0.1:8000

echo.
echo Buoc 1: Kiem tra build web...
if not exist "%WEB_BUILD_DIR%\index.html" (
    echo Chua tim thay build web. Dang chay python -m task5.build_web ...
    call .venv\Scripts\python.exe -m task5.build_web
    if errorlevel 1 (
        echo Build web that bai. Vui long kiem tra loi tren.
        pause
        exit /b 1
    )
)

echo.
echo Buoc 2: Khoi dong FastAPI tai http://127.0.0.1:8000
echo Truy cập: http://127.0.0.1:8000/web/
echo.
call .venv\Scripts\python.exe -m uvicorn task5.server.app:app --host 127.0.0.1 --port 8000

endlocal