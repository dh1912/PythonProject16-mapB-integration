# 03_REVIEW_CODE.md – Giải thích Review System

## File nguồn

`C:\Users\Admin\Documents\PythonProject16-mapB-integration\task5\review_system.py`

## Lớp ReviewStatus

```python
class ReviewStatus(str, Enum):
    PENDING = "PENDING"
    MASTERED = "MASTERED"
```

- `PENDING`: Câu hỏi cần ôn tập.
- `MASTERED`: Câu hỏi đã học thành thạo.

## Lớp ReviewQuestion

Lưu trữ thông tin một câu hỏi ôn tập: id, nội dung, đáp án, lựa chọn của người dùng, giải thích, trạng thái, số lần retry, phần thưởng đã được trao hay chưa.

## Lớp RetryResult

Kết quả trả lời lại trong ôn tập: đúng/sai, id câu hỏi, trạng thái mới.

## Lớp ReviewManager

Quản lý kho câu hỏi ôn tập của một người dùng. Dùng file JSON riêng cho mỗi người dùng (account isolation).

### Hàm _load

Đọc file JSON của người dùng, chuyển đổi từng mục thành `ReviewQuestion`. Bỏ qua mục không hợp lệ.

### Hàm _save (atomic write)

```python
with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.storage_path.parent, delete=False) as stream:
    temporary = stream.name
    json.dump(payload, stream, ensure_ascii=False, indent=2)
    stream.flush()
    os.fsync(stream.fileno())
os.replace(temporary, self.storage_path)
```

- Ghi file tạm cùng thư mục.
- Dùng `os.replace()` để thay thế nguyên tử (atomic), tránh JSON bị cắt dở nếu máy tắt đột ngột.
- `os.fsync()` đảm bảo dữ liệu đã ghi vào ổ cứng trước khi replace.

### Hàm claim_reward

Đánh dấu đã nhận thưởng cho câu hỏi mastery. Không nhận thưởng trùng nếu đã thưởng trước đó.

### Hàm record_mistake

Lưu câu hỏi sai vào kho ôn tập. Nếu câu hỏi đã tồn tại, cập nhật `user_choice`, đặt trạng thái về `PENDING`, tăng `retry_count`.

### Hàm retry_answer

Người dùng trả lời lại câu hỏi trong ôn tập. Cập nhật `user_choice`, tăng `retry_count`, đặt trạng thái `MASTERED` nếu đúng, `PENDING` nếu sai.

## Mối quan hệ JSON local và SQLite backend

| Thành phần | Lưu trữ | Mục đích |
|------------|---------|----------|
| `task5/review_system.py` | File JSON cục bộ (mỗi người dùng một file) | Ôn tập câu hỏi sai phía client/desktop |
| `task5/server/repository.py` | Bảng `review_items` trong SQLite | Ôn tập câu hỏi sai phía server/API |
| Đồng bộ | Giữ trạng thái PENDING/MASTERED nhất quán | Người dùng không mất tiến độ ôn tập khi đổi thiết bị |

## Bảo mật

- Mỗi người dùng có file JSON riêng (`player_<user_id>.json` hoặc `guest_<id>.json`).
- Không lộ đáp án đúng trong file JSON cho câu hỏi chưa được trả lời đúng.
- Không nhận thưởng nhiều lần (`reward_awarded` flag).
