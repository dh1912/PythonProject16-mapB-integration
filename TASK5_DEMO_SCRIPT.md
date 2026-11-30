# TASK 5 – Kịch bản demo

## Slide 1: Mục tiêu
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
- Pygbag/WASM
- FastAPI + SQLite
- CORS, JWT secret
- HTTPS reverse proxy

## Slide 10: Giới hạn
- Browser runtime chưa nghiệm thu trên môi trường này
- Docker CLI chưa có
- Git repository chưa có
