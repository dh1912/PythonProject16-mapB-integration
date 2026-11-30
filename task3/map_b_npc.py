import math
import pygame
RED=(139,43,39)
GOLD=(184,128,48)

EVENT_PIXEL_COORDS = {
    1:  (406, 431),  # 1858 - Bán đảo Sơn Trà (Đà Nẵng)
    2:  (315, 726),  # 1862 - Hiệp ước Nhâm Tuất (Gia Định - Sài Gòn)
    3:  (302, 742),  # 1864 - Khởi nghĩa Trương Định (Gò Công)
    4:  (374, 412),  # 1884 - Hiệp ước Patenôtre (Kinh thành Huế)
    5:  (358, 396),  # 1885 - Chiếu Cần Vương (Tân Sở - Quảng Trị)
    6:  (276, 118),  # 1887 - Khởi nghĩa Yên Thế (Bắc Giang)
    7:  (398, 456),  # 1904 - Hội Duy Tân / Đông Du (Quảng Nam)
    8:  (249, 145),  # 1907 - Đông Kinh Nghĩa Thục (Hà Nội)
    9:  (318, 722),  # 1911 - Bến Nhà Rồng ra đi tìm đường cứu nước (Sài Gòn)
    10: (252, 104),  # 1917 - Khởi nghĩa Thái Nguyên (Thái Nguyên)
    11: (320, 728),  # 1926 - Phong trào để tang Phan Châu Trinh (Sài Gòn - Chợ Lớn)
    12: (646, 14),   # 1925 - Hội VN Cách mạng Thanh niên (Quảng Châu)
    13: (646, 14),   # 1927 - Tác phẩm Đường Kách mệnh (Quảng Châu)
    14: (728, 56),   # 02/1930 - Thành lập Đảng CSVN (Hương Cảng)
    15: (192, 82),   # 02/1930 - Khởi nghĩa Yên Bái (Yên Bái)
    16: (242, 261),  # 09/1930 - Xô viết Nghệ - Tĩnh (Vinh - Bến Thủy)
    17: (728, 56),   # 10/1930 - Hội nghị TW 1 thông qua Luận cương (Hương Cảng)
    18: (245, 149),  # 1936-1939 - Phong trào Dân chủ (Khu Đấu Xảo - Hà Nội)
    19: (310, 732),  # 1940 - Khởi nghĩa Bắc Sơn & Nam Kỳ (Sài Gòn)
    20: (265, 24),   # 01/1941 - Bác Hồ về nước tại Pác Bó (Cao Bằng)
    21: (265, 24),   # 05/1941 - Hội nghị TW 8 & Mặt trận Việt Minh (Pác Bó)
    22: (268, 42),   # 12/1944 - Thành lập Đội VNTTGPQ (Cao Bằng)
    23: (230, 75),   # 16/08/1945 - Quốc dân Đại hội Tân Trào (Tuyên Quang)
    24: (249, 145),  # 19/08/1945 - Khởi nghĩa giành chính quyền tại Hà Nội
    25: (249, 145),  # 02/09/1945 - Tuyên ngôn Độc lập (Quảng trường Ba Đình)
    26: (253, 152),  # 19/12/1946 - Lời kêu gọi Toàn quốc kháng chiến (Hà Nội)
    27: (268, 72),   # Thu-Đông 1947 - Chiến thắng Việt Bắc (Căn cứ Việt Bắc)
    28: (282, 46),   # Thu-Đông 1950 - Chiến dịch Biên Giới (Đông Khê - Cao Bằng)
    29: (114, 84),   # 07/05/1954 - Chiến thắng Điện Biên Phủ
    30: (312, 716),  # 30/04/1975 - Chiến dịch Hồ Chí Minh (Dinh Độc Lập)
}

EVENT_OFFSET = {
    8:  (-7, -7),
    9:  (6,  -5),
    11: (9,  4),
    12: (-7, 0),
    13: (7,  4),
    14: (-7, -4),
    17: (7,  5),
    18: (7,  -5),
    19: (-7, 6),
    20: (-7, -3),
    21: (7,  3),
    24: (-6, 5),
    25: (6,  6),
    26: (0,  11),
    30: (0,  -8),
}

