# 04_PROGRESS_SQLITE.md – Giải thích Progress Save và SQLite

## File nguồn

- `task5/server/repository.py` – Repository SQLite, transactions, business logic
- `task5/server/quest_policy.py` – Kiểm tra điều kiện mở khóa nhiệm vụ
- `config.py` – Cấu hình đường dẫn SQLite

## Schema cơ bản

| Bảng | Mô tả | Khóa chính |
|------|-------|------------|
| `nguoi_dung` | Tài khoản người chơi | `ma_nguoi_dung` |
| `tai_khoan_bao_mat` | Password hash, mã bảo mật | `ma_nguoi_dung` |
| `tien_do_choi` | Điểm, nhiệm vụ, manh missão, progress | `ma_nguoi_dung` |
| `answer_log` | Lịch sử trả lời câu hỏi | (ma_nguoi_dung, ma_cau_hoi) |
| `review_items` | Kho câu hỏi ôn tập | (ma_nguoi_dung, ma_cau_hoi) |
| `dia_diem` | Địa điểm lịch sử | `ma_dia_diem` |
| `su_kien_lich_su` | Sự kiện lịch sử | `ma_su_kien` |
| `manh_moi` | Manh missione | `ma_manh_moi` |
| `cau_hoi_on_tap` | Câu hỏi ôn tập | `ma_cau_hoi` |

## Kết nối SQLite

```python
def _connect():
    conn, message = get_db_connection()
    if conn is None:
        raise RepositoryError(str(message))
    return conn
```

Chỉ kết nối đúng một database từ cấu hình (`SQLITE_DB_PATH`), không thử fallback database khác.

## Transaction (BEGIN IMMEDIATE)

Mọi thao tác ghi đều dùng `BEGIN IMMEDIATE` để khóa ngay từ đầu, tránh deadlock và race condition khi nhiều người chơi cùng lưu tiến độ.

```python
conn.execute("BEGIN IMMEDIATE")
try:
    # các thao tác ghi
    conn.commit()
except Exception as exc:
    conn.rollback()
    raise RepositoryError(str(exc)) from exc
finally:
    conn.close()
```

- `COMMIT`: Lưu dữ liệu vĩnh viễn.
- `ROLLBACK`: Hoàn tác nếu có lỗi.
- `finally: conn.close()`: Đóng kết nối sau mỗi thao tác.

## Lưu tiến độ (save_progress)

```python
def save_progress(user_id, current_loc_id, max_year, completed, task4):
    conn.execute("BEGIN IMMEDIATE")
    # Đọc tiến độ cũ
    old = c.fetchone()
    # Ghép danh sách địa điểm đã mở (không bị ghi đè nhầm)
    merged = set(json.loads(old["danh_sach_dia_diem_da_mo"] or "[]"))
    # Kiểm tra điều kiện mở khóa
    selected = validate_progress(catalog, merged, completed, current_loc_id)
    # Cập nhật điểm, năm mở khóa cao nhất (suy ra từ địa điểm, không tự khai)
    allowed_year = max([1914, int(selected["start"])] + [...])
    c.execute("UPDATE tien_do_choi SET ... WHERE ma_nguoi_dung=?", ...)
    conn.commit()
```

## Khôi phục tiến độ (load_progress)

```python
def load_progress(user_id):
    cursor.execute("SELECT ... FROM tien_do_choi WHERE ma_nguoi_dung=?", (user_id,))
    row = cursor.fetchone()
    # Parse JSON: completed, task4
    return {"score": ..., "current_loc_id": ..., "max_year": ..., "completed": ..., "task4": ...}
```

- Không gửi khóa server `_task5` ra client để lần lưu sau không ghi trả nhầm.
- Chỉ lấy các khóa là số (task4 metadata) để tránh ghi nhầm dữ liệu nội bộ.

## WAL và Busy Timeout

SQLite dùng WAL (Write-Ahead Logging) để nhiều kết nối đọc/ghi đồng thời. Nếu database bị bận (`SQLITE_BUSY`), hệ thống sẽ chờ và thử lại thay vì lỗi ngay lập tức.

## Migration

- Migration 008: Thêm bảng và cột cho Map B (19 địa điểm, 30 sự kiện, namespace 80000).
- Chạy migration trên database mới và bản sao database cũ.
- Kiểm tra idempotency (chạy lại không nhân đôi dữ liệu).
- Kiểm tra rollback, foreign_key_check, integrity_check.

## Bảo mật

- SQLite nằm ngoài thư mục static public, không để client truy cập trực tiếp.
- Không để `SQLITE_DB_PATH` trong thư mục web public.
- Backup bằng SQLite Backup API, không copy file khi WAL đang hoạt động.
