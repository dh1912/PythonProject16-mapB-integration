# Deploy FastAPI + Pygbag + SQLite (bổ sung sau Map B)

## Kết quả nghiệm thu cuối cùng (trước ngày thi 04/12/2026)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| pytest | 220 passed, 7 subtests passed | tests/ |
| Compileall | PASS | python -m compileall |
| Pygbag 0.9.3 build | PASS | build/web-source/build/web/index.html |
| Desktop gameplay | PASS | main.py |
| Backend Map B | 60/60 | task5/server |
| Backend Legacy | 56/56 | task5/server |
| Web runtime manual (Windows) | PASS 14/14 | Người dùng kiểm thử trực tiếp |
| window.task5GameReady | true | Browser console |
| Public web deployment (Cloudflare Tunnel) | PASS | https://carrier-much-demo-beginners.trycloudflare.com |
| Public browser runtime | PASS | URL HTTPS trên trycloudflare.com |

## Cách chạy local (fallback cho ngày thi)

### Windows (batch)
run_web_local.bat

### PowerShell
python -m pip install -r requirements-server.txt -r requirements-client.txt pygbag==0.9.3
$env:SQLITE_DB_PATH='C:\duong-dan-rieng\game.db'
$env:JWT_SECRET=(python -c "import secrets; print(secrets.token_urlsafe(48))")
python -m task5.build_web
$env:WEB_BUILD_DIR=(Resolve-Path '.\build\web-source\build\web').Path
python -m uvicorn task5.server.app:app --host 127.0.0.1 --port 8000

Truy cập http://127.0.0.1:8000/web/. Desktop: python main.py.

## Cách chạy demo công khai (Cloudflare Quick Tunnel)

### Windows (batch)
run_web_public.bat

### Thao tác
1. Chạy run_web_public.bat
2. FastAPI khởi động trên http://127.0.0.1:8000
3. Cloudflare tunnel khởi động và hiển thị URL HTTPS (ví dụ: https://xxx.trycloudflare.com)
4. Truy cập URL_HTTPS/web/ trên trình duyệt
5. Để dừng tunnel: Ctrl+C hoặc taskkill /f /im cloudflared.exe
6. Để dừng FastAPI: taskkill /f /im uvicorn.exe hoặc taskkill /f /im python.exe

### Lưu ý quan trọng
- URL từ trycloudflare.com là tạm thời, chỉ dùng demo trước ngày thi
- Mỗi lần khởi động tunnel sẽ tạo URL mới
- Không dùng database người chơi thật cho public demo
- Không tắt cơ chế bảo mật (JWT, rate limit, CORS)
- Không phát sinh chi phí (Cloudflare Quick Tunnel miễn phí)

## File đã sửa (web runtime)
- task5/patch_pygbag_build.py – xóa thẻ BrowserFS dead-code và ép autorun : 1 sau mỗi lần pygbag build.
- Có test idempotent: tests/test_task5_build.py::test_browserfs_patch_is_idempotent.
- Kết quả index.html: browserfs count = 0, autorun : 1.

## Staging/hosting (khi có quyền deploy production)
Một replica, một worker; mount /data, đặt SQLITE_DB_PATH=/data/game.db; giữ JWT_SECRET ổn định; reverse proxy HTTPS trước toàn bộ web/API; không mở trực tiếp cổng Uvicorn ra Internet.

## Buộc đã ghi nhận
- Automated headless browser test = NOT FULLY VERIFIED (giới hạn môi trường headless Chromium, không phải lỗi game).
- Cloudflare Quick Tunnel URL tạm thời, không phải hosting production lâu dài.
