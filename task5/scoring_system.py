"""Score calculation and rank badges for the history game.

Server-side scoring engine. All point calculation happens here; the client
never decides score or rewards. Used by both desktop and FastAPI backend.
"""

from __future__ import annotations

from typing import ClassVar


class ScoringEngine:
    """Tính điểm, streak, xếp hạng và phần thưởng ôn tập."""

    RANKS: ClassVar[tuple[tuple[int, str], ...]] = (
        (1000, "S"),
        (600, "A"),
        (300, "B"),
        (100, "C"),
        (0, "D"),
    )
    TITLES: ClassVar[dict[str, str]] = {
        "S": "Bậc Thầy Sử Học Việt Nam",
        "A": "Nhà Nghiên cứu Lịch sử",
        "B": "Học giả Sử học",
        "C": "Người Tìm kiếm Tư liệu",
        "D": "Tập sự Lịch sử",
    }

    def __init__(self, total_score: int = 0) -> None:
        """Khởi động engine với tổng điểm hiện tại (mặc định 0)."""
        self.total_score = max(0, int(total_score))
        self.correct_streak = 0
        self.awarded_reviews: set[str] = set()
        self.penalized_questions: set[str] = set()
        self.correct_answers = 0
        self.incorrect_answers = 0

    def calculate_rank(self, score: int) -> str:
        """Trả về hạng từ bảng RANKS dựa trên điểm số."""
        score = max(0, int(score))
        return next(rank for minimum, rank in self.RANKS if score >= minimum)

    def record_answer(self, is_correct: bool, elapsed_seconds: float = 0, base_points: int = 30) -> int:
        """Ghi chấm một câu trả lời; trả về điểm cộng/trừ (−10 nếu sai)."""
        if not is_correct:
            self.correct_streak = 0
            self.incorrect_answers += 1
            self.total_score = max(0, self.total_score - 10)
            return -10
        self.correct_streak += 1
        self.correct_answers += 1
        speed_bonus = max(0, (30 - max(0, float(elapsed_seconds))) * 0.8)
        multiplier = min(1.5, 1.0 + max(0, self.correct_streak - 1) * 0.1)
        earned = round((int(base_points) + speed_bonus) * multiplier)
        self.total_score += earned
        return earned

    def record_wrong_once(self, question_id: str | int) -> int:
        """Phạt một câu sai tối đa một lần trong phiên chơi hiện tại.

        Trả về −10 nếu bị phạt, 0 nếu đã bị phạt trước đó (không phạt trùng).
        """
        key = str(question_id)
        if key in self.penalized_questions:
            self.correct_streak = 0
            return 0
        self.penalized_questions.add(key)
        self.correct_streak = 0
        self.incorrect_answers += 1
        self.total_score = max(0, self.total_score - 10)
        return -10

    def record_review_reward(self, question_id: str | int) -> int:
        """Cộng thưởng ôn tập 15 điểm một lần cho mỗi câu hỏi.

        Trả về 15 nếu thưởng lần đầu, 0 nếu đã thưởng trước đó.
        """
        key = str(question_id)
        if key in self.awarded_reviews:
            return 0
        self.awarded_reviews.add(key)
        self.total_score += 15
        return 15

    def add_points(self, points: int) -> int:
        """Cộng điểm thô (dùng cho hoàn thành nhiệm vụ)."""
        self.total_score = max(0, self.total_score + int(points))
        return self.total_score

    def export_summary(self) -> dict[str, object]:
        """Xuất tóm tắt điểm, hạng, số câu đúng/sai để trả về client."""
        rank = self.calculate_rank(self.total_score)
        return {
            "total_score": self.total_score,
            "rank": rank,
            "rank_title": self.TITLES[rank],
            "correct_answers": self.correct_answers,
            "incorrect_answers": self.incorrect_answers,
        }
