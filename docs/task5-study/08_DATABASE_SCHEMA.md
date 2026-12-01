# 08_DATABASE_SCHEMA.md – Sơ đồ ERD và quan hệ database

## File nguồn

- `task5/server/repository.py` – Truy vấn SQLite, business logic
- `config.py` – Cấu hình `SQLITE_DB_PATH`

## Các bảng chính

### 1. nguoi_dung (Tài khoản)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_nguoi_dung | INTEGER PK | Mã người dùng (tự động tăng) |
| ten_dang_nhap | TEXT UNIQUE | Tên đăng nhập |
| mat_khau_ma_hoa | TEXT | Password hash (bcrypt) |
| ho_va_ten | TEXT | Họ tên đầy đủ |
| vai_tro | TEXT | Vai trò (player/giao_vien/quan_tri) |

### 2. tai_khoan_bao_mat (Mã bảo mật)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_nguoi_dung | INTEGER PK, FK → nguoi_dung | Mã người dùng |
| password_hash | TEXT | Mã hash bảo mật |

### 3. tien_do_choi (Tiến độ chơi)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_nguoi_dung | INTEGER PK, FK → nguoi_dung | Mã người dùng |
| ma_dia_diem_hien_tai | INTEGER | Địa điểm hiện tại (mặc định 1) |
| nam_mo_khoa_cao_nhat | INTEGER | Năm mở khóa cao nhất (mặc định 1914) |
| diem_tri_thuc | INTEGER | Tổng điểm kiến thức (mặc định 0) |
| danh_sach_dia_diem_da_mo | TEXT | JSON array các địa điểm đã mở |
| du_lieu_nhiem_vu | TEXT | JSON object dữ liệu nhiệm vụ (task4) |

### 4. answer_log (Lịch sử trả lời câu hỏi)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_nguoi_dung | INTEGER FK → nguoi_dung | Mã người dùng |
| ma_cau_hoi | TEXT | Mã câu hỏi |
| dung_sai | INTEGER | 1 = đúng, 0 = sai |
| diem | INTEGER | Điểm được cộng/trừ |
| thoi_gian | REAL | Thời gian làm câu (giây) |

**Ràng buộc:** UNIQUE(ma_nguoi_dung, ma_cau_hoi) – ngăn chặn trả lời trùng.

### 5. review_items (Kho câu hỏi ôn tập)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_nguoi_dung | INTEGER FK → nguoi_dung | Mã người dùng |
| ma_cau_hoi | TEXT | Mã câu hỏi |
| location_name | TEXT | Tên địa điểm |
| question_text | TEXT | Nội dung câu hỏi |
| options_json | TEXT | JSON array các lựa chọn |
| correct_index | INTEGER | Chỉ số đáp án đúng (0–3) |
| user_choice | INTEGER | Lựa chọn của người dùng |
| explanation | TEXT | Giải thích câu trả lời |
| source_title | TEXT | Nguồn trích dẫn |
| source_citation | TEXT | Trích dẫn chi tiết |
| status | TEXT | PENDING / MASTERED |
| retry_count | INTEGER | Số lần đã trả lời lại |
| reward_awarded | INTEGER | 0/1 – đã nhận thưởng hay chưa |
| updated_at | REAL | Thời gian cập nhật gần nhất |

**Ràng buộc:** UNIQUE(ma_nguoi_dung, ma_cau_hoi)

### 6. dia_diem (Địa điểm)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_dia_diem | INTEGER PK | Mã địa điểm |
| ten_dia_diem | TEXT | Tên địa điểm |
| khu_vuc | TEXT | Khu vực |
| ... | ... | Các cột thông tin khác |

### 7. su_kien_lich_su (Sự kiện lịch sử)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_su_kien | INTEGER PK | Mã sự kiện |
| ten_su_kien | TEXT | Tên sự kiện |
| nam_dien_ra | INTEGER | năm diễn ra |
| ma_dia_diem | INTEGER FK → dia_diem | Mã địa điểm liên kết |
| ... | ... | Các cột thông tin khác |

