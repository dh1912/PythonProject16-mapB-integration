# TASK 5 – trạng thái hiện tại (sau nghiệm thu cuối cùng)

### Thành phần
| Hệ thống | Trạng thái | Ghi chú |
|---|---|---|
| Scoring System | PASS | task5/scoring_system.py |
| Review System | PASS | review_items, retry_review |
| Leaderboard | PASS | /leaderboard |
| Settings | PASS | task5/settings_scene.py |
| Authentication | PASS | bcrypt, JWT |
| Progress Save | PASS | /progress/save |
| Quiz Session | PASS | /quiz/start, /quiz/submit |
| Duplicate Submit Protection | PASS | answer_log UNIQUE |
| Server-side Scoring | PASS | submit_answer chấm trên server |
| Generation Guard | PASS | _session_generation |
| Account Isolation | PASS | /progress/me, tai_khoan_bao_mat |

### Endpoint compatibility
- /quiz/start — PASS
- /quiz/submit — PASS
- /clues/collect — PASS
- /quest/complete — PASS
- /review/retry — PASS
- /progress/save — PASS

### Kiểm thử tải
| Legacy | 4 | 56 | 56 | 0 | 0 | ~117 ms | ~290 ms |
| Map B | 4 | 60 | 60 | 0 | 0 | ~129 ms | ~332 ms |

### Kiểm thử web runtime (thủ công trên Windows)
- Người dùng đã kiểm thử trực tiếp game web trên Windows: PASS
- window.task5GameReady trả về true
- 14/14 tiêu chí nghiệm thu web local đạt
- Không phát hiện lỗi nghiêm trọng trong Console

### Kiểm thử web runtime (automated headless)
- WEB AUTOMATION HEADLESS = NOT FULLY VERIFIED (giới hạn môi trường headless Chromium, không phải lỗi game)
- Manual browser test trên Windows đã đạt PASS và thay thế cho phần này trong phạm vi nghiệm thu local

### Buộc
- PUBLIC WEB DEPLOYMENT = NOT DEPLOYED (chưa triển khai hosting, chưa được người dùng cho phép phát sinh chi phí)
- Docker CLI không có trong môi trường này ⇒ ghi BLOCKED, không triển khai public
