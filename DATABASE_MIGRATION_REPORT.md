# Báo cáo migration Map B (008)

## File migration mới
`data/migrations/008_map_b_gameplay.sql` — tạo bảng riêng cho Map B, không modifies bảng người chơi.

## Thuật toán migration
`data/map_b_gameplay.py::migrate(conn)` đọc `data/map_b_catalog.sqlite3` (read-only URI) và chèn vào các bảng Map B bằng `ON CONFLICT DO NOTHING`:
- `map_b_id_mapping`: ánh xạ nguồn → runtime.
- `map_b_locations`: 19 bản ghi.
- `map_b_events`: 30 bản ghi, mỗi bản có `quest_id`, `quest_key`, `legacy_timeline` (dành cho bốn sự kiện Task 4).
- `map_b_evidence`: 30 manh mối.
- `map_b_questions`: 30 câu hỏi, đáp án được ẩn trong JSON (không gửi xuống client qua API công khai).

## Bảo tồn dữ liệu người chơi
- Không `DROP TABLE` hoặc thay đổi bảng `nguoi_dung`, `tien_do_choi`, `answer_log`, `review_items`, `tui_do_nguoi_choi`, `question_sessions`.
- Migration tạo bản backup trước khi áp (`*.backup-v8-*`).
- Migration idempotent: chạy lại không tạo bản ghi trùng.

## Kiểm thử migration
- `tests/test_map_b_gameplay.py::test_migration_preserves_all_player_tables_and_legacy_content` — bảng người chơi giữ nguyên, `user_version` lên 8.
- `tests/test_map_b_gameplay.py::test_migration_transaction_rolls_back` — lỗi trong migration không làm thay đổi DB.
- `pytest` toàn bộ: 220 passed, 7 subtests passed.
- `PRAGMA integrity_check` = ok, `PRAGMA foreign_key_check` = [].

## Giới hạn
Migration thêm nội dung Map B nhưng không tự chuyển dữ liệu tiến độ legacy qua các quest mới. Tiến độ cũ (địa điểm 1–11 A) được giữ nguyên; người chơi bắt đầu Map B từ quest đầu tiên chưa hoàn thành.