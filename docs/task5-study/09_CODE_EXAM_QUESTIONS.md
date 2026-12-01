# 09_CODE_EXAM_QUESTIONS.md – 60 câu hỏi vấn đáp Task 5

Tất cả câu hỏi dựa trên source code thật trong project. Không dùng code tự tưởng tượng.

## Phần 1: Scoring System (10 câu)

### Câu 1: Công thức tính điểm câu đúng là gì?
**Đáp án:** `earned = round((base_points + speed_bonus) * multiplier)` với base_points mặc định 30, speed_bonus = max(0, (30 - elapsed_seconds) * 0.8), multiplier = min(1.5, 1.0 + max(0, streak - 1) * 0.1).
**File:** `task5/scoring_system.py`, hàm `record_answer`.

### Câu 2: Điểm cộng tối đa của một câu đúng là bao nhiêu?
**Đáp án:** Khi streak đủ cao (multiplier = 1.5) và trả lời ngay lập tức (speed_bonus = 24), earned = round((30 + 24) * 1.5) = 81 điểm.
**File:** `task5/scoring_system.py`.

### Câu 3: Trả lời sai bị trừ bao nhiêu điểm?
**Đáp án:** -10 điểm, và chỉ phạt một lần cho mỗi question_id (không phạt trùng qua `record_wrong_once`).
**File:** `task5/scoring_system.py`, hàm `record_wrong_once`.

### Câu 4: Hệ số streak tối đa là bao nhiêu?
**Đáp án:** 1.5 (giới hạn bởi `min(1.5, ...)` trong hàm `record_answer`).
**File:** `task5/scoring_system.py`.

### Câu 5: Xếp hạng S cần bao nhiêu điểm?
**Đáp án:** ≥ 1000 điểm (theo bảng `RANKS = ((1000, "S"), ...)`).
**File:** `task5/scoring_system.py`.

### Câu 6: Client có thể tự cộng điểm không?
**Đáp án:** Không. Tất cả điểm được tính trên server qua `ScoringEngine` trong `repository.submit_answer`. Client chỉ nhận kết quả.
**File:** `task5/server/repository.py`, `task5/scoring_system.py`.

### Câu 7: Phần thưởng ôn tập là bao nhiêu điểm?
**Đáp án:** 15 điểm, chỉ nhận một lần cho mỗi câu hỏi (quản lý qua `awarded_rewards` set).
**File:** `task5/scoring_system.py`, hàm `record_review_reward`.

### Câu 8: Hàm `export_summary` trả về gì?
**Đáp án:** Từ điển chứa `total_score`, `rank`, `rank_title`, `correct_answers`, `incorrect_answers`.
**File:** `task5/scoring_system.py`.

### Câu 9: Streak được reset khi nào?
**Đáp án:** Khi trả lời sai câu hỏi (`correct_streak = 0` trong `record_answer` và `record_wrong_once`).
**File:** `task5/scoring_system.py`.

### Câu 10: Tại sao server không tin `so_giay` từ client?
**Đáp án:** Server tự tính thời gian từ `session['started_at']` đến thời điểm submit, ngăn gian lận chỉnh sửa thời gian ở client.
**File:** `task5/server/repository.py`, hàm `submit_answer`.


## Phần 2: Review System (10 câu)

### Câu 11: Câu hỏi sai được lưu vào đâu?
**Đáp án:** Vào bảng `review_items` trong SQLite, với trạng thái `PENDING`.
**File:** `task5/server/repository.py`, hàm `submit_answer`.

### Câu 12: Trạng thái ôn tập có những giá trị gì?
**Đáp án:** `PENDING` (chưa học thành thạo) và `MASTERED` (đã học thành thạo).
**File:** `task5/review_system.py`, class `ReviewStatus`.

### Câu 13: Ôn tập đúng có được điểm không?
**Đáp án:** Có, 15 điểm, chỉ nhận một lần cho mỗi câu hỏi (quản lý qua `reward_awarded` flag).
**File:** `task5/server/repository.py`, hàm `retry_review`; `task5/scoring_system.py`, hàm `record_review_reward`.

