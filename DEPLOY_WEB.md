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
| Public web deployment | NOT DEPLOYED | Chưa có hosting |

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

## File đã sửa (web runtime)
- task5/patch_pygbag_build.py – xóa thẻ BrowserFS dead-code và ép autorun : 1 sau mỗi lần pygbag build.
- Có test idempotent: tests/test_task5_build.py::test_browserfs_patch_is_idempotent.
- Kết quả index.html: browserfs count = 0, autorun : 1.

## Staging/hosting (khi có quyền deploy)
Một replica, một worker; mount /data, đặt SQLITE_DB_PATH=/data/game.db; giữ JWT_SECRET ổn định; reverse proxy HTTPS trước toàn bộ web/API; không mở trực tiếp cổng Uvicorn ra Internet.

## Buộc đã ghi nhận
- Public web deployment = NOT DEPLOYED (chưa có hosting, chưa được người dùng cho phép phát sinh chi phí).
- Docker CLI không có trong môi trường này => ghi BLOCKED, không triển khai public.
- Automated headless browser test = NOT FULLY VERIFIED (giới hạn môi trường headless Chromium, không phải lỗi game).
- Manual browser test trên Windows đã đạt PASS và thay thế cho phần này trong phạm vi nghiệm thu local.
