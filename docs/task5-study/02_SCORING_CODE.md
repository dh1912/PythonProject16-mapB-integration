# 02_SCORING_CODE.md – Giải thích code tính điểm

## File nguồn

`C:\Users\Admin\Documents\PythonProject16-mapB-integration\task5\scoring_system.py`

## Lớp ScoringEngine

```python
class ScoringEngine:
    RANKS: ClassVar[tuple[tuple[int, str], ...]] = (
        (1000, "S"), (600, "A"), (300, "B"), (100, "C"), (0, "D")
    )
    TITLES: ClassVar[dict[str, str]] = {
        "S": "Bậc Thầy Sử Học Việt Nam",
        "A": "Nhà Nghiên cứu Lịch sử",
        "B": "Học giả Sử học",
        "C": "Người Tìm kiếm Tư liệu",
        "D": "Tập sự Lịch sử",
    }
```

- `RANKS`: Bảng ngưỡng điểm và hạng tương ứng.
- `TITLES`: Tên gọi chi tiết cho từng hạng.

## Hàm calculate_rank

```python
def calculate_rank(self, score: int) -> str:
    score = max(0, int(score))
    return next(rank for minimum, rank in self.RANKS if score >= minimum)
```

- Trả về hạng cao nhất mà điểm số đạt được.
- Ví dụ: điểm 1200 → hạng "S"; điểm 700 → hạng "A"; điểm 50 → hạng "D".

## Hàm record_answer

```python
def record_answer(self, is_correct: bool, elapsed_seconds: float = 0, base_points: int = 30) -> int:
```

### Công thức

| Trường hợp | Công thức | Kết quả |
|------------|-----------|---------|
| Câu sai | `total_score = max(0, total_score - 10)` | Trừ 10 điểm |
| Câu đúng | `earned = round((base_points + speed_bonus) * multiplier)` | Cộng điểm |

### Thưởng tốc độ

```python
speed_bonus = max(0, (30 - max(0, float(elapsed_seconds))) * 0.8)
```

- Càng trả lời nhanh, thưởng càng cao.
- Tối đa 30 giây → thưởng 0; dưới 30 giây → thưởng dương.

### Hệ số streak

```python
multiplier = min(1.5, 1.0 + max(0, self.correct_streak - 1) * 0.1)
```

- Mỗi câu đúng liên tiếp tăng hệ số nhân.
- Tối đa 1.5×.

## Hàm record_wrong_once

Phạt một câu sai tối đa một lần trong phiên chơi. Không phạt trùng nếu cùng câu hỏi bị sai nhiều lần.

## Hàm record_review_reward

Cộng 15 điểm một lần cho mỗi câu hỏi khi ôn tập đúng. Không thưởng trùng nếu đã thưởng trước đó.

## Hàm add_points

Cộng điểm thô (dùng cho hoàn thành nhiệm vụ).

## Hàm export_summary

Xuất tóm tắt điểm, hạng, số câu đúng/sai để trả về client.

## Ví dụ tính điểm cụ thể

| Số câu đúng | Thời gian streaks | Điểm cơ bản | Thưởng tốc độ | Hệ số | Điểm cộng | Tổng điểm |
|-------------|-------------------|-------------|---------------|-------|-----------|-----------|
| 1 | 1 | 30 | 24 (5 giây) | 1.0 | 54 | 54 |
| 2 | 2 | 30 | 20 (10 giây) | 1.1 | 55 | 109 |
| 3 | 3 | 30 | 16 (15 giây) | 1.2 | 55 | 164 |
| 1 sai | - | - | - | - | -10 | 154 |

## Bảo mật

- Điểm được tính trên server (`repository.submit_answer` gọi `ScoringEngine`).
- Client không thể tự gọi `record_answer` để cộng điểm.
- Không gửi đáp án đúng xuống browser.