### Câu 14: Ôn tập sai có bị xóa câu hỏi không?
**Đáp án:** Không. Trạng thái giữ là `PENDING`, tăng `retry_count`, câu hỏi vẫn còn trong danh sách ôn tập.
**File:** `task5/server/repository.py`, hàm `retry_review`.

### Câu 15: File JSON review có bị cắt dở khi máy tắt đột ngột không?
**Đáp án:** Không. Dùng `tempfile.NamedTemporaryFile` + `os.fsync()` + `os.replace()` để ghi nguyên tử (atomic write).
**File:** `task5/review_system.py`, hàm `_save`.

### Câu 16: Mỗi người dùng có file review riêng không?
**Đáp án:** Có. File tên `player_<user_id>.json` hoặc `guest_<id>.json`, nằm trong thư mục `data/reviews/`.
**File:** `task5/review_system.py`, hàm `review_path_for_user`.

### Câu 17: Hàm `claim_reward` làm gì?
**Đáp án:** Đánh dấu đã nhận thưởng cho câu hỏi mastery, không nhận thưởng lại nếu đã thưởng trước đó.
**File:** `task5/review_system.py`.

### Câu 18: Làm sao biết câu hỏi nào cần ôn tập?
**Đáp án:** Gọi `get_pending_questions()` trả về danh sách câu hỏi có status `PENDING`.
**File:** `task5/review_system.py`.

### Câu 19: Review history có mất khi đăng xuất không?
**Đáp án:** Không. Dữ liệu lưu trong SQLite (bảng `review_items`) và file JSON cục bộ, tồn tại sau logout/login.
**File:** `task5/server/repository.py`, `task5/review_system.py`.

### Câu 20: Tài khoản khác có xem được review của tôi không?
**Đáp án:** Không. Mỗi người dùng chỉ truy xuất review của mình qua `ma_nguoi_dung` trong WHERE clause.
**File:** `task5/server/repository.py`, hàm `list_reviews`.


## Phần 3: Progress Save (10 câu)

### Câu 21: Tiến độ được lưu vào bảng nào?
**Đáp án:** Bảng `tien_do_choi` trong SQLite.
**File:** `task5/server/repository.py`.

### Câu 22: Transaction dùng lệnh gì để ghi dữ liệu?
**Đáp án:** `BEGIN IMMEDIATE` để khóa ngay từ đầu, tránh deadlock và race condition.
**File:** `task5/server/repository.py`.

### Câu 23: Nếu lưu tiến độ bị lỗi thì sao?
**Đáp án:** Gọi `conn.rollback()` để hoàn tác, rồi ném `RepositoryError`.
**File:** `task5/server/repository.py`.

### Câu 24: Tiến độ có bị mất khi restart server không?
**Đáp án:** Không. Dữ liệu lưu trong file `.db` persists, có thể khôi phục sau restart.
**File:** `task5/server/repository.py`, hàm `load_progress`.

### Câu 25: `max_year` được tính như thế nào?
**Đáp án:** Suy ra từ địa điểm đã mở (`allowed_year = max([1914, start] + [...])`), không lấy giá trị tự khai từ client.
**File:** `task5/server/repository.py`, hàm `save_progress`.

### Câu 26: Client có thể tự ghi đè điểm số không?
**Đáp án:** Không. Server đọc điểm cũ từ database, tính toán mới, chỉ cho phép cập nhật nếu điều kiện mở khóa hợp lệ.
**File:** `task5/server/repository.py`, hàm `save_progress`.

### Câu 27: Khóa server `_task5` có được gửi về client không?
**Đáp án:** Không. Hàm `load_progress` lọc bỏ khóa `_task5` trước khi trả về client.
**File:** `task5/server/repository.py`, dòng 145.

### Câu 28: `task4` metadata chỉ nhận các khóa là số không?
**Đáp án:** Có. Chỉ giữ các khóa `str(key).isdigit() == True` và giá trị là dict.
**File:** `task5/server/repository.py`, dòng 145.

