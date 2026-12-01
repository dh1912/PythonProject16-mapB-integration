# 10_TASK5_FILE_INDEX.md – Bảng tra cứu toàn bộ file Task 5

## File source code chính

| File | Đường dẫn | Vai trò | Class/Function chính |
|------|-----------|---------|---------------------|
| Scoring System | `task5/scoring_system.py` | Động cơ tính điểm, xếp hạng, phần thưởng | `ScoringEngine`, `calculate_rank`, `record_answer`, `record_wrong_once`, `record_review_reward`, `add_points`, `export_summary` |
| Review System | `task5/review_system.py` | Kho câu hỏi ôn tập, JSON local | `ReviewStatus`, `ReviewQuestion`, `RetryResult`, `ReviewManager`, `_load`, `_save`, `claim_reward`, `record_mistake`, `retry_answer` |
| API Routes | `task5/server/app.py` | FastAPI routes, middleware, CORS | `app`, `public_questions`, `register`, `login`, `quiz_submit`, `quiz_start`, `progress_me`, `progress_save`, `quest_complete`, `clue_collect`, `review_me`, `review_retry`, `review_summary`, `leaderboard`, `teacher_report` |
| Auth | `task5/server/auth.py` | bcrypt, JWT, role-based access | `normalize_role`, `_secret`, `issue_token`, `password_hash`, `password_matches`, `get_current_user`, `require_role` |
| Repository | `task5/server/repository.py` | SQLite queries, transactions, business logic | `load_game_content`, `get_user`, `create_user`, `load_progress`, `save_progress`, `submit_answer`, `complete_quest`, `collect_clue`, `list_reviews`, `retry_review`, `leaderboard`, `teacher_report` |
| Quest Policy | `task5/server/quest_policy.py` | Kiểm tra điều kiện mở khóa nhiệm vụ | `validate_progress` |
| API Client | `task5/api_client.py` | HTTP client chuẩn (Desktop gọi API) | `ApiClientError`, `ApiClient`, `request`, `get`, `post` |
| API Game Data Service | `task5/api_game_data_service.py` | Adapter API cho game data | `ApiGameDataService`, `prepare_question`, `request_async`, `submit_answer_async`, `reconcile_progress`, `retry_review_async`, `get_leaderboard_async`, `refresh_reviews_async`, `load_notebook_async`, `collect_clue_async`, `login`, `register`, `complete_quest_async`, `logout` |
| Browser Client | `task5/browser_client.py` | Transport JSON bất đồng bộ cho Pygbag | `BrowserApiClient`, `request`, `decode` |
| Build Web | `task5/build_web.py` | Staging Pygbag build, xóa đáp án trong WASM | `redact_browser_answers`, `stage_project`, `main` |
| Patch Pygbag | `task5/patch_pygbag_build.py` | Xóa BrowserFS dead-code, ép autorun: 1 | `patch_build`, `main` |
| Leaderboard Scene | `task5/leaderboard_scene.py` | Màn hình Bảng Vàng top 10 | `LeaderboardScene`, `refresh`, `poll_pending`, `draw`, `handle_event` |
| Settings Scene | `task5/settings_scene.py` | Màn hình cài đặt | `DisplaySettingsScene` |
| Review Scene | `scenes/review_scene.py` | Giao diện ôn tập desktop | (xem scenes/) |
| Login Scene | `scenes/login_scene.py` | Đăng nhập/đăng ký desktop | (xem scenes/) |
| Map Scene | `scenes/map_scene.py` | Bản đồ gameplay chính | (xem scenes/) |
| Map B Gameplay Scene | `scenes/map_b_gameplay_scene.py` | Map Scene B gameplay | (xem scenes/) |
| Deduction Scene | `scenes/deduction_scene.py` | Màn hình suy luận | (xem scenes/) |
| Investigation Scene | `scenes/investigation_scene.py` | Màn hình điều tra | (xem scenes/) |
| Quit Scene | `scenes/quit_scene.py` | Màn hình thoát game | (xem scenes/) |
| Base Scene | `scenes/base_scene.py` | Lớp cơ sở cho scene | (xem scenes/) |
| Main Web | `main_web.py` | Entry point cho Pygbag (WASM) | `main`, `load_questions`, `publish_input_diagnostic` |
| Config | `config.py` | Cấu hình tập trung | `SQLITE_DB_PATH`, `TASK5_JWT_SECRET`, `TASK5_API_URL`, `TASK5_ALLOWED_ORIGINS`, `SCREEN_WIDTH`, `SCREEN_HEIGHT` |


## File API Endpoints

| Endpoint | Phương án | File | Mô tả |
|----------|-----------|------|-------|
| `/api/health` | GET | `task5/server/app.py` | Kiểm tra SQLite và API |
| `/game/questions` | GET | `task5/server/app.py` | Lấy bộ câu hỏi (ẩn đáp án) |
| `/game/content?campaign=map_b` | GET | `task5/server/app.py` | Lấy nội dung game Map B |
| `/game/catalog/{resource}` | GET | `task5/server/app.py` | Danh mục chỉ đọc |
| `/notebook/clues` | GET | `task5/server/app.py` | Nhật ký manh missione |
| `/auth/register` | POST | `task5/server/app.py` | Đăng ký tài khoản |
| `/auth/login` | POST | `task5/server/app.py` | Đăng nhập, trả về JWT |
| `/quiz/start` | POST | `task5/server/app.py` | Bắt đầu phiên câu hỏi |
| `/quiz/submit` | POST | `task5/server/app.py` | Nộp câu hỏi, chấm điểm |
| `/progress/me` | GET | `task5/server/app.py` | Lấy tiến độ người chơi |
| `/progress/save` | POST | `task5/server/app.py` | Lưu tiến độ |
| `/quest/complete` | POST | `task5/server/app.py` | Hoàn thành nhiệm vụ |
| `/clues/collect` | POST | `task5/server/app.py` | Thu thập manh missione |
| `/review/me` | GET | `task5/server/app.py` | Xem danh sách ôn tập |
| `/review/retry` | POST | `task5/server/app.py` | Trả lời lại ôn tập |
| `/review/summary` | GET | `task5/server/app.py` | Tóm tắt tiến độ ôn tập |
| `/leaderboard` | GET | `task5/server/app.py` | Bảng xếp hạng top 10 |
| `/teacher` | GET | `task5/server/app.py` | Báo cáo học sinh (cần vai trò giáo_vien/quan_tri) |
| `/teacher/login` | GET | `task5/server/app.py` | Form đăng nhập giáo viên |
| `/teacher/report` | GET | `task5/server/app.py` | Dữ liệu báo cáo học sinh |


## File Script Khởi động

| File | Đường dẫn | Mục đích |
|------|-----------|----------|
| Chạy web local | `run_web_local.bat` | Fallback demo, không cần Internet |
| Chạy demo công khai | `run_web_public.bat` | Cloudflare Quick Tunnel, URL HTTPS công khai |

## File Tài liệu

| File | Đường dẫn | Mục đích |
|------|-----------|----------|
| Hướng dẫn đọc | `docs/task5-study/00_READ_FIRST.md` | Thứ tự đọc tài liệu |
| Kiến trúc | `docs/task5-study/01_ARCHITECTURE.md` | Sơ đồ kiến trúc, mối quan hệ Task 1–4 |
| Scoring Code | `docs/task5-study/02_SCORING_CODE.md` | Giải thích code tính điểm |
| Review Code | `docs/task5-study/03_REVIEW_CODE.md` | Giải thích Review System |
| Progress SQLite | `docs/task5-study/04_PROGRESS_SQLITE.md` | Giải thích schema, transaction |
| FastAPI Auth | `docs/task5-study/05_FASTAPI_AUTH.md` | Giải thích API, JWT, bảo mật |
| Web Deployment | `docs/task5-study/06_WEB_DEPLOYMENT.md` | Giải thích Pygbag, WASM, Cloudflare |
| Gameplay Data Flow | `docs/task5-study/07_GAMEPLAY_DATA_FLOW.md` | Trace luồng gameplay |
| Database Schema | `docs/task5-study/08_DATABASE_SCHEMA.md` | Sơ đồ ERD, quan hệ bảng |
| Exam Questions | `docs/task5-study/09_CODE_EXAM_QUESTIONS.md` | 60 câu hỏi vấn đáp thi vãn |
| File Index | `docs/task5-study/10_TASK5_FILE_INDEX.md` | Bảng tra cứu này |

## Migration

| File | Đường dẫn | Mục đích |
|------|-----------|----------|
| Migration 008 | `data/migrations/008_task5_sqlite.sql` | Thêm bảng Map B, namespace 80000 |
