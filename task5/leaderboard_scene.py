"""Màn hình Bảng Vàng xếp hạng người chơi từ cao đến thấp."""
import asyncio
import pygame
from .font_utils import task5_font
from .scoring_system import ScoringEngine


class LeaderboardScene:
    def __init__(self, data_service=None):
        self.data_service = data_service
        self.rows = []
        self.pending = None
        self.message = ""
        self.current_player_name = ""
        self.current_player_score = 0
        self.font = task5_font(20)
        self.bold_font = task5_font(20, bold=True)
        self.small_font = task5_font(16)
        self.title_font = task5_font(30, bold=True)
        self.back_button = pygame.Rect(1020, 42, 160, 44)
        self.refresh_button = pygame.Rect(850, 42, 150, 44)

    def _load_local_sqlite(self):
        rows = []
        try:
            from data.sqlite_store import connect
            conn = connect()
            try:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT u.ho_va_ten AS display_name,
                           u.ten_dang_nhap AS username,
                           COALESCE(p.diem_tri_thuc, 0) AS score
                    FROM nguoi_dung u
                    LEFT JOIN tien_do_choi p ON p.ma_nguoi_dung = u.ma_nguoi_dung
                    ORDER BY score DESC, u.ma_nguoi_dung ASC
                    LIMIT 20
                    """
                )
                for r in cur.fetchall():
                    d = dict(r) if not isinstance(r, dict) else r
                    name = d.get("display_name") or d.get("username") or "Người chơi"
                    rows.append({
                        "display_name": name,
                        "username": d.get("username", ""),
                        "score": int(d.get("score") or 0),
                    })
            finally:
                conn.close()
        except Exception:
            pass
        return rows

    def _normalize_rows(self, raw_rows):
        rows = [dict(r) for r in (raw_rows or [])]
        cur_name = (self.current_player_name or "").strip()
        if cur_name:
            found = False
            for r in rows:
                d_name = str(r.get("display_name") or "").strip().lower()
                u_name = str(r.get("username") or "").strip().lower()
                if d_name == cur_name.lower() or (u_name and u_name == cur_name.lower()):
                    r["score"] = max(int(r.get("score") or 0), int(self.current_player_score or 0))
                    found = True
                    break
            if not found:
                rows.append({
                    "display_name": cur_name,
                    "score": int(self.current_player_score or 0),
                })
        rows.sort(key=lambda x: int(x.get("score") or 0), reverse=True)
        return rows

    def refresh(self):
        if getattr(self.data_service, "async_auth_enabled", False):
            if self.pending is None:
                self.message = "Đang tải Bảng Vàng…"
                self.pending = asyncio.create_task(self.data_service.get_leaderboard_async())
            return
        try:
            if self.data_service and hasattr(self.data_service, "get_leaderboard"):
                raw = self.data_service.get_leaderboard()
            else:
                raw = self._load_local_sqlite()
            self.rows = self._normalize_rows(raw)
            self.message = "" if self.rows else "Chưa có dữ liệu người chơi."
        except Exception as exc:
            self.rows = self._normalize_rows(self._load_local_sqlite())
            self.message = "" if self.rows else f"Không tải được Bảng Vàng: {exc}"

    def poll_pending(self):
        if self.pending is not None and self.pending.done():
            task, self.pending = self.pending, None
            try:
                self.rows = self._normalize_rows(task.result())
                self.message = "" if self.rows else "Chưa có dữ liệu người chơi."
            except Exception as exc:
                self.message = f"Không tải được Bảng Vàng: {exc}"

    def draw(self, screen):
        from scenes.base_scene import draw_medal_icon, draw_trophy_icon

        width, height = screen.get_size()
        screen.fill((245, 239, 220))

        # Header
        header = pygame.Rect(60, 24, width - 120, 80)
        pygame.draw.rect(screen, (83, 55, 38), header, border_radius=12)
        pygame.draw.rect(screen, (205, 145, 30), header, 2, border_radius=12)
        draw_trophy_icon(screen, header.left + 44, header.centery, size=32, color=(255, 215, 70))

        title = self.title_font.render("BẢNG VÀNG DANH DỰ HỌC GIẢ", True, (255, 255, 255))
        screen.blit(title, (header.left + 78, header.top + 14))
        sub = self.small_font.render("Xếp hạng người chơi theo Điểm tri thức từ cao đến thấp", True, (235, 211, 157))
        screen.blit(sub, (header.left + 78, header.top + 50))

        # Nút Làm mới & Nút Quay lại (Back)
        self.refresh_button = pygame.Rect(header.right - 335, header.top + 18, 150, 44)
        self.back_button = pygame.Rect(header.right - 172, header.top + 18, 152, 44)
        mouse = pygame.mouse.get_pos()

        ref_col = (218, 165, 50) if self.refresh_button.collidepoint(mouse) else (195, 145, 30)
        pygame.draw.rect(screen, ref_col, self.refresh_button, border_radius=8)
        ref_txt = self.bold_font.render("Làm mới (R)", True, (255, 255, 255))
        screen.blit(ref_txt, ref_txt.get_rect(center=self.refresh_button.center))

        back_col = (195, 50, 58) if self.back_button.collidepoint(mouse) else (175, 35, 45)
        pygame.draw.rect(screen, back_col, self.back_button, border_radius=8)
        back_txt = self.bold_font.render("Quay lại", True, (255, 255, 255))
        screen.blit(back_txt, back_txt.get_rect(center=self.back_button.center))

        # Khung bảng xếp hạng
        panel = pygame.Rect(80, 124, width - 160, height - 176)
        pygame.draw.rect(screen, (255, 252, 245), panel, border_radius=12)
        pygame.draw.rect(screen, (205, 185, 145), panel, 2, border_radius=12)

        # Tiêu đề cột
        col_y = panel.top + 18
        screen.blit(self.bold_font.render("HẠNG", True, (120, 110, 95)), (panel.left + 32, col_y))
        screen.blit(self.bold_font.render("TÊN NGƯỜI CHƠI", True, (120, 110, 95)), (panel.left + 140, col_y))
        screen.blit(self.bold_font.render("DANH HIỆU", True, (120, 110, 95)), (panel.left + 520, col_y))
        screen.blit(self.bold_font.render("ĐIỂM SỐ", True, (120, 110, 95)), (panel.right - 160, col_y))
        pygame.draw.line(screen, (220, 210, 190), (panel.left + 20, col_y + 32), (panel.right - 20, col_y + 32), 2)

        row_y = col_y + 44
        cur_lower = (self.current_player_name or "").strip().lower()
        engine = ScoringEngine()

        for index, row in enumerate(self.rows[:10], 1):
            name = str(row.get("display_name") or "Người chơi")
            score = int(row.get("score") or 0)
            is_me = bool(cur_lower and name.strip().lower() == cur_lower)

            row_rect = pygame.Rect(panel.left + 24, row_y, panel.width - 48, 42)
            if is_me:
                bg_col, bd_col, bd_w = (255, 244, 214), (205, 145, 30), 2
            elif index == 1:
                bg_col, bd_col, bd_w = (255, 249, 232), (225, 190, 110), 1
            else:
                bg_col, bd_col, bd_w = (255, 255, 255), (230, 224, 212), 1

            pygame.draw.rect(screen, bg_col, row_rect, border_radius=8)
            pygame.draw.rect(screen, bd_col, row_rect, bd_w, border_radius=8)

            # Huy chương hoặc thứ hạng
            if index <= 3:
                draw_medal_icon(screen, panel.left + 58, row_rect.centery, rank=index)
            else:
                rk_s = self.bold_font.render(f"#{index}", True, (110, 105, 95))
                screen.blit(rk_s, rk_s.get_rect(center=(panel.left + 58, row_rect.centery)))

            # Tên người chơi
            name_col = (175, 35, 45) if is_me else (45, 40, 35)
            n_surf = self.bold_font.render(name[:28], True, name_col)
            screen.blit(n_surf, (panel.left + 140, row_rect.top + 9))
            if is_me:
                tag = self.small_font.render("[BẠN]", True, (45, 125, 80))
                screen.blit(tag, (panel.left + 148 + n_surf.get_width(), row_rect.top + 11))

            # Danh hiệu theo điểm
            rank_code = engine.calculate_rank(score)
            rank_title = f"Hạng {rank_code} · {engine.TITLES[rank_code]}"
            screen.blit(self.small_font.render(rank_title, True, (90, 82, 72)), (panel.left + 520, row_rect.top + 11))

            # Điểm số
            sc_surf = self.bold_font.render(f"{score} điểm", True, (45, 125, 80))
            screen.blit(sc_surf, (panel.right - 160, row_rect.top + 9))

            row_y += 48

        if self.message:
            label = self.font.render(self.message[:100], True, (120, 110, 95))
            screen.blit(label, label.get_rect(center=(width // 2, panel.bottom - 26)))

        hint = self.small_font.render("Nhấn [R] để làm mới  |  Nhấn [ESC] hoặc click [Quay lại] để về Bản đồ", True, (110, 102, 92))
        screen.blit(hint, hint.get_rect(center=(width // 2, height - 24)))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "map"
            if event.key == pygame.K_r:
                self.refresh()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button.collidepoint(event.pos):
                return "map"
            if self.refresh_button.collidepoint(event.pos):
                self.refresh()
        return None
