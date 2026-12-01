# 01_ARCHITECTURE.md – Sơ đồ kiến trúc Task 5

## Mục tiêu Task 5

Task 5 triển khai ba chức năng chính:
1. **Điểm kiến thức** – tính điểm quiz, xếp hạng S/A/B/C/D.
2. **Ôn tập sau màn** – lưu câu sai, ôn tập lại, cập nhật trạng thái.
3. **Lưu và khôi phục tiến độ** – SQLite lưu điểm, nhiệm vụ, manh mối, review history.
4. **Triển khai web** – Pygbag/WASM frontend + FastAPI backend.

## Sơ đồ kiến trúc

```
┌─────────────────────────────────────────────────────────────────┐
│                      TRÌNH DUYỆN / DESKTOP                        │
│  (Pygame-ce desktop hoặc Pygbag/WASM trong trình duyệt)            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP/JSON (REST API)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FASTAPI BACKEND (task5/server/)              │
│  ├── app.py           – Định nghĩa routes, middleware, CORS        │
│  ├── auth.py          – bcrypt hash, JWT token, role-based access  │
│  └── repository.py    – SQLite queries, transactions, business logic │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ SQLite (file .db)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATABASE (task5/data/)                         │
│  ├── nguoi_dung        – Tài khoản, password hash, role            │
│  ├── tai_khoan_bao_mat – Mã bảo mật, JWT liên kết                  │
│  ├── tien_do_choi      – Điểm, nhiệm vụ, manh mối, progress        │
│  ├── answer_log        – Lịch sử trả lời câu hỏi                   │
│  ├── review_items      – Kho câu hỏi ôn tập                        │
│  ├── dia_diem, su_kien_lich_su, manh_moi, cau_hoi_on_tap…          │
└─────────────────────────────────────────────────────────────────┘
```

## Mối quan hệ Task 5 với Task 1–4

| Task | Chức năng | Mối quan hệ với Task 5 |
|------|-----------|------------------------|
| Task 1 | Xác thực, API cơ bản | Task 5 tái sử dụng auth, đăng nhập/đăng ký |
| Task 2 | Map Scene | Task 5 dùng Map B làm bản đồ chính |
| Task 3 | Bản đồ, danh mục, NPC | Task 5 dùng catalog dữ liệu Map B |
| Task 4 | Điều tra, manh mối, quiz, timeline | Task 5 lưu điểm quiz, review câu sai |
| Task 5 | Điểm, ôn tập, lưu tiến độ, web | Dựa trên Task 1–4, không thay đổi |

## Các module chính của Task 5

| File | Vai trò |
|------|---------|
| `task5/scoring_system.py` | Động cơ tính điểm, streak, xếp hạng, phần thưởng |
| `task5/review_system.py` | Kho câu hỏi ôn tập, JSON local, atomic write |
| `task5/server/app.py` | FastAPI routes, middleware, CORS, rate limit |
| `task5/server/auth.py` | bcrypt hash, JWT token, role-based access |
| `task5/server/repository.py` | SQLite queries, transactions, business logic |
| `task5/server/quest_policy.py` | Kiểm tra điều kiện mở khóa nhiệm vụ |
| `task5/api_client.py` | HTTP client chuẩn (để Desktop gọi API) |
| `task5/api_game_data_service.py` | Adapter API cho game data (browser + desktop) |
| `task5/browser_client.py` | Transport JSON bất đồng bộ cho Pygbag/WASM |
| `task5/build_web.py` | Staging Pygbag build, xóa đáp án trong WASM |
| `task5/patch_pygbag_build.py` | Xóa BrowserFS dead-code, ép autorun: 1 |
| `task5/leaderboard_scene.py` | Màn hình Bảng Vàng top 10 |
| `task5/settings_scene.py` | Màn hình cài đặt |
| `main_web.py` | Entry point cho Pygbag (WASM) |

## Bảo mật

- Không gửi đáp án đúng xuống browser (`public_questions` ẩn `answer`, `correct_index`, `explanation`).
- Client không tự quyết định điểm thưởng (server chấm duy nhất qua `ScoringEngine`).
- bcrypt hash + JWT token (hết hạn sau 1 giờ).
- Rate limit: đăng nhập 5/phút, quiz 30/phút.
- Account isolation qua `tai_khoan_bao_mat`.
- JWT_SECRET qua biến môi trường, không hardcode.
