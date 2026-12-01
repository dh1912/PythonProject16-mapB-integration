# 05_FASTAPI_AUTH.md – Giải thích FastAPI, API, JWT và bảo mật

## File nguồn

- `task5/server/app.py` – Định nghĩa routes, middleware, CORS
- `task5/server/auth.py` – bcrypt hash, JWT token, role-based access
- `task5/server/repository.py` – SQLite queries, transactions

## Cấu trúc FastAPI

```python
app = FastAPI(title="Task 5 - Game Lịch sử Việt Nam", version="1.0")
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=TASK5_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
```

- `FastAPI`: Web framework tạo REST API.
- `Limiter`: Giới hạn tốc độ requests (rate limit).
- `CORS`: Cho phép frontend từ các origin được chỉ định gọi API.

## Endpoints chính

| Endpoint | Phương án | Mô tả | Bảo mật |
|----------|-----------|-------|---------|
| `/api/health` | GET | Kiểm tra SQLite và API hoạt động | Công khai |
| `/game/questions` | GET | Lấy bộ câu hỏi (ẩn đáp án) | Công khai |
| `/game/content?campaign=map_b` | GET | Lấy nội dung game Map B | Công khai |
| `/auth/register` | POST | Đăng ký tài khoản mới | Công khai |
| `/auth/login` | POST | Đăng nhập, trả về JWT token | Rate limit 5/phút |
| `/quiz/start` | POST | Bắt đầu phiên câu hỏi | Cần JWT |
| `/quiz/submit` | POST | Nộp câu hỏi, chấm điểm trên server | Rate limit 30/phút, cần JWT |
| `/progress/me` | GET | Lấy tiến độ người chơi | Cần JWT |
| `/progress/save` | POST | Lưu tiến độ | Cần JWT |
| `/quest/complete` | POST | Hoàn thành nhiệm vụ | Cần JWT |
| `/clues/collect` | POST | Thu thập manh missione | Cần JWT |
| `/review/me` | GET | Lấy danh sách câu hỏi ôn tập | Cần JWT |
| `/review/retry` | POST | Trả lời lại câu hỏi ôn tập | Cần JWT |
| `/review/summary` | GET | Tóm tắt tiến độ ôn tập | Cần JWT |
| `/leaderboard` | GET | Bảng xếp hạng top 10 | Công khai |

## Pydantic models

```python
class Quiz(BaseModel):
    ma_cau_hoi: str = Field(min_length=1, max_length=100)
    dap_an_chon: int = Field(ge=0, le=3)
    so_giay: float = Field(default=30, ge=0.25, le=3600, allow_inf_nan=False)
    session_id: str | None = Field(default=None, min_length=20, max_length=100)
```

- `ma_cau_hoi`: Mã câu hỏi.
- `dap_an_chon`: Lựa chọn 0–3.
- `so_giay`: Thời gian làm câu (server không tin giá trị này, tự tính).
- `session_id`: ID phiên câu hỏi (tránh gửi lại nhiều lần).

## Dependency Injection

```python
def get_current_user(credentials=Depends(_bearer)) -> dict[str, Any]:
    # Giải mã JWT, lấy user từ database
    ...
```

Mọi endpoint cần đăng nhập đều dùng `Depends(get_current_user)` để xác thực người dùng trước khi xử lý.

## CORS

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=TASK5_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
```

Chỉ cho phép các origin trong danh sách `TASK5_ALLOWED_ORIGINS` gọi API, ngăn cross-origin attacks.

## Rate limit

- Đăng nhập: 5 requests/phút (ngăn brute force).
- Quiz: 30 requests/phút (ngăn spam gửi câu trả lời).

## Authentication (bcrypt + JWT)

### Password hashing (bcrypt)

```python
def password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")

def password_matches(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("ascii"))
```

- `bcrypt` băm mật khẩu với salt ngẫu nhiên.
- Giới hạn 72 byte UTF-8 (kiểm tra trong `bcrypt_byte_limit`).
- Không lưu mật khẩu văn bản thô.

### JWT token

```python
def issue_token(user: dict[str, Any]) -> str:
    now = datetime.now(UTC)
    return jwt.encode({
        "sub": str(user["ma_nguoi_dung"]),
        "ma_nguoi_dung": int(user["ma_nguoi_dung"]),
        "vai_tro": normalize_role(user.get("vai_tro")),
        "iat": now,
        "exp": now + timedelta(hours=1),
    }, _secret(), algorithm="HS256")
```

- Token hết hạn sau 1 giờ.
- Chứa `ma_nguoi_dung` và `vai_tro` (player/giao_vien/quan_tri).
- `JWT_SECRET` phải tối thiểu 32 ký tự, lấy từ biến môi trường, không hardcode.

### Role-based access

```python
def normalize_role(value: Any) -> str:
    role = str(value or "player").strip().casefold()
    if role in {"admin", "quan_tri", "quản_trị", "administrator"}:
        return "quan_tri"
    if role in {"teacher", "giao_vien", "giáo_viên"}:
        return "giao_vien"
    return "nguoi_choi"
```

- `quan_tri`: Quản trị hệ thống.
- `giao_vien`: Giáo viên, xem báo cáo học sinh.
- `nguoi_choi`: Người chơi thường.

## Bảo mật quan trọng

1. **Không gửi đáp án đúng xuống browser** – `public_questions()` ẩn `answer`, `correct_index`, `explanation`, `giai_thich_chi_tiet`.
2. **Client không tự cộng điểm** – `ScoringEngine` tính điểm trên server, client chỉ nhận kết quả.
3. **Không thưởng trùng** – `answer_log` có UNIQUE constraint, `session` replay có `duplicate=True`, `points_awarded=0`.
4. **Account isolation** – Mỗi người dùng chỉ xem được tiến độ, review, điểm của mình qua `tai_khoan_bao_mat`.
5. **JWT_SECRET qua biến môi trường** – Không hardcode trong source hoặc Docker image.
6. **Không lộ mật khẩu/token trong log** – `api_client.py` không ghi token vào log.

## Teacher dashboard

- `/teacher` – Xem báo cáo học sinh (yêu cầu vai trò giao_vien/quan_tri).
- `/teacher/login` – Form đăng nhập giáo viên (chỉ chứa form, báo cáo thật yêu cầu JWT).
- `/teacher/report` – Trả về danh sách học sinh, điểm, hạng, câu hỏi sai nhiều nhất.
