# FINAL RELEASE ACCEPTANCE — PythonProject16 MAP B

## 1. Kết quả cuối cùng

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| pytest | **220 passed**, 7 subtests passed | pytest-final.log |
| Compileall | PASS | exit 0 |
| Pygbag build | PASS | \build\web-source\build\web |
| Backend Map B | 60/60 request thành công, 0 HTTP 503/SQLite busy | load-final.log |
| Backend Legacy | 56/56 request thành công, 0 HTTP 503/SQLite busy | load-final.log |
| Desktop gameplay | Đăng ký, đăng nhập, Map Scene B, 30 marker, NPC, điều tra, manh mối, quiz, hoàn thành, đóng cửa sổ trong fade — PASS | desktop-map-final.png, desktop-completed-final.png |
| Browser canvas (manual, Windows) | Map B chạy trong trình duyệt, login → map, 30 sự kiện, đổi tài khoản — PASS | Người dùng kiểm thử trực tiếp |
| Browser automation (headless) | NOT FULLY VERIFIED | Giới hạn môi trường headless Chromium, không phải lỗi game |
| Public web deployment (Cloudflare Tunnel) | PASS | https://carrier-much-demo-beginners.trycloudflare.com |

## 2. Sửa lỗi web runtime (Pygbag 0.9.3)

### Root cause
Pygbag 0.9.3 template injects dead-code `<script src="https://pygame-web.github.io/cdn/0.9.3//browserfs.min.js"></script>` vào index.html header, trả về 404 và chặn BrowserFS initialization. Template cũng dùng `autorun : 0` chờ User Media Engagement (UME) không bao giờ phát trong headless Chromium.

### File sửa
- `task5/patch_pygbag_build.py` – xóa thẻ BrowserFS dead-code và ép `autorun : 1` sau mỗi lần pygbag build.

### Kết quả
- index.html: browserfs count = 0, autorun : 1
- Có test idempotent: `tests/test_task5_build.py::test_browserfs_patch_is_idempotent`

## 3. Trạng thái nghiệm thu cuối cùng

| Hạng mục | Kết quả |
|---|---|
| SCORING | PASS |
| REVIEW | PASS |
| PROGRESS SAVE | PASS |
| DESKTOP RUNTIME | PASS |
| BACKEND RUNTIME | PASS |
| WEB BUILD | PASS |
| WEB RUNTIME MANUAL | PASS |
| WEB AUTOMATION HEADLESS | NOT FULLY VERIFIED |
| LOCAL WEB DEPLOYMENT | PASS |
| PUBLIC WEB DEPLOYMENT | PASS (Cloudflare Tunnel: https://carrier-much-demo-beginners.trycloudflare.com) |
| TASK 5 LOCAL ACCEPTANCE | YES |

## 4. Buộc

- Public web deployment qua Cloudflare Quick Tunnel: PASS (URL tạm thời từ trycloudflare.com, chỉ dùng demo trước ngày thi)
- Docker CLI không có trong môi trường này ⇒ ghi BLOCKED, không triển khai public production
- Automated headless browser test = NOT FULLY VERIFIED (giới hạn môi trường)

## 5. Kết luận

**Final Acceptance = YES (có điều kiện)**: Map Scene B đã trở thành bản đồ gameplay chính; Task 4 và Task 5 vẫn hoạt động đầy đủ; tất cả kiểm thử desktop, backend, browser runtime manual và public web deployment qua Cloudflare Tunnel đã PASS. Docker không thể thực hiện trong môi trường này ⇒ ghi BLOCKED, không triển khai public production.

Chốt phiên bản hiện tại làm baseline chính thức của Task 5. Không tiếp tục vòng lặp cải tiến không cần thiết.
