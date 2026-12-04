"""Trang Dashboard Tài Khoản người chơi (Điểm, Hạng, Tiến độ & Nút Ôn tập)."""
import pygame
from task5.font_utils import task5_font
from task5.scoring_system import ScoringEngine


class ProfileScene:
    """Màn hình thông tin tài khoản & hạng học giả theo điểm số."""

    RANK_STEPS = (
        ("D", 0, 100, "Tập sự Lịch sử"),
        ("C", 100, 300, "Người Tìm kiếm Tư liệu"),
        ("B", 300, 600, "Học giả Sử học"),
        ("A", 600, 1000, "Nhà Nghiên cứu Lịch sử"),
        ("S", 1000, None, "Bậc Thầy Sử Học Việt Nam"),
    )

    def __init__(self):
        self.title_font = task5_font(28, bold=True)
        self.section_font = task5_font(21, bold=True)
        self.font = task5_font(18)
        self.bold_font = task5_font(18, bold=True)
        self.small_font = task5_font(15)
        self.rank_big_font = task5_font(54, bold=True)

        self.player_name = "Người chơi"
        self.username = ""
        self.role = "Học giả"
        self.score = 0
        self.streak = 0
        self.completed_count = 0
        self.total_locations = 30
        self.wrong_count = 0

        self.back_button = pygame.Rect(1040, 40, 160, 44)
        self.review_button = pygame.Rect(680, 470, 500, 74)

    def update_data(
        self,
        user=None,
        score=0,
        streak=0,
        completed_count=0,
        total_locations=30,
        wrong_count=0,
    ):
        user = user or {}
        self.player_name = user.get("ho_va_ten") or user.get("ten_dang_nhap") or "Khách tham quan"
        self.username = user.get("ten_dang_nhap") or "guest"
        raw_role = str(user.get("vai_tro") or "nguoi_choi").lower()
        self.role = "Giáo viên" if "giao" in raw_role or "admin" in raw_role else "Học giả Lịch sử"
        self.score = max(0, int(score or 0))
        self.streak = max(0, int(streak or 0))
        self.completed_count = max(0, int(completed_count or 0))
        self.total_locations = max(1, int(total_locations or 30))
        self.wrong_count = max(0, int(wrong_count or 0))

    def _rank_progress(self, score: int):
        engine = ScoringEngine(score)
        rank = engine.calculate_rank(score)
        title = engine.TITLES[rank]
        for code, low, high, _ in self.RANK_STEPS:
            if code == rank:
                if high is None:
                    return rank, title, 1.0, "Đã đạt hạng cao nhất!"
                ratio = max(0.0, min(1.0, (score - low) / max(1, high - low)))
                need = max(0, high - score)
                next_code = next(c for c, l, _, _ in self.RANK_STEPS if l == high)
                return rank, title, ratio, f"Còn {need} điểm nữa để lên Hạng {next_code}"
        return rank, title, 0.0, ""

    def draw(self, screen):
        from scenes.base_scene import draw_flame_icon, draw_user_icon

        width, height = screen.get_size()
        screen.fill((245, 239, 220))
        mouse = pygame.mouse.get_pos()

        # Header
        header = pygame.Rect(60, 24, width - 120, 80)
        pygame.draw.rect(screen, (83, 55, 38), header, border_radius=12)
        pygame.draw.rect(screen, (205, 145, 30), header, 2, border_radius=12)
        pygame.draw.circle(screen, (247, 236, 207), (header.left + 44, header.centery), 24)
        draw_user_icon(screen, header.left + 44, header.centery, size=24, color=(57, 103, 70))

        screen.blit(self.title_font.render("HỒ SƠ TÀI KHOẢN HỌC GIẢ", True, (255, 255, 255)), (header.left + 82, header.top + 14))
        screen.blit(self.small_font.render("Bảng tổng quan điểm số, thứ hạng và ôn tập kiến thức cá nhân", True, (235, 211, 157)), (header.left + 82, header.top + 50))

        self.back_button = pygame.Rect(header.right - 172, header.top + 18, 152, 44)
        back_col = (195, 50, 58) if self.back_button.collidepoint(mouse) else (175, 35, 45)
        pygame.draw.rect(screen, back_col, self.back_button, border_radius=8)
        b_txt = self.bold_font.render("Quay lại", True, (255, 255, 255))
        screen.blit(b_txt, b_txt.get_rect(center=self.back_button.center))

        # Cột trái: Thông tin người chơi & Bảng quy đổi hạng
        left_card = pygame.Rect(60, 126, 560, height - 180)
        pygame.draw.rect(screen, (255, 252, 245), left_card, border_radius=12)
        pygame.draw.rect(screen, (205, 185, 145), left_card, 2, border_radius=12)

        screen.blit(self.section_font.render("THÔNG TIN NGƯỜI CHƠI", True, (180, 35, 45)), (left_card.left + 26, left_card.top + 22))
        pygame.draw.line(screen, (225, 215, 195), (left_card.left + 24, left_card.top + 56), (left_card.right - 24, left_card.top + 56), 1)

        info_rows = [
            ("Họ và tên:", self.player_name, (45, 40, 35)),
            ("Tên đăng nhập:", f"@{self.username}", (50, 95, 150)),
            ("Vai trò:", self.role, (45, 125, 80)),
            ("Tiến độ khám phá:", f"{self.completed_count} / {self.total_locations} sự kiện", (45, 40, 35)),
        ]
        iy = left_card.top + 74
        for label, val, col in info_rows:
            screen.blit(self.font.render(label, True, (115, 108, 98)), (left_card.left + 28, iy))
            screen.blit(self.bold_font.render(val, True, col), (left_card.left + 215, iy))
            iy += 38

        # Chuỗi trả lời đúng với icon đốm lửa
        screen.blit(self.font.render("Chuỗi trả lời đúng:", True, (115, 108, 98)), (left_card.left + 28, iy))
        draw_flame_icon(screen, left_card.left + 226, iy + 11, size=20, active=self.streak > 0)
        st_col = (195, 65, 18) if self.streak > 0 else (110, 105, 98)
        screen.blit(self.bold_font.render(f"x{self.streak}", True, st_col), (left_card.left + 245, iy))

        # Bảng quy đổi hạng theo điểm
        iy += 58
        screen.blit(self.section_font.render("HỆ THỐNG XẾP HẠNG THEO ĐIỂM", True, (180, 35, 45)), (left_card.left + 26, iy))
        iy += 36
        rank_now, title_now, ratio, next_msg = self._rank_progress(self.score)
        for code, low, high, rtitle in self.RANK_STEPS:
            active_r = code == rank_now
            r_rect = pygame.Rect(left_card.left + 26, iy, left_card.width - 52, 38)
            pygame.draw.rect(screen, (255, 244, 214) if active_r else (248, 244, 232), r_rect, border_radius=7)
            pygame.draw.rect(screen, (205, 145, 30) if active_r else (225, 215, 195), r_rect, 2 if active_r else 1, border_radius=7)
            range_txt = f"{low}+ đ" if high is None else f"{low} – {high - 1} đ"
            screen.blit(self.bold_font.render(f"Hạng {code}", True, (180, 35, 45) if active_r else (75, 70, 65)), (r_rect.left + 14, r_rect.top + 7))
            screen.blit(self.small_font.render(rtitle, True, (45, 40, 35)), (r_rect.left + 115, r_rect.top + 9))
            rg_surf = self.small_font.render(range_txt, True, (45, 125, 80) if active_r else (110, 105, 95))
            screen.blit(rg_surf, (r_rect.right - rg_surf.get_width() - 14, r_rect.top + 9))
            iy += 44

        # Cột phải: Thẻ Điểm & Hạng hiện tại + Textbox nút Ôn Tập
        right_card = pygame.Rect(646, 126, width - 706, height - 180)
        pygame.draw.rect(screen, (255, 252, 245), right_card, border_radius=12)
        pygame.draw.rect(screen, (205, 185, 145), right_card, 2, border_radius=12)

        screen.blit(self.section_font.render("THÀNH TÍCH & HẠNG HIỆN TẠI", True, (180, 35, 45)), (right_card.left + 28, right_card.top + 22))
        pygame.draw.line(screen, (225, 215, 195), (right_card.left + 24, right_card.top + 56), (right_card.right - 24, right_card.top + 56), 1)

        # Huy hiệu hạng lớn
        badge_rect = pygame.Rect(right_card.left + 28, right_card.top + 76, 118, 118)
        pygame.draw.rect(screen, (255, 244, 212), badge_rect, border_radius=16)
        pygame.draw.rect(screen, (205, 145, 30), badge_rect, 3, border_radius=16)
        rk_big = self.rank_big_font.render(rank_now, True, (180, 35, 45))
        screen.blit(rk_big, rk_big.get_rect(center=(badge_rect.centerx, badge_rect.centery - 6)))
        sub_rk = self.small_font.render("HẠNG", True, (130, 95, 30))
        screen.blit(sub_rk, sub_rk.get_rect(center=(badge_rect.centerx, badge_rect.bottom - 18)))

        # Chi tiết điểm & danh hiệu
        screen.blit(self.section_font.render(title_now, True, (45, 40, 35)), (badge_rect.right + 24, badge_rect.top + 10))
        screen.blit(self.title_font.render(f"{self.score} điểm", True, (45, 125, 80)), (badge_rect.right + 24, badge_rect.top + 48))
        screen.blit(self.small_font.render(next_msg, True, (110, 102, 92)), (badge_rect.right + 24, badge_rect.top + 92))

        # Thanh tiến trình lên hạng
        bar_bg = pygame.Rect(right_card.left + 28, badge_rect.bottom + 24, right_card.width - 56, 16)
        pygame.draw.rect(screen, (225, 218, 200), bar_bg, border_radius=8)
        if ratio > 0:
            bar_fill = pygame.Rect(bar_bg.left, bar_bg.top, max(12, int(bar_bg.width * ratio)), bar_bg.height)
            pygame.draw.rect(screen, (45, 125, 80), bar_fill, border_radius=8)

        # Khối Hộp / Textbox "ÔN TẬP" mở trang câu hỏi đã từng sai
        review_box_area = pygame.Rect(right_card.left + 28, bar_bg.bottom + 44, right_card.width - 56, 175)
        pygame.draw.rect(screen, (248, 243, 228), review_box_area, border_radius=12)
        pygame.draw.rect(screen, (205, 185, 145), review_box_area, 1, border_radius=12)

        screen.blit(self.section_font.render("KHU VỰC CỦNG CỐ KIẾN THỨC", True, (50, 95, 150)), (review_box_area.left + 22, review_box_area.top + 18))
        info_rev = f"Hiện có {self.wrong_count} câu hỏi bạn từng trả lời sai cần ôn tập." if self.wrong_count > 0 else "Xem lại lịch sử các câu hỏi đã sai cùng đáp án đúng và giải thích sử liệu."
        screen.blit(self.small_font.render(info_rev, True, (75, 70, 65)), (review_box_area.left + 22, review_box_area.top + 52))

        self.review_button = pygame.Rect(review_box_area.left + 22, review_box_area.top + 90, review_box_area.width - 44, 62)
        rev_hover = self.review_button.collidepoint(mouse)
        rev_bg = (52, 142, 92) if rev_hover else (45, 125, 80)
        pygame.draw.rect(screen, rev_bg, self.review_button, border_radius=10)
        pygame.draw.rect(screen, (212, 160, 23) if rev_hover else (35, 95, 60), self.review_button, 2, border_radius=10)
        rev_label = f"ÔN TẬP CÂU ĐÃ SAI ({self.wrong_count})" if self.wrong_count > 0 else "ÔN TẬP"
        r_txt = self.section_font.render(rev_label, True, (255, 255, 255))
        screen.blit(r_txt, r_txt.get_rect(center=self.review_button.center))

        hint = self.small_font.render("Click hộp [ÔN TẬP] để xem câu đã sai & đáp án đúng  |  [ESC] hoặc [Quay lại] về Bản đồ", True, (110, 102, 92))
        screen.blit(hint, hint.get_rect(center=(width // 2, height - 24)))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "map"
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r):
                return "review"
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button.collidepoint(event.pos):
                return "map"
            if self.review_button.collidepoint(event.pos):
                return "review"
        return None
