@echo off
chcp 65001 >nul
setlocal

:: ============================================================================
/// SCRIPT CHẠY DEMO CÔNG KHAI TASK 5 (CLOUDFLARE QUICK TUNNEL)
/// Yêu cầu: .venv đã được tạo và cài requirements
/// Lưu ý: URL tạm thời từ trycloudflare.com, chỉ dùng demo trước ngày thi
/// ============================================================================

if not exist ".venv\Scripts\activate.bat" (
    echo Chua tim thay .venv. Vui long tao moi truong truoc khi chay script nay.
    pause
    exit /b 1
)

echo ============================================================================
echo  CHAY DEMO CONG KHAI - TASK 5 (CLOUDFLARE QUICK TUNNEL)
echo ============================================================================

:: Dat bien moi truong (khong ghi secret vao source)
set SQLITE_DB_PATH=%CD%\game_demo.db
set JWT_SECRET=%JWT_SECRET%
if "%JWT_SECRET%"=="" (
    echo Canh bao: JWT_SECRET chua duoc dat. Sẽ tao ngau nhien.
    for /f "usebackq delims=" %%j in (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) do set JWT_SECRET=%%j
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
echo Truy cap web: http://127.0.0.1:8000/web/
echo.
start "FastAPI" .venv\Scripts\python.exe -m uvicorn task5.server.app:app --host 127.0.0.1 --port 8000

echo.
echo Buoc 3: Khoi dong Cloudflare tunnel...
echo.
echo Truy cập URL HTTPS từ output của cloudflared bên dưới.
echo De dung tunnel: Ctrl+C de dung, hoac chay taskkill /f /im cloudflared.exe
echo.
call C:\Users\Admin\Documents\PythonProject16-mapB-integration\cloudflared.exe tunnel --url http://127.0.0.1:8000

endlocal