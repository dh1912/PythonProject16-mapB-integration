"""
================================================================================
SCENES/BASE_SCENE.PY - LỚP CƠ SỞ VÀ QUẢN LÝ CẢNH THEO MẪU THIẾT KẾ STATE PATTERN
================================================================================
Cung cấp khung kiến trúc Hướng đối tượng (OOP) chuẩn cho toàn bộ các màn hình
trong game (Login, Map, Investigation, Deduction, Review, v.v.).
Loại bỏ tình trạng "God Class" và quản lý phân tán các màn hình.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import pygame


class BaseScene(ABC):
    """Lớp cha trừu tượng cho mọi Cảnh (Scene) trong Game."""

    def __init__(self, name: str = "BaseScene"):
        self.name = name
        self.manager: Optional["SceneManager"] = None

    def on_enter(self, **kwargs):
        """Được gọi tự động khi người chơi bước vào Cảnh này."""
        pass

    def on_exit(self):
        """Được gọi tự động khi Cảnh này kết thúc và chuẩn bị đổi cảnh."""
        pass

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Xử lý sự kiện bàn phím, chuột riêng của Cảnh.
        
        Trả về một chuỗi lệnh điều hướng (nếu có), ví dụ: 'map', 'quit', 'deduction'.
        """
        pass

    def update(self, dt: float = 0.0):
        """Cập nhật logic thời gian, hoạt ảnh chuyển động theo Delta-Time (giây)."""
        pass

    @abstractmethod
    def draw(self, screen: pygame.Surface):
        """Vẽ toàn bộ thành phần giao diện của Cảnh lên màn hình."""
        pass


class SceneManager:
    """Bộ điều phối cảnh (Scene Manager) theo mô hình State & Stack."""

    def __init__(self):
        self._scenes: Dict[str, BaseScene] = {}
        self._current_scene: Optional[BaseScene] = None
        self._scene_stack: list[BaseScene] = []

    def register(self, name: str, scene: BaseScene):
        """Đăng ký một Cảnh vào hệ thống."""
        scene.manager = self
        self._scenes[name] = scene

    @property
    def current(self) -> Optional[BaseScene]:
        return self._current_scene

    @property
    def current_name(self) -> str:
        return self._current_scene.name if self._current_scene else ""

    def change_scene(self, name: str, **kwargs):
        """Chuyển sang cảnh mới hoàn toàn."""
        if name not in self._scenes:
            raise KeyError(f"Cảnh '{name}' chưa được đăng ký trong SceneManager.")

        if self._current_scene:
            self._current_scene.on_exit()

        self._current_scene = self._scenes[name]
        self._current_scene.on_enter(**kwargs)

    def push_scene(self, name: str, **kwargs):
        """Đẩy cảnh mới lên đỉnh ngăn xếp (phù hợp cho bảng xác nhận, pop-up)."""
        if name not in self._scenes:
            raise KeyError(f"Cảnh '{name}' chưa được đăng ký.")

        if self._current_scene:
            self._scene_stack.append(self._current_scene)

        self._current_scene = self._scenes[name]
        self._current_scene.on_enter(**kwargs)

    def pop_scene(self):
        """Quay lại cảnh trước đó trong ngăn xếp."""
        if not self._scene_stack:
            return

        if self._current_scene:
            self._current_scene.on_exit()

        self._current_scene = self._scene_stack.pop()

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        if self._current_scene:
            return self._current_scene.handle_event(event)
        return None

    def update(self, dt: float = 0.0):
        if self._current_scene:
            self._current_scene.update(dt)

    def draw(self, screen: pygame.Surface):
        if self._current_scene:
            self._current_scene.draw(screen)


