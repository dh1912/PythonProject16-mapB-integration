# 07_GAMEPLAY_DATA_FLOW.md – Trace luồng code gameplay

## Luồng tổng thể

Đăng nhập → Map Scene B → Chọn sự kiện → NPC di chuyển → Điều tra → Thu thập manh missione → Suy luận → Quiz → Hoàn thành nhiệm vụ → Quay lại bản đồ → Lưu tiến độ

## Chi tiết từng bước

### 1. Đăng nhập

**File:** `task5/server/app.py` → `login()`

```
Client: POST /auth/login {username, password}
Server: Kiểm tra bcrypt hash → Tạo JWT token → Trả về access_token + progress
Client: Lưu JWT token, sử dụng cho các request sau
```

- Mật khẩu được băm bằng bcrypt, không lưu văn bản thô.
- JWT token hết hạn sau 1 giờ.
- Tiến độ được tải kèm theo khi đăng nhập (`load_progress`).

### 2. Map Scene B hiển thị

**File:** `scenes/map_scene.py`, `task3/map_b_atlas.py`

```
Client: GET /game/content?campaign=map_b
Server: Trả về locations, events, investigation_data, questions, notebook
Client: Vẽ 30 marker sự kiện trên bản đồ B (canvas 1280×720)
```

- 19 địa điểm vật lý, 30 sự kiện gameplay (không đánh đồng).
- Tìm theo năm lịch sử (1858–1975), không theo ID.
- Hiển thị tooltip và thông tin sự kiện khi chọn marker.

### 3. Chọn sự kiện

**File:** `task5/server/repository.py` → `start_question()`

```
Client: POST /quiz/start {ma_cau_hoi}
Server: Kiểm tra điều kiện mở khóa (validate_progress) → Tạo session_id → Trả về session_id + expires_at
Client: Lưu session_id, hiển thị đồng hồ đếm ngược
```

- Kiểm tra xem người chơi đã thu thập đủ manh missione chưa.
- Session hết hạn sau 1 giờ.
- Tối đa 12 phiên câu hỏi đang mở cùng lúc.

### 4. Điều tra và thu thập manh missione

**File:** `task5/server/repository.py` → `collect_clue()`

```
Client: POST /clues/collect {ma_dia_diem, ma_manh_moi, tu_lieu_chon}
Server: Kiểm tra manh missione hợp lệ → Lưu vào tien_do_choi.du_lieu_nhiem_vu → Trả về clues_complete
Client: Hiển thị manh missione đã thu thập, kiểm tra xem đã đủ chưa
```

- Manh missione phải đối chiếu với tư liệu chính thức.
- Chỉ thu thập được manh missione của địa điểm đang điều tra.

### 5. Suy luận và trả lời quiz

**File:** `task5/server/repository.py` → `submit_answer()`

```
Client: POST /quiz/submit {ma_cau_hoi, dap_an_chon, session_id}
Server: Chấm điểm qua ScoringEngine → Cập nhật điểm, streak → Lưu answer_log → Trả về kết quả
Client: Hiển thị đúng/sai, điểm số, hạng
```

- Server tính toán điểm (không tin `so_giay` từ client).
- Nếu câu sai: lưu vào `review_items` (trạng thái PENDING).
- Nếu câu đúng trước đó đã sai: cập nhật trạng thái, cộng điểm.
- Không nhận thưởng trùng (duplicate detection).

### 6. Điểm số và xếp hạng

**File:** `task5/scoring_system.py` → `ScoringEngine`

| Thành phần | Công thức |
|------------|-----------|
| Điểm cơ bản | 30 điểm/câu |
| Thưởng tốc độ | `max(0, (30 - elapsed_seconds) * 0.8)` |
| Hệ số streak | `min(1.5, 1.0 + max(0, streak - 1) * 0.1)` |
| Điểm câu sai | -10 điểm (một lần/question_id) |
| Xếp hạng | S (≥1000), A (≥600), B (≥300), C (≥100), D (<100) |

### 7. Hoàn thành nhiệm vụ

**File:** `task5/server/repository.py` → `complete_quest()`

```
Client: POST /quest/complete {ma_dia_diem, ten_dia_diem, nam_mo_khoa}
Server: Kiểm tra đã thu thập đủ manh missione → Kiểm tra đã trả lời đủ câu hỏi → Cộng 30 điểm một lần → Cập nhật tien_do_choi
Client: Hiển thị bonus, tổng điểm mới
```

- Không tin ID/tên/năm từ client (xác minh lại từ database).
- Không cho tự động hoàn thành nhiệm vụ hoặc cộng điểm.
- Thưởng +30 điểm một lần (tránh duplicate qua `answer_log` với key `quest_bonus:<location_id>`).

### 8. Ôn tập sau màn

**File:** `task5/server/repository.py` → `list_reviews()`, `retry_review()`

```
Client: GET /review/me → Hiển thị danh sách câu hỏi sai
Client: POST /review/retry {ma_cau_hoi, dap_an_chon} → Cập nhật trạng thái → Cộng 15 điểm nếu đúng lần đầu
Client: Hiển thị kết quả ôn tập
```

- Câu hỏi sai được lưu vào `review_items` với trạng thái PENDING.
- Ôn tập đúng: cập nhật thành MASTERED, cộng 15 điểm một lần.
- Ôn tập sai: giữ trạng thái PENDING, tăng retry_count.

### 9. Lưu và khôi phục tiến độ

**File:** `task5/server/repository.py` → `save_progress()`, `load_progress()`

```
Client: POST /progress/save {current_loc_id, max_year, completed, task4}
Server: Lưu vào tien_do_choi (BEGIN IMMEDIATE transaction)
Client: POST /progress/me → Lấy tiến độ đã lưu
```

- Tiến độ được lưu sau mỗi thao tác quan trọng (quiz, quest, clue, review).
- Khôi phục sau restart, refresh, đăng nhập lại.
- Account isolation: mỗi người dùng chỉ xem được tiến độ của mình.

### 10. Leaderboard

**File:** `task5/server/repository.py` → `leaderboard()`

```
Client: GET /leaderboard
Server: Trả về top 10 người chơi có điểm cao nhất
Client: Hiển thị Bảng Vàng
```

- Xếp hạng theo `diem_tri_thuc` giảm dần.
- Chỉ hiển thị `display_name` và `score`.

## Mối quan hệ dữ liệu quan trọng

| Khái niệm | ID | Mô tả |
|-----------|----|-------|
| Địa điểm vật lý | `ma_dia_diem` (1–19) | 19 địa điểm trên bản đồ B |
| Sự kiện gameplay | `ma_su_kien` / `event_id` | 30 sự kiện (không giống ID địa điểm) |
| Nhiệm vụ | `quest_id` | Namespace 80000 cho Map B |
| Câu hỏi | `ma_cau_hoi` / `question_id` | Liên kết với sự kiện |
| Manh missione | `ma_manh_moi` / `clue_id` | Thu thập khi điều tra |

**Không đánh đồng 19 địa điểm vật lý với 30 sự kiện gameplay.**

## Bảo mật trong luồng gameplay

- Không gửi đáp án đúng xuống browser (`public_questions` ẩn đáp án).
- Server chấm điểm duy nhất, client không tự entscheiden điểm thưởng.
- Không nhận thưởng trùng khi refresh hoặc gửi request nhiều lần.
- Không tự động hoàn thành nhiệm vụ hoặc cộng điểm.
- Tất cả transaction dùng `BEGIN IMMEDIATE` để đảm bảo tính nhất quán.
