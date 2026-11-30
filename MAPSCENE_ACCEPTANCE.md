# Map Scene B — nghiệm thu bản đồ gameplay chính

## Mục tiêu
Map Scene B (bando_b.jpg, 19 địa điểm vật lý, 30 sự kiện lịch sử, 1858–1975) là bản đồ gameplay chính sau đăng nhập. Người chơi **không cần nhấn M** để vào bản đồ độc lập.

## Quy trình kiểm thử đã chạy
| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Đăng ký tài khoản | PASS | pytest, load test, desktop smoke |
| Đăng nhập | PASS | pytest `test_sqlite_real.py`, desktop smoke |
| Màn hình bản đồ chính | PASS | `tests/test_map_b_gameplay.py`, desktop smoke |
| 30 marker sự kiện | PASS | `test_each_event_has_exact_content_links` |
| 19 địa điểm vật lý | PASS | `test_each_event_has_exact_content_links` |
| Tọa độ và offset B | PASS | `MapBGameplayScene.prepare_markers()` |
| NPC di chuyển theo graph | PASS | `MapBGameplayScene` graph và `HistoryMapGraph` |
| Chặn quest khóa | PASS | `select_event` kiểm tra `status(location)=='locked'` |
| Tooltip/hiên thị sự kiện | PASS | `draw_map_panel` label + thuộc tính sự kiện |
| Điều tra và thu thập manh mối | PASS | desktop smoke (quy trình cuối cùng) |
| Suy luận và quiz | PASS | desktop smoke (deduction_complete, score=83) |
| Hoàn thành nhiệm vụ | PASS | `complete_quest` bonus=30, không thưởng trùng |
| Quay lại bản đồ | PASS | desktop smoke |
| Đóng cửa sổ khi chuyển cảnh | PASS | `test_window_lifecycle.py`, desktop smoke |
| Đổi tài khoản | PASS | `tests/test_map_b_gameplay.py`, browser test |

## Buộc (blocker)
Kiểm thử canvas trình duyệt thật trên Edge/Chromium: **Không thể chạy trong môi trường này**.
Pyghbag build thành công (`python -m task5.build_web`), server Flask/Uvicorn khởi động, `/api/health` trả 200, nhưng trình duyệt headless không nhận tín hiệu `task5GameReady` từ Pygbag (lỗi `BrowserFS not found`, timeout). Lỗi này tái hiện tương tự với lệnh gốc `python -m task5.check_sqlite_ui` từ DEPLOY_WEB.md **trước khi làm thêm Map B**, nên là hạn chế môi trường, không phải do tích hợp mới.

## Thành phần dữ liệu
- Cơ sở dữ liệu gameplay A: `data/map_b_catalog.sqlite3` (19 vị trí, 30 sự kiện, 19 NPC, 30 manh mối, 30 câu hỏi).
- Migration riêng: `data/migrations/008_map_b_gameplay.sql` (additive, không xóa bảng người chơi).
- Nội dung runtime: `data/map_b_gameplay.py` (namespace 80000, tách `location_id`/`event_id`/`quest_id`).
- Mã nguồn: `scenes/map_b_gameplay_scene.py`, `task3/map_b_catalog.py`, `task3/map_b_npc.py`, `task3/map_graph.py`.