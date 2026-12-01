# 06_WEB_DEPLOYMENT.md – Giải thích Pygbag, WASM, Cloudflare Tunnel

## File nguồn

- `task5/build_web.py` – Staging Pygbag build, xóa đáp án trong WASM
- `task5/patch_pygbag_build.py` – Xóa BrowserFS dead-code, ép autorun: 1
- `task5/main_web.py` – Entry point cho Pygbag (WASM)
- `run_web_local.bat` – Chạy web local dự phòng
- `run_web_public.bat` – Chạy demo công khai qua Cloudflare Tunnel
- `DEPLOY_WEB.md` – Hướng dẫn triển khai chi tiết

## Pygbag (Python/Pygame → WebAssembly)

Pygbag đóng gói code Python và pygame-ce thành WASM (WebAssembly), cho phép chạy game trực tiếp trong trình duyệt mà không cần cài đặt Python.

- Phiên bản: 0.9.3
- CDN: `https://pygame-web.github.io/cdn/0.9.3/`
- Kích thước canvas: 1280×720
- Python: 3.12 (trong WASM)

## Vấn đề BrowserFS và cách sửa

Pygbag 0.9.3 template injects dead-code `<script src="https://pygame-web.github.io/cdn/0.9.3//browserfs.min.js"></script>` vào index.html. File này trả về 404 và chặn BrowserFS initialization.

### File sửa: `task5/patch_pygbag_build.py`

```python
_BROWSERFS_TAG = '<script src="https://pygame-web.github.io/cdn/0.9.3//browserfs.min.js"></script>'

def patch_build(build_dir: Path) -> bool:
    index = build_dir / "index.html"
    html = index.read_text(encoding="utf-8")
    if "autorun : 0" in html:
        html = html.replace("autorun : 0", "autorun : 1")
    changed = False
    if _BROWSERFS_TAG in html:
        html = html.replace(_BROWSERFS_TAG + "\n", "")
        html = html.replace(_BROWSERFS_TAG, "")
        changed = True
    if changed:
        index.write_text(html, encoding="utf-8", newline="")
    return changed
```

- Xóa thẻ BrowserFS dead-code (trả về 404, không dùng).
- Ép `autorun : 1` để game tự động khởi động sau khi WASM load, không cần click (quan trọng cho headless Chromium).
- Có test idempotent: `tests/test_task5_build.py::test_browserfs_patch_is_idempotent`.

## Kết quả index.html sau khi patch

| Thứ tự | Nội dung | Giá trị |
|--------|----------|---------|
| browserfs count | Số lần xuất hiện "browserfs" | 0 |
| autorun | Giá trị autorun | 1 |

## main_web.py – Entry point WASM

```python
if sys.platform == "emscripten":
    import config
    config.TASK5_SERVER_ENABLED = True
    import platform
    config.TASK5_API_URL = str(platform.window.location.origin)
    import pygame
    from pathlib import Path
    font_file = Path(__file__).resolve().parent / "assets" / "fonts" / "NotoSans.ttf"
    ...
```

- `sys.platform == "emscripten"`: Phát hiện đang chạy trong WASM.
- `TASK5_API_URL = platform.window.location.origin`: API cùng origin, không trỏ về localhost.
- `task5GameReady = True`: Đánh dấu game đã sẵn sàng sau frame thật.
- `?acceptance=1`: Bật chế độ chẩn đoán đầu vào (chỉ khi nghiệm thu).

## Cloudflare Quick Tunnel

Công cụ miễn phí từ Cloudflare để tạo URL HTTPS công khai tạm thời từ localhost.

### Cách chạy

```
run_web_public.bat
```

1. FastAPI khởi động trên `http://127.0.0.1:8000`.
2. Cloudflare tunnel khởi động và hiển thị URL HTTPS (ví dụ: `https://xxx.trycloudflare.com`).
3. Truy cập `URL_HTTPS/web/` trên trình duyệt.

### Lưu ý

- URL từ trycloudflare.com là tạm thời, thay đổi mỗi lần khởi động tunnel.
- Chỉ dùng demo trước ngày thi 04/12/2026.
- Không phải hosting production lâu dài.
- Không phát sinh chi phí (Cloudflare Quick Tunnel miễn phí).
- Không dùng database người chơi thật cho public demo.
- Không tắt cơ chế bảo mật (JWT, rate limit, CORS).

## Hai file BAT khởi động

| File | Mục đích |
|------|----------|
| `run_web_local.bat` | Chạy web local (fallback), không cần Internet |
| `run_web_public.bat` | Chạy demo công khai qua Cloudflare Tunnel |

Cả hai file đều không ghi secret vào source, lấy `JWT_SECRET` từ biến môi trường hoặc tạo ngẫu nhiên.