### 8. manh_moi (Manh missione)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_manh_moi | INTEGER PK | Mã manh missione |
| ma_su_kien | INTEGER FK → su_kien_lich_su | Mã sự kiện liên kết |
| tieu_de_manh_moi | TEXT | Tiêu đề manh missione |
| loai_manh_moi | TEXT | Loại manh missione |
| noi_dung_chi_tiet | TEXT | Nội dung chi tiết |
| ... | ... | Các cột thông tin khác |

### 9. cau_hoi_on_tap (Câu hỏi ôn tập)

| Cột | Kiểu | Mô tả |
|-----|------|-------|
| ma_cau_hoi | INTEGER PK | Mã câu hỏi |
| noi_dung_cau_hoi | TEXT | Nội dung câu hỏi |
| dap_an_a/b/c/d | TEXT | Các đáp án A–D |
| dap_an_dung | TEXT | Đáp án đúng (A/B/C/D) |
| giai_thich_chi_tiet | TEXT | Giải thích chi tiết |
| ma_su_kien | INTEGER FK → su_kien_lich_su | Mã sự kiện liên kết |
| nguon_trich_dan | TEXT | Nguồn trích dẫn |
| ... | ... | Các cột thông tin khác |

## Bảng Map B (namespace 80000)

Các bảng Map B dùng ID > 80000 để tránh xung đột với ID legacy:

| Bảng | Mô tả |
|------|-------|
| `map_b_events` | Sự kiện Map B (quest_id > 80000) |
| `map_b_questions` | Câu hỏi Map B |
| `map_b_evidence` | Manh missione Map B (evidence) |

## Quan hệ giữa các bảng

```
nguoi_dung 1───N tien_do_choi
nguoi_dung 1───N tai_khoan_bao_mat
nguoi_dung 1───N answer_log
nguoi_dung 1───N review_items
dia_diem 1───N su_kien_lich_su
su_kien_lich_su 1───N manh_moi
su_kien_lich_su 1───N cau_hoi_on_tap
```

## Truy vấn quan trọng

### Lấy tiến độ người chơi

```sql
SELECT ma_dia_diem_hien_tai, nam_mo_khoa_cao_nhat, diem_tri_thuc,
       danh_sach_dia_diem_da_mo, du_lieu_nhiem_vu
FROM tien_do_choi WHERE ma_nguoi_dung = ?
```

### Lấy câu hỏi ôn tập của người dùng

```sql
SELECT ma_cau_hoi, location_name, question_text, options_json, correct_index,
       user_choice, explanation, source_title, source_citation, status,
       retry_count, reward_awarded
FROM review_items WHERE ma_nguoi_dung = ?
ORDER BY status='PENDING' DESC, updated_at DESC
```

### Lấy Bảng Vàng

```sql
SELECT u.ho_va_ten AS display_name, p.diem_tri_thuc AS score
FROM tien_do_choi p
JOIN nguoi_dung u ON u.ma_nguoi_dung = p.ma_nguoi_dung
ORDER BY p.diem_tri_thuc DESC LIMIT 10
```

## Transaction và bảo toàn dữ liệu

Mọi thao tác ghi đều dùng `BEGIN IMMEDIATE`:
- Ngăn chặn race condition khi nhiều người chơi cùng lưu.
- Nếu có lỗi, `ROLLBACK` hoàn tác toàn bộ thay đổi.
- `COMMIT` lưu vĩnh viễn sau khi kiểm tra thành công.

## Kiểm tra toàn vẹn

- `PRAGMA integrity_check` = ok
- `PRAGMA foreign_key_check` = không có lỗi
- Migration 008 chạy an toàn, không mất dữ liệu người chơi

## Bảo mật

- SQLite nằm ngoài thư mục static public.
- Không để `SQLITE_DB_PATH` trong thư mục web public.
- Password hash (bcrypt), không lưu mật khẩu văn bản thô.
- JWT_SECRET qua biến môi trường, không hardcode.
