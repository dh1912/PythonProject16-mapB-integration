# Bản đồ định danh Map B

Quy tắc chung: ID trong catalog B **không được coi là ID runtime của gameplay A**. Nếu ID trùng nhưng nội dung khác, dùng namespace hoặc versioning.

## Chênh lệch quan trọng
- A địa điểm `2` = Kinh thành Huế. B địa điểm `2` = Hương Cảng (Hong Kong). ⇒ Không đồng nhất.
- A scene chọn một sự kiện đại diện cho mỗi địa điểm. B có 30 sự kiện riêng biệt trên 19 địa điểm.
- Giữ nguyên bảng `nguoi_dung`, `tien_do_choi`, `answer_log`, `review_items`, `question_sessions` của A; không xóa, không `DROP TABLE`.

## Namespace Map B (migration 008)
| Thuộc tính | Ma nguồn (catalog B) | ID runtime (gameplay) | Bảng |
|---|---|---|---|
| Địa điểm vật lý | ma_dia_diem 1–19 | 80001–80019 | `map_b_locations` |
| Sự kiện | ma_su_kien 1–30 | 80001–80030 | `map_b_events` |
| Quản lý nhiệm vụ | ma_su_kien 1–30 | 80001–80030 | `map_b_events.quest_id` |
| Manh mối | ma_manh_moi 1–30 | 80001–80030 | `map_b_evidence.clue_id` |
| Câu hỏi | ma_cau_hoi 1–30 | 80001–80030 | `map_b_questions.question_id` |

## Ánh xạ giữa B và gameplay
Mỗi sự kiện B có ba khóa tách biệt:
- `source_id`: ID gốc trong catalog B (1–30), dùng chỉ đọc nội dung.
- `location_id`: địa điểm vật lý nơi sự kiện xảy ra (80001–80019).
- `event_id`/`quest_id`: mốc gameplay riêng, dùng cho lưu tiến độ, quiz, manh mối, hoàn thành nhiệm vụ.

Mục đích: giữ tài khoản, điểm số, review history, tiến độ nhiệm vụ của A và không ảnh hưởng đến dữ liệu legacy.