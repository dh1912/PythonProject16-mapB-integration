# TASK 5 – Nội dung 10 slide báo cáo

## Slide 1: Mục tiêu Task 5
- Điểm kiến thức
- Ôn tập sau màn
- Lưu tiến độ
- Triển khai web

## Slide 2: Kiến trúc
- ScoringSystem, ReviewSystem, repository
- FastAPI endpoints: /quiz/start, /quiz/submit, /clues/collect, /quest/complete, /progress/save, /review/retry
- Pygbag/WASM canvas

## Slide 3: Công thức tính điểm
- base_points: 30
- speed_bonus = max(0, (30 - elapsed_seconds) * 0.8)
- multiplier = min(1.5, 1.0 + max(0, streak - 1) * 0.1)
- earned = round((base_points + speed_bonus) * multiplier)

## Slide 4: Bảo mật
- bcrypt hash, JWT 1 giờ
- Không gửi đáp án xuống client
- Không tự cộng điểm client
- Rate limit đăng nhập 5/phút

## Slide 5: Kết quả kiểm thử
- 220 pytest passed
- 7 subtests passed
- Backend 60/60 Map B, 56/56 Legacy
- Desktop gameplay PASS
- Web build PASS (Pygbag 0.9.3)
- Web runtime manual (Windows): PASS
- Web automation headless: NOT FULLY VERIFIED

## Slide 6: Scoring System
- Xếp hạng S/A/B/C/D
- Thưởng tốc độ
- Streak câu đúng
- Xếp hạng S/A/B/C/D

## Slide 7: Review System
- Lưu câu sai
- Trả lời lại
- Trạng thái PENDING/MASTERED
- Thưởng 15 điểm một lần

## Slide 8: Progress Save
- Lưu điểm, nhiệm vụ, manh mối
- Khôi phục sau restart/refresh
- Account isolation
- Duplicate submit protection

## Slide 9: Triển khai web
- Pygbag/WASM build PASS
- FastAPI + SQLite persistent storage
- CORS, JWT secret qua biến môi trường
- HTTPS reverse proxy (khi triển khai công khai)
- Browser runtime manual (Windows): PASS (người dùng kiểm thử trực tiếp)
- Public deployment: NOT DEPLOYED (chưa được người dùng cho phép phát sinh chi phí)

## Slide 10: Giới hạn
- Automated headless browser test: NOT FULLY VERIFIED (giới hạn môi trường headless Chromium)
- Docker CLI không có ⇒ ghi BLOCKED
- Git repository chưa có ⇒ ghi BLOCKED
- Không triển khai public vì chưa được người dùng cho phép
