# 00_READ_FIRST.md – Hướng dẫn thứ tự đọc code Task 5

Chào mừng bạn đến với tài liệu học tập Task 5 của dự án PythonProject16-mapB-integration.

## Mục tiêu tài liệu này

Giúp sinh viên hiểu rõ source code Task 5 để tự tin giải thích khi giảng viên hỏi trên vãn đáp vào ngày 04/12/2026.

## Thứ tự đọc đề xuất

| Thứ tự | File | Nội dung chính | Mức độ khó |
|--------|------|----------------|------------|
| 1 | `docs/task5-study/01_ARCHITECTURE.md` | Kiến trúc tổng quan, mối quan hệ Task 5 với Task 1–4 | Dễ |
| 2 | `docs/task5-study/02_SCORING_CODE.md` | Công thức tính điểm, xếp hạng, streak, phần thưởng ôn tập | Dễ |
| 3 | `docs/task5-study/03_REVIEW_CODE.md` | Lưu câu sai, ôn tập sau màn, cập nhật trạng thái | Trung bình |
| 4 | `docs/task5-study/04_PROGRESS_SQLITE.md` | Schema SQLite, lưu/khôi phục tiến độ, transaction | Trung bình |
| 5 | `docs/task5-study/05_FASTAPI_AUTH.md` | API, JWT, bcrypt, bảo mật | Trung bình |
| 6 | `docs/task5-study/06_WEB_DEPLOYMENT.md` | Pygbag, WASM, Cloudflare Tunnel, hai file BAT khởi động | Trung bình |
| 7 | `docs/task5-study/07_GAMEPLAY_DATA_FLOW.md` | Trace luồng gameplay từ đăng nhập đến lưu tiến độ | Khó |
| 8 | `docs/task5-study/08_DATABASE_SCHEMA.md` | Sơ đồ ERD, quan hệ giữa các bảng | Khó |
| 9 | `docs/task5-study/09_CODE_EXAM_QUESTIONS.md` | 50+ câu hỏi vấn đáp thi vãn | Khó |
| 10 | `docs/task5-study/10_TASK5_FILE_INDEX.md` | Bảng tra cứu toàn bộ file, class, function, API | Khó |

## Cách sử dụng tài liệu

1. Đọc file `01_ARCHITECTURE.md` trước để nắm kiến trúc tổng thể.
2. Đọc code thật trong thư mục `task5/` kèm theo tài liệu tương ứng.
3. Đối chiếu code thật với giải thích trong tài liệu.
4. Luyện tập trả lời các câu hỏi trong `09_CODE_EXAM_QUESTIONS.md` mà không đọc trước đáp án.

## Lưu ý quan trọng

- Tất cả tài liệu dựa trên source code thật đang tồn tại trong project.
- Không dùng code tự tưởng tượng thay thế code project.
- Không sửa công thức tính điểm, không thay đổi business logic.
- Không làm PowerPoint, không viết nội dung thuyết trình.
- Branch làm việc: `study/task5-clean-code` (không merge trực tiếp vào `main`).
