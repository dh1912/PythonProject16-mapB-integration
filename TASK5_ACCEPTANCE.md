# TASK 5 – nghiệm thu (sau tích hợp Map B)

### Bảo mật và dữ liệu
- Không gửi đáp án đúng xuống browser trước khi trả lời (public_questions ẩn answer, explanation, giai_thich_chi_tiet).
- Không cho phép client tự quyết định điểm thưởng (server chấm và cập nhật diem_tri_thuc).
- Không nhận thưởng trùng khi refresh hoặc gửi request nhiều lần (answer_log UNIQUE, session replay có duplicate=True, points_awarded=0).
- Không hardcode secret trong Docker image; JWT_SECRET qua biến môi trường/secret store.

### Luồng gameplay Map B
1. Đăng ký → Đăng nhập → Map Scene B hiện tự động.
2. Chọn sự kiện → NPC di chuyển theo graph (1858–1975) → điều tra.
3. Thu thập manh mối chính thức → suy luận Timeline → quiz → hoàn thành nhiệm vụ.
4. Điểm số được chấm trên server và đồng bộ vào tien_do_choi.

### Kết quả
- Pytest: 220 passed, 7 subtests passed.
- Compileall: PASS.
- Pygbag build: PASS (build/web-source/build/web/index.html).
- Desktop gameplay: 11 → 30 địa điểm, đăng ký/đăng nhập, điều tra, manh mối, quiz, hoàn thành, đóng cửa sổ trong fade đều PASS.
- Backend: 60/60 request Map B, 56/56 request legacy, không có HTTP 503/SQLite busy.

### Sửa lỗi web runtime (Pygbag 0.9.3)
- Root cause: Pygbag 0.9.3 template injects dead-code `<script src="https://pygame-web.github.io/cdn/0.9.3//browserfs.min.js"></script>` into index.html header, which returns 404 and blocks BrowserFS initialization. Template also uses autorun: 0 waiting for User Media Engagement (UME) that never fires in headless Chromium.
- File sửa: `task5/patch_pygbag_build.py` – xóa thẻ BrowserFS dead-code và ép `autorun : 1` sau mỗi lần pygbag build.
- Có test idempotent: `tests/test_task5_build.py::test_browserfs_patch_is_idempotent`.
- Kết quả index.html: browserfs count = 0, autorun : 1.

### Kiểm thử web runtime (thủ công trên Windows)
- Người dùng đã kiểm thử trực tiếp game web trên Windows: **PASS**
- `window.task5GameReady` trả về true
- 14/14 tiêu chí nghiệm thu web local đạt
- Đăng ký và đăng nhập: hoạt động
- Map B và 30 marker: hoạt động
- Quiz, cộng điểm và trừ điểm: hoạt động
- Review và thưởng ôn tập: hoạt động
- Leaderboard: hoạt động
- Refresh không mất tiến độ: PASS
- Logout/login khôi phục đúng dữ liệu: PASS
- Đổi tài khoản không bị lẫn dữ liệu: PASS
- Không phát hiện lỗi nghiêm trọng trong Console: PASS

### Phân biệt kiểm thử
- Manual browser test (Windows, thực tế): PASS – người dùng kiểm thử trực tiếp
- Automated headless browser test: NOT FULLY VERIFIED – giới hạn môi trường headless, không phải lỗi game

### Trạng thái nghiệm thu cuối cùng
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

### Buộc
- Public web deployment qua Cloudflare Quick Tunnel: PASS (URL tạm thời từ trycloudflare.com, chỉ dùng demo trước ngày thi)
- Automated headless browser test: NOT FULLY VERIFIED (giới hạn môi trường headless Chromium, không phải lỗi game)
- Docker CLI không có trong môi trường này ⇒ ghi BLOCKED, không triển khai public production