class MapExplorerNPC:
    """Nhân vật nhà sử học / chiến sĩ di chuyển mượt mà giữa các mốc lịch sử."""

    def __init__(self, x, y, speed=250.0):
        self.x = float(x)
        self.y = float(y)
        self.target_x = float(x)
        self.target_y = float(y)
        self.speed = speed
        self.is_moving = False
        self.facing_right = True
        self.anim_timer = 0.0
        self.current_location = None

    def set_position(self, x, y, location=None):
        self.x = float(x)
        self.y = float(y)
        self.target_x = float(x)
        self.target_y = float(y)
        self.is_moving = False
        if location is not None:
            self.current_location = location

    def move_to(self, tx, ty, location=None):
        self.target_x = float(tx)
        self.target_y = float(ty)
        self.current_location = location

        dx = self.target_x - self.x
        dy = self.target_y - self.y
        if math.hypot(dx, dy) <= 2.0:
            self.x = self.target_x
            self.y = self.target_y
            self.is_moving = False
            return

        if abs(dx) > 0.5:
            self.facing_right = dx > 0
        self.is_moving = True

    def update(self, dt):
        if dt <= 0:
            dt = 1.0 / 60.0

        if not self.is_moving:
            self.anim_timer += dt * 3.0
            return

        self.anim_timer += dt * 15.0
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.hypot(dx, dy)
        step = self.speed * dt

        if dist <= step:
            self.x = self.target_x
            self.y = self.target_y
            self.is_moving = False
        else:
            self.x += (dx / dist) * step
            self.y += (dy / dist) * step

    def _draw_dashed_path(self, screen, start, end, dash_len=7, gap_len=5):
        x1, y1 = start
        x2, y2 = end
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist == 0:
            return
        dx, dy = (x2 - x1) / dist, (y2 - y1) / dist
        pos = 0.0
        while pos < dist:
            sx = int(x1 + dx * pos)
            sy = int(y1 + dy * pos)
            ex = int(x1 + dx * min(pos + dash_len, dist))
            ey = int(y1 + dy * min(pos + dash_len, dist))
            pygame.draw.line(screen, RED, (sx, sy), (ex, ey), 2)
            pos += dash_len + gap_len

    def draw(self, screen):
        ix, iy = int(self.x), int(self.y)
        direction = 1 if self.facing_right else -1

        bob = int(abs(math.sin(self.anim_timer)) * (3.5 if self.is_moving else 1.2))
        swing = int(math.sin(self.anim_timer) * 5) if self.is_moving else 0

        # 1. Đường dẫn nét đứt từ vị trí hiện tại tới điểm đích
        if self.is_moving:
            self._draw_dashed_path(screen, (ix, iy), (int(self.target_x), int(self.target_y)))

        # 2. Bóng đổ dưới chân
        shadow = pygame.Surface((22, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (40, 35, 30, 120), (0, 0, 22, 8))
        screen.blit(shadow, (ix - 11, iy - 4))

        # 3. Hai chân chuyển động
        pygame.draw.line(screen, (40, 50, 35), (ix - 3, iy - 10 - bob), (ix - 3 + swing, iy - 1), 3)
        pygame.draw.line(screen, (40, 50, 35), (ix + 3, iy - 10 - bob), (ix + 3 - swing, iy - 1), 3)

        # 4. Ba lô hành quân sau lưng
        backpack_x = ix - 8 * direction - 3
        pygame.draw.rect(screen, (130, 85, 45), (backpack_x, iy - 23 - bob, 7, 11), border_radius=2)

        # 5. Thân áo chiến sĩ / nhà thám hiểm
        pygame.draw.rect(screen, (62, 102, 58), (ix - 7, iy - 24 - bob, 14, 15), border_radius=4)

        # 6. Đầu & mắt nhìn theo hướng chạy
        head_y = iy - 31 - bob
        pygame.draw.circle(screen, (245, 206, 170), (ix, head_y), 7)
        pygame.draw.circle(screen, (30, 30, 30), (ix + 3 * direction, head_y - 1), 2)

        # 7. Mũ cối sao vàng
        pygame.draw.ellipse(screen, (82, 114, 66), (ix - 10, head_y - 7, 20, 5))
        pygame.draw.arc(screen, (82, 114, 66), (ix - 7, head_y - 11, 14, 10), 0, math.pi, 4)
        pygame.draw.circle(screen, GOLD, (ix + 2 * direction, head_y - 7), 2)