### Câu 29: Hoàn thành nhiệm vụ được thưởng bao nhiêu điểm?
**Đáp án:** +30 điểm, chỉ một lần cho mỗi địa điểm (kiểm tra qua `quest_bonus:<location_id>` trong `answer_log`).
**File:** `task5/server/repository.py`, hàm `complete_quest`.

### Câu 30: SQLite có bị lỗi busy khi nhiều người dùng cùng lưu không?
**Đáp án:** Có thể, nhưng dùng `BEGIN IMMEDIATE` và busy timeout để xử lý, không lỗi ngay lập tức.
**File:** `task5/server/repository.py`.

## Phần 4: FastAPI và API (10 câu)

### Câu 31: Endpoint chấm quiz là gì?
**Đáp án:** `POST /quiz/submit`, rate limit 30/phút.
**File:** `task5/server/app.py`.

### Câu 32: Endpoint lấy tiến độ là gì?
**Đáp án:** `GET /progress/me`, cần JWT authentication.
**File:** `task5/server/app.py`.

### Câu 33: Endpoint lưu tiến độ là gì?
**Đáp án:** `POST /progress/save`, cần JWT authentication.
**File:** `task5/server/app.py`.

### Câu 34: Endpoint hoàn thành nhiệm vụ là gì?
**Đáp án:** `POST /quest/complete`, cần JWT authentication.
**File:** `task5/server/app.py`.

### Câu 35: Endpoint thu thập manh missione là gì?
**Đáp án:** `POST /clues/collect`, cần JWT authentication.
**File:** `task5/server/app.py`.

### Câu 36: Endpoint ôn tập là gì?
**Đáp án:** `GET /review/me` (xem danh sách), `POST /review/retry` (trả lời lại).
**File:** `task5/server/app.py`.

### Câu 37: Endpoint Xem bảng xếp hạng là gì?
**Đáp án:** `GET /leaderboard`, công khai không cần đăng nhập.
**File:** `task5/server/app.py`.

### Câu 38: Rate limit đăng nhập là bao nhiêu?
**Đáp án:** 5 requests/phút (ngăn brute force).
**File:** `task5/server/app.py`, decorator `@limiter.limit("5/minute")`.

### Câu 39: Rate limit quiz là bao nhiêu?
**Đáp án:** 30 requests/phút (ngăn spam gửi câu trả lời).
**File:** `task5/server/app.py`, decorator `@limiter.limit("30/minute")`.

### Câu 40: CORS được cấu hình như thế nào?
**Đáp án:** Chỉ cho phép các origin trong `TASK5_ALLOWED_ORIGINS`, methods GET/POST, headers Authorization/Content-Type.
**File:** `task5/server/app.py`.



## Phần 5: Authentication và bảo mật (10 câu)

### Câu 41: Mật khẩu được lưu dưới dạng gì?
**Đáp án:** bcrypt hash, không lưu văn bản thô. Giới hạn 72 byte UTF-8.
**File:** `task5/server/auth.py`, hàm `password_hash`.

### Câu 42: JWT token hết hạn sau bao lâu?
**Đáp án:** 1 giờ (`timedelta(hours=1)`).
**File:** `task5/server/auth.py`, hàm `issue_token`.

### Câu 43: JWT_SECRET có được hardcode không?
**Đáp án:** Không. Lấy từ biến môi trường `JWT_SECRET`, phải tối thiểu 32 ký tự.
**File:** `task5/server/auth.py`, hàm `_secret`.

### Câu 44: Đáp án đúng có được gửi xuống browser không?
**Đáp án:** Không. Hàm `public_questions()` ẩn `answer`, `correct_index`, `explanation`, `giai_thich_chi_tiet`.
**File:** `task5/server/app.py`.

### Câu 45: Client có thể tự quyết định điểm thưởng không?
**Đáp án:** Không. Server chấm điểm duy nhất qua `ScoringEngine`.
**File:** `task5/server/repository.py`, `task5/scoring_system.py`.

