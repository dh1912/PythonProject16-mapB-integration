# TASK 5 – Kỹ thuật

## Mục tiêu
- Điểm kiến thức
- Ôn tập sau màn
- Lưu tiến độ
- Triển khai web

## Thành phần
| File | Vai trò |
|---|---|
| task5/scoring_system.py | Động cơ tính điểm |
| task5/review_system.py | Kho ôn tập câu hỏi |
| task5/server/repository.py | Repository SQLite |
| task5/server/app.py | FastAPI endpoints |
| task5/server/auth.py | Xác thực bcrypt, JWT |
| task5/settings_scene.py | Cài đặt |
| task5/leaderboard_scene.py | Bảng Vàng |
| scenes/review_scene.py | Giao diện ôn tập |
| scenes/login_scene.py | Đăng nhập/đăng ký |

## Công thức tính điểm
- base_points: 30/câu
- speed_bonus = max(0, (30 - elapsed_seconds) * 0.8)
- multiplier = min(1.5, 1.0 + max(0, correct_streak - 1) * 0.1)
- earned = round((base_points + speed_bonus) * multiplier)

## Xếp hạng
- ≥ 1000: S - Bậc Thầy Sử Học Việt Nam
- ≥ 600: A - Nhà Nghiên cứu Lịch sử
- ≥ 300: B - Học giả Sử học
- ≥ 100: C - Người Tìm kiếm Tư liệu
- < 100: D - Tập sự Lịch sử

## Bảo mật
- bcrypt hash, JWT 1 giờ
- Không gửi đáp án xuống client
- Không tự cộng điểm client
- Rate limit đăng nhập 5/phút

## Kết quả kiểm thử
- 220 pytest passed
- 7 subtests passed
- Backend 60/60 Map B, 56/56 Legacy
- Desktop gameplay PASS
- Web build PASS (Pygbag 0.9.3)
- Web runtime manual (Windows): PASS (người dùng kiểm thử trực tiếp, window.task5GameReady = true, 14/14 tiêu chí đạt)
- Web automation headless: NOT FULLY VERIFIED (giới hạn môi trường)

## Buộc
PUBLIC WEB DEPLOYMENT = NOT DEPLOYED (chưa triển khai hosting)
Docker CLI không có ⇒ ghi BLOCKED
Git repository chưa có ⇒ ghi BLOCKED