def format_mmss(seconds: float) -> str:
    """Định dạng số giây thành MM:SS (phút:giây)."""
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def draw_flame_icon(surface: pygame.Surface, cx: int, cy: int, size: int = 18, active: bool = True) -> None:
    """Vẽ biểu tượng đốm lửa vector 2 lớp cho chuỗi trả lời đúng (streak)."""
    s = max(10, int(size))
    outer_col = (242, 92, 24) if active else (155, 148, 138)
    inner_col = (255, 214, 64) if active else (195, 188, 178)
    edge_col = (180, 48, 12) if active else (120, 114, 106)

    outer_pts = [
        (cx, cy - s // 2),
        (cx + int(s * 0.36), cy - int(s * 0.1)),
        (cx + int(s * 0.34), cy + int(s * 0.25)),
        (cx + int(s * 0.14), cy + int(s * 0.48)),
        (cx - int(s * 0.14), cy + int(s * 0.48)),
        (cx - int(s * 0.34), cy + int(s * 0.25)),
        (cx - int(s * 0.32), cy - int(s * 0.08)),
        (cx - int(s * 0.12), cy - int(s * 0.22)),
    ]
    pygame.draw.polygon(surface, outer_col, outer_pts)
    pygame.draw.polygon(surface, edge_col, outer_pts, 1)

    inner_pts = [
        (cx, cy - int(s * 0.14)),
        (cx + int(s * 0.18), cy + int(s * 0.16)),
        (cx + int(s * 0.08), cy + int(s * 0.38)),
        (cx - int(s * 0.08), cy + int(s * 0.38)),
        (cx - int(s * 0.18), cy + int(s * 0.16)),
    ]
    pygame.draw.polygon(surface, inner_col, inner_pts)


def draw_timer_icon(surface: pygame.Surface, cx: int, cy: int, size: int = 16, color=(45, 125, 80)) -> None:
    """Vẽ biểu tượng đồng hồ bấm giờ vector sắc nét."""
    r = max(5, size // 2)
    pygame.draw.rect(surface, color, (cx - 2, cy - r - 3, 4, 3))
    pygame.draw.circle(surface, (255, 255, 255), (cx, cy), r)
    pygame.draw.circle(surface, color, (cx, cy), r, 2)
    pygame.draw.line(surface, color, (cx, cy), (cx, cy - max(2, r - 3)), 2)
    pygame.draw.line(surface, color, (cx, cy), (cx + max(2, r - 3), cy + 1), 2)


def draw_trophy_icon(surface: pygame.Surface, cx: int, cy: int, size: int = 20, color=(205, 145, 22)) -> None:
    """Vẽ biểu tượng Cúp Vàng vector sắc nét."""
    s = max(12, int(size))
    base_w, base_h = int(s * 0.8), max(3, int(s * 0.2))
    pygame.draw.rect(surface, color, (cx - base_w // 2, cy + int(s * 0.34), base_w, base_h), border_radius=2)
    stem_w, stem_h = max(3, int(s * 0.22)), int(s * 0.28)
    pygame.draw.rect(surface, color, (cx - stem_w // 2, cy + int(s * 0.1), stem_w, stem_h))
    top_w, bot_w = int(s * 0.86), int(s * 0.42)
    top_y, bot_y = cy - int(s * 0.48), cy + int(s * 0.12)
    cup_poly = [
        (cx - top_w // 2, top_y),
        (cx + top_w // 2, top_y),
        (cx + bot_w // 2, bot_y),
        (cx - bot_w // 2, bot_y),
    ]
    pygame.draw.polygon(surface, color, cup_poly)
    arc_r = max(5, int(s * 0.42))
    pygame.draw.arc(surface, color, (cx - top_w // 2 - arc_r // 2, top_y + 1, arc_r, arc_r), 1.57, 4.71, 2)
    pygame.draw.arc(surface, color, (cx + top_w // 2 - arc_r // 2, top_y + 1, arc_r, arc_r), 4.71, 1.57, 2)


def draw_user_icon(surface: pygame.Surface, cx: int, cy: int, size: int = 20, color=(57, 103, 70)) -> None:
    """Vẽ biểu tượng con người (Dashboard tài khoản) vector sắc nét."""
    s = max(12, int(size))
    head_r = max(3, int(s * 0.26))
    pygame.draw.circle(surface, color, (cx, cy - int(s * 0.2)), head_r)
    shoulder_w = int(s * 0.85)
    shoulder_h = int(s * 0.56)
    body_rect = pygame.Rect(cx - shoulder_w // 2, cy + int(s * 0.08), shoulder_w, shoulder_h)
    pygame.draw.arc(surface, color, body_rect, 0, 3.14159, max(3, int(s * 0.22)))
    pygame.draw.ellipse(surface, color, (cx - int(s * 0.36), cy + int(s * 0.14), int(s * 0.72), int(s * 0.34)))


def draw_medal_icon(surface: pygame.Surface, cx: int, cy: int, rank: int = 1) -> None:
    """Vẽ huy chương vàng / bạc / đồng vector."""
    pygame.draw.polygon(surface, (180, 35, 45), [(cx - 6, cy - 11), (cx - 2, cy - 2), (cx - 7, cy + 2)])
    pygame.draw.polygon(surface, (45, 90, 165), [(cx + 6, cy - 11), (cx + 2, cy - 2), (cx + 7, cy + 2)])
    if rank == 1:
        bg, edge = (255, 210, 40), (195, 145, 20)
    elif rank == 2:
        bg, edge = (218, 224, 232), (145, 155, 168)
    else:
        bg, edge = (210, 138, 68), (150, 88, 30)
    pygame.draw.circle(surface, bg, (cx, cy + 1), 10)
    pygame.draw.circle(surface, edge, (cx, cy + 1), 10, 2)