### Câu 46: Có nhận thưởng trùng khi refresh không?
**Đáp án:** Không. `answer_log` có UNIQUE constraint, session replay có `duplicate=True`, `points_awarded=0`.
**File:** `task5/server/repository.py`, hàm `submit_answer`.

### Câu 47: Tài khoản khác có xem được tiến độ của tôi không?
**Đáp án:** Không. Mọi truy vấn đều lọc qua `ma_nguoi_dung` trong WHERE clause (account isolation).
**File:** `task5/server/repository.py`.

### Câu 48: Vai trò nào có thể xem báo cáo học sinh?
**Đáp án:** `giao_vien` và `quan_tri` (qua `require_role`).
**File:** `task5/server/app.py`, hàm `teacher_report`.

### Câu 49: Mật khẩu legacy có được di chuyển sang bcrypt không?
**Đáp án:** Có. Khi đăng nhập legacy thành công, gọi `repository.set_hash()` để ghi hash bcrypt mới.
**File:** `task5/server/repository.py`, hàm `authenticate_legacy`; `task5/server/app.py`, hàm `login`.

### Câu 50: HTTPS được bắt buộc không?
**Đáp án:** Được khuyến khích cho public deployment, dùng reverse proxy HTTPS trước toàn bộ web/API.
**File:** `DEPLOY_WEB.md`.


## Phần 6: Web Deployment (10 câu)

### Câu 51: Pygbag là gì?
**Đáp án:** Công cụ đóng gói Python/pygame-ce thành WebAssembly (WASM), cho phép chạy game trực tiếp trong trình duyệt.
**File:** `task5/build_web.py`, `main_web.py`.

### Câu 52: BrowserFS là gì và tại sao bị xóa?
**Đáp án:** Thư viện JavaScript mà Pygbag 0.9.3 template injects vào index.html, trả về 404 và chặn khởi động. Được xóa bởi `patch_pygbag_build.py`.
**File:** `task5/patch_pygbag_build.py`.

### Câu 53: `autorun : 1` có tác dụng gì?
**Đáp án:** Ép game tự động khởi động sau khi WASM load, không cần click (quan trọng cho headless Chromium).
**File:** `task5/patch_pygbag_build.py`.

### Câu 54: Cloudflare Quick Tunnel là gì?
**Đáp án:** Công cụ miễn phí tạo URL HTTPS công khai tạm thời từ localhost, dùng demo trước ngày thi.
**File:** `run_web_public.bat`, `DEPLOY_WEB.md`.

### Câu 55: URL Cloudflare có cố định không?
**Đáp án:** Không. Mỗi lần khởi động tunnel sẽ tạo URL mới, chỉ dùng demo tạm thời.
**File:** `run_web_public.bat`.

### Câu 56: `task5GameReady` là gì?
**Đáp án:** Đánh dấu game đã sẵn sàng sau frame thật trong WASM, không dùng canvas loader làm bằng chứng.
**File:** `main_web.py`, dòng 71.

### Câu 57: Desktop và web dùng cùng backend API không?
**Đáp án:** Có. Cả hai gọi cùng FastAPI backend qua `api_client.py` (desktop) và `browser_client.py` (web).
**File:** `task5/api_client.py`, `task5/browser_client.py`.

### Câu 58: Đáp án có bị lộ trong bản WASM không?
**Đáp án:** Không. Hàm `redact_browser_answers()` trong `build_web.py` xóa `answer`, `correct_index`, `explanation` khỏi bản WASM.
**File:** `task5/build_web.py`.

### Câu 59: Chạy web local cần gì?
**Đáp án:** `.venv` đã tạo, cài `requirements-server.txt`, `requirements-client.txt`, `pygbag==0.9.3`, chạy `run_web_local.bat`.
**File:** `run_web_local.bat`, `DEPLOY_WEB.md`.

### Câu 60: Chạy demo công khai cần gì?
**Đáp án:** Chạy `run_web_public.bat`, FastAPI khởi động trên port 8000, Cloudflare tunnel tạo URL HTTPS.
**File:** `run_web_public.bat`, `DEPLOY_WEB.md`.
