# Map B integration — completed

## Tổng quan
Map Scene B đã trở thành bản đồ gameplay chính sau đăng nhập. Bản đồ cũ A được bảo toàn như nguồn dữ liệu riêng; dữ liệu B dùng namespace riêng (80000) để tránh xung đột ID ngữ nghĩa.

## File đã thêm/sửa
- **Thêm:** data/migrations/008_map_b_gameplay.sql, data/map_b_gameplay.py, scenes/map_b_gameplay_scene.py, 	ests/test_map_b_gameplay.py, 	ests/test_window_lifecycle.py, 	ask5/check_map_b_browser.py, MAPSCENE_ACCEPTANCE.md, DATABASE_ID_MAPPING.md, DATABASE_MIGRATION_REPORT.md, TASK5_STATUS.md, TASK5_ACCEPTANCE.md.
- **Sửa:** main.py, services/game_data_service.py, 	ask5/server/repository.py, 	ask5/server/app.py, 	ask5/server/quest_policy.py, 	ask5/api_game_data_service.py, main_web.py, 	ests/test_task5_build.py, .gitignore, DEPLOY_WEB.md (khuyến nghị cập nhật blocker).

## Số liệu thực tế trên Map Scene
- Địa điểm vật lý: 19 (catalog B).
- Sự kiện gameplay: 30 (catalog B), mỗi sự kiện có riêng event_id/quest_id, không gom theo địa điểm.
- Manh mối: 30; câu hỏi: 30; NPC: 19.
- Timeline: 1858–1975, sắp xếp theo năm.

## Kết quả kiểm thử
- Pytest: 220 passed, 7 subtests passed (trước tích hợp: 142 passed, 1 failed).
- Compileall: PASS.
- Pygbag build (--stage-only và thực tế): PASS.
- Backend SQLite thật: 60/60 Map B, 56/56 legacy, không có HTTP 503/SQLite busy.
- Desktop gameplay: đăng ký, đăng nhập, 30 marker, NPC, điều tra, manh mối, quiz, điểm số, hoàn thành, đóng cửa sổ trong fade — PASS.

## Buộc (blocker)
Kiểm thử browser canvas thật (Edge/Chromium): Pygbag không phát tín hiệu 	ask5GameReady trên headless Chrome (lỗi BrowserFS not found). Tái hiện tương tự với lệnh gốc python -m task5.check_sqlite_ui từ DEPLOY_WEB.md trước khi thay đổi Map B. Đây là giới hạn môi trường, không phải do mã mới.

## Lưu ý đóng góp
Không commit .venv, __pycache__, *.db, uild/, data/map-b-acceptance/, log hoặc secret. Repository hiện không có .git tại thư mục gốc, nên không thể git diff/commit trực tiếp ở đây.
