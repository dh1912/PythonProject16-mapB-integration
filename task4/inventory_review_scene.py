"""Màn hình giả cổ hợp nhất túi đồ manh mối và ôn tập câu sai."""
import os
import pygame
from task5.font_utils import task5_font

EVIDENCE_ASSETS = {
    1: "clue_01_the_thuy_thu.png", 2: "clue_02_long_yeu_nuoc.png",
    3: "clue_03_chanh_cuong_van_tat.png", 4: "clue_04_trong_lenh_xo_viet.png",
    5: "clue_05_cot_moc_108.png", 6: "clue_06_nghi_quyet_tw8.png",
    7: "clue_07_quan_lenh_so_1.png", 8: "clue_08_ban_thao_tuyen_ngon.png",
    9: "clue_09_chi_thi_pha_tan.png", 10: "clue_10_co_quyet_chien_quyet_thang.png",
}

MAP_B_EVIDENCE_ASSETS = {
    1: "clue_01_ban_do_son_tra_1858.png",
    2: "clue_02_hiep_uoc_nham_tuat_1862.png",
    3: "clue_03_thanh_guom_binh_tay.png",
    4: "clue_04_an_trien_patenotre_1884.png",
    5: "clue_05_chieu_can_vuong_1885.png",
    6: "clue_06_ong_nhom_yen_the_1887.png",
    7: "clue_07_hai_ngoai_huyet_thu_1904.png",
    8: "clue_08_quoc_van_giao_khoa_thu_1907.png",
    9: "clue_01_the_thuy_thu.png",
    10: "clue_10_co_nam_binh_phuc_quoc_1917.png",
    11: "clue_11_bang_tang_phan_chau_trinh_1926.png",
    12: "clue_12_bao_thanh_nien_1925.png",
    13: "clue_13_duong_kach_menh_1927.png",
    14: "clue_03_chanh_cuong_van_tat.png",
    15: "clue_15_bieu_ngu_yen_bai_1930.png",
    16: "clue_04_trong_lenh_xo_viet.png",
    17: "clue_17_luan_cuong_chinh_tri_10_1930.png",
    18: "clue_18_bao_tin_tuc_1936.png",
    19: "clue_19_co_do_sao_vang_1940.png",
    20: "clue_05_cot_moc_108.png",
    21: "clue_06_nghi_quyet_tw8.png",
    22: "clue_22_loi_the_vnttgpd_1944.png",
    23: "clue_07_quan_lenh_so_1.png",
    24: "clue_24_bang_do_tu_ve_1945.png",
    25: "clue_08_ban_thao_tuyen_ngon.png",
    26: "clue_26_toan_quoc_khang_chien_1946.png",
    27: "clue_09_chi_thi_pha_tan.png",
    28: "clue_28_mu_nan_dong_khe_1950.png",
    29: "clue_10_co_quyet_chien_quyet_thang.png",
    30: "clue_30_co_giai_phong_dinh_doc_lap_1975.png",
}


def resolve_evidence_filename(clue_id):
    try:
        cid = int(str(clue_id).split(":")[-1])
    except (TypeError, ValueError):
        return None
    if cid >= 80000:
        return MAP_B_EVIDENCE_ASSETS.get(cid - 80000)
    return EVIDENCE_ASSETS.get(cid)

BG=(235,222,191); PAPER=(247,236,207); LIGHT=(255,249,229)
WOOD=(91,58,38); COPPER=(161,105,59); RED=(139,43,39); DARK=(56,43,32); GREEN=(57,103,70)

class InventoryReviewScene:
    def __init__(self, notebook_scene, review_scene, width=1080, height=720, collected_clue_ids=None):
        self.notebook=notebook_scene; self.review=review_scene; self.width=width; self.height=height
        self.tab="inventory"
        self._image_cache = {}
        self.collected_clue_ids = {str(cid) for cid in (collected_clue_ids or ())}
        self.only_collected = False
        self.font=task5_font(16)
        self.bold=task5_font(17,bold=True)
        self.title=task5_font(26,bold=True)
        self.left=pygame.Rect(28,138,440,self.height-166)
        self.right=pygame.Rect(488,138,self.width-516,self.height-166)
        self.list_view=pygame.Rect(self.left.x+14,self.left.y+52,self.left.width-28,self.left.height-66)
        self.inventory_tab=pygame.Rect(38,82,220,36); self.review_tab=pygame.Rect(268,82,220,36)
        self.back_button=pygame.Rect(self.width-210,34,172,38)
        self.filter_button=pygame.Rect(self.left.right-156,self.left.y+10,142,30)
        btn_y=self.right.bottom-52
        self.prev_button=pygame.Rect(self.right.x+20,btn_y,130,38)
        self.next_button=pygame.Rect(self.right.x+230,btn_y,130,38)
        self.bookmark_button=pygame.Rect(self.right.right-190,btn_y,170,38)
        self.save_button=pygame.Rect(self.right.right-390,btn_y,180,38)
        self.map_button=pygame.Rect(self.right.right-200,btn_y,180,38)

    def _wrap(self,value,width,font=None,limit=20):
        font=font or self.font; lines=[]; current=""
        for word in str(value).split():
            candidate=(current+" "+word).strip()
            if current and font.size(candidate)[0]>width: lines.append(current); current=word
            else: current=candidate
        if current: lines.append(current)
        return lines[:limit]

    def _text(self,screen,value,x,y,width,color=DARK,font=None,limit=20):
        font=font or self.font
        for line in self._wrap(value,width,font,limit):
            screen.blit(font.render(line,True,color),(x,y)); y+=font.get_linesize()+3
        return y

    def _panel(self,screen,rect,caption):
        pygame.draw.rect(screen,WOOD,rect.inflate(8,8),border_radius=14); pygame.draw.rect(screen,PAPER,rect,border_radius=12); pygame.draw.rect(screen,COPPER,rect,2,border_radius=12)
        screen.blit(self.bold.render(caption,True,RED),(rect.x+16,rect.y+14))

    def _button(self,screen,rect,label,selected=False,disabled=False):
        fill = (210, 202, 185) if disabled else (GREEN if selected else LIGHT)
        text_color = (130, 125, 118) if disabled else (LIGHT if selected else DARK)
        pygame.draw.rect(screen, fill, rect, border_radius=7)
        pygame.draw.rect(screen, COPPER, rect, 2, border_radius=7)
        image = self.bold.render(label, True, text_color)
        screen.blit(image, image.get_rect(center=rect.center))

    def _clue_key(self, clue):
        if not clue:
            return None
        val = clue.get('ma_manh_moi', clue.get('id'))
        return str(val) if val is not None else None

    def _visible_clues(self):
        clues = list(getattr(self.notebook, 'clues_list', []) or [])
        if not self.only_collected:
            return clues
        return [c for c in clues if self._clue_key(c) in self.collected_clue_ids]

    def _selected_clue_and_index(self, clues):
        if not clues:
            return None, -1
        current = getattr(self.notebook, 'current_clue', None)
        if current in clues:
            return current, clues.index(current)
        return clues[0], 0

    def _select_visible_index(self, index):
        clues = self._visible_clues()
        if not clues:
            self.notebook.current_clue = None
            self.notebook.scroll = 0
            return
        idx = max(0, min(index, len(clues) - 1))
        chosen = clues[idx]
        if chosen in self.notebook.clues_list:
            self.notebook.set_current(self.notebook.clues_list.index(chosen))
        else:
            self.notebook.current_clue = chosen
        top = idx * 70
        if top < self.notebook.scroll:
            self.notebook.scroll = top
        elif top + 62 > self.notebook.scroll + self.list_view.height:
            self.notebook.scroll = top + 62 - self.list_view.height

    def _toggle_bookmark(self, clue):
        key = self._clue_key(clue)
        if key is None:
            return None
        raw_id = clue.get('ma_manh_moi', clue.get('id'))
        if raw_id in self.notebook.bookmarked or key in self.notebook.bookmarked:
            self.notebook.bookmarked.discard(raw_id)
            self.notebook.bookmarked.discard(key)
        else:
            self.notebook.bookmarked.add(raw_id)
        return "bookmark"

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "back"
            if event.key == pygame.K_m:
                return "map"
            if event.key in (pygame.K_TAB, pygame.K_r):
                self.tab = "review" if self.tab == "inventory" else "inventory"
                return None
            if self.tab == "inventory":
                clues = self._visible_clues()
                _, idx = self._selected_clue_and_index(clues)
                if event.key in (pygame.K_UP, pygame.K_LEFT) and idx > 0:
                    self._select_visible_index(idx - 1)
                elif event.key in (pygame.K_DOWN, pygame.K_RIGHT) and 0 <= idx < len(clues) - 1:
                    self._select_visible_index(idx + 1)
                elif event.key == pygame.K_b and clues:
                    return self._toggle_bookmark(clues[idx])
                return None
            result = self.review.handle_event(event)
            return "map" if result in ("map", "back") else None
        if event.type == pygame.MOUSEWHEEL:
            if self.tab == "inventory":
                clues = self._visible_clues()
                max_scroll = max(0, len(clues) * 70 - self.list_view.height)
                self.notebook.scroll = max(0, min(self.notebook.scroll - event.y * 48, max_scroll))
            else:
                questions = self.review.get_active_questions()
                max_scroll = max(0, len(questions) * 72 - self.list_view.height)
                self.review.list_scroll = max(0, min(self.review.list_scroll - event.y * 48, max_scroll))
            return None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button.collidepoint(event.pos):
                return "map"
            if self.inventory_tab.collidepoint(event.pos):
                self.tab = "inventory"
                return None
            if self.review_tab.collidepoint(event.pos):
                self.tab = "review"
                return None
            if self.tab == "inventory":
                if self.filter_button.collidepoint(event.pos):
                    self.only_collected = not self.only_collected
                    self.notebook.scroll = 0
                    self._select_visible_index(0)
                    return None
                clues = self._visible_clues()
                current, idx = self._selected_clue_and_index(clues)
                if self.prev_button.collidepoint(event.pos):
                    if idx > 0:
                        self._select_visible_index(idx - 1)
                    return None
                if self.next_button.collidepoint(event.pos):
                    if 0 <= idx < len(clues) - 1:
                        self._select_visible_index(idx + 1)
                    return None
                if self.bookmark_button.collidepoint(event.pos):
                    return self._toggle_bookmark(current)
                if self.list_view.collidepoint(event.pos):
                    clicked = (event.pos[1] - self.list_view.y + self.notebook.scroll) // 70
                    if 0 <= clicked < len(clues):
                        self._select_visible_index(clicked)
                    return None
                return None
            if self.map_button.collidepoint(event.pos):
                return "map"
            if self.save_button.collidepoint(event.pos):
                self.review.feedback_message = "Tiến độ ôn tập đã được ghi nhận."
                return None
            if self.list_view.collidepoint(event.pos):
                questions = self.review.get_active_questions()
                clicked = (event.pos[1] - self.list_view.y + self.review.list_scroll) // 72
                if 0 <= clicked < len(questions):
                    self.review.selected_index = clicked
                return None
        if self.tab == "review":
            result = self.review.handle_event(event)
            return "map" if result in ("map", "back") else None
        return None

    def _draw_header(self,screen):
        header=pygame.Rect(28,18,self.width-56,88); pygame.draw.rect(screen,WOOD,header.inflate(8,8),border_radius=14); pygame.draw.rect(screen,PAPER,header,border_radius=12); pygame.draw.rect(screen,COPPER,header,2,border_radius=12)
        screen.blit(self.title.render("TÚI ĐỒ & ÔN TẬP CÂU SAI",True,RED),(48,32)); self._button(screen,self.inventory_tab,"TÚI ĐỒ MANH MỐI",self.tab=="inventory"); self._button(screen,self.review_tab,"ÔN TẬP CÂU SAI",self.tab=="review"); self._button(screen,self.back_button,"QUAY LẠI BẢN ĐỒ")

    def _load_evidence_image(self, clue_id):
        image_name = resolve_evidence_filename(clue_id)
        if not image_name:
            return None
        if image_name in self._image_cache:
            return self._image_cache[image_name]
        path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'assets', 'evidence', image_name))
        image = None
        if os.path.isfile(path):
            try:
                image = pygame.image.load(path)
            except (pygame.error, OSError):
                image = None
        self._image_cache[image_name] = image
        return image

    def _draw_inventory(self, screen):
        clues = self._visible_clues()
        current, selected = self._selected_clue_and_index(clues)
        panel_title = f"TÚI ĐỒ ({len(clues)})" if not self.only_collected else f"ĐÃ THU THẬP ({len(clues)})"
        self._panel(screen, self.left, panel_title)
        self._panel(screen, self.right, "CHI TIẾT MANH MỐI & NGUỒN SỬ LIỆU")
        self._button(screen, self.filter_button, "ĐÃ NHẶT" if self.only_collected else "TẤT CẢ", selected=self.only_collected)
        old = screen.get_clip()
        screen.set_clip(self.list_view)
        if not clues:
            msg = "Chưa thu thập manh mối nào. Hãy điều tra địa điểm trên bản đồ!" if self.only_collected else "Chưa có dữ liệu manh mối."
            self._text(screen, msg, self.list_view.x + 8, self.list_view.y + 18, self.list_view.width - 16, DARK, self.font, 3)
        for index, clue in enumerate(clues):
            rect = pygame.Rect(self.list_view.x, self.list_view.y + index * 70 - self.notebook.scroll, self.list_view.width, 62)
            if rect.bottom < self.list_view.top or rect.top > self.list_view.bottom:
                continue
            pygame.draw.rect(screen, (231, 211, 171) if index == selected else LIGHT, rect, border_radius=7)
            pygame.draw.rect(screen, COPPER, rect, 1, border_radius=7)
            clue_id = clue.get('ma_manh_moi', clue.get('id'))
            image = self._load_evidence_image(clue_id)
            text_left = rect.x + 12
            if image is not None:
                thumb = pygame.transform.smoothscale(image, (104, 48))
                screen.blit(thumb, thumb.get_rect(midleft=(rect.x + 8, rect.centery)))
                text_left = rect.x + 122
            is_marked = clue_id in self.notebook.bookmarked or str(clue_id) in self.notebook.bookmarked
            # Dùng text ASCII thuần: SysFont hiện tại thiếu glyph trang trí nên vẽ ô vuông.
            prefix = "[*] " if is_marked else ("[x] " if self._clue_key(clue) in self.collected_clue_ids else "")
            self._text(screen, f"{index + 1}. {prefix}{clue.get('tieu_de_manh_moi', 'Mảnh ghép')}", text_left, rect.y + 20, max(120, rect.right - text_left - 10), RED if index == selected else DARK, self.bold, 1)
        screen.set_clip(old)
        if current is None:
            self._button(screen, self.prev_button, "< TRUOC", disabled=True)
            self._button(screen, self.next_button, "TIEP THEO >", disabled=True)
            self._button(screen, self.bookmark_button, "[*] DANH DAU", disabled=True)
            return
        clue_id = current.get('ma_manh_moi', current.get('id', ''))
        image = self._load_evidence_image(clue_id)
        text_width = self.right.width - 40
        img_bottom = self.right.y + 52
        if image is not None:
            max_w = min(300, max(200, self.right.width // 2 - 20))
            scale = min(max_w / image.get_width(), 190 / image.get_height(), 1.0)
            if scale < 1:
                image = pygame.transform.smoothscale(image, (round(image.get_width() * scale), round(image.get_height() * scale)))
            img_rect = image.get_rect(topright=(self.right.right - 22, self.right.y + 52))
            pygame.draw.rect(screen, COPPER, img_rect.inflate(6, 6), 2, border_radius=6)
            screen.blit(image, img_rect)
            img_bottom = img_rect.bottom + 12
            meta_width = max(200, img_rect.left - self.right.x - 36)
        else:
            meta_width = text_width
        is_collected = self._clue_key(current) in self.collected_clue_ids
        is_marked = clue_id in self.notebook.bookmarked or str(clue_id) in self.notebook.bookmarked
        y = self.right.y + 52
        y = self._text(screen, current.get('tieu_de_manh_moi', 'Mảnh ghép'), self.right.x + 22, y, meta_width, RED, self.title, 3) + 6
        y = self._text(screen, f"Sự kiện: {current.get('ten_su_kien') or 'N/A'}", self.right.x + 22, y, meta_width, GREEN, self.bold, 2)
        y = self._text(screen, f"Năm: {current.get('nam_dien_ra') or 'N/A'} | Địa điểm: {current.get('ten_dia_diem') or 'N/A'}", self.right.x + 22, y, meta_width, DARK, self.font, 2)
        badge = f"Trạng thái: {'Đã thu thập' if is_collected else 'Tài liệu tham khảo'}{'  |  [*] Đã đánh dấu' if is_marked else ''}"
        y = self._text(screen, badge, self.right.x + 22, y, meta_width, GREEN if is_collected else COPPER, self.bold, 2)
        detail_y = max(y + 8, img_bottom)
        detail_box = pygame.Rect(self.right.x + 22, detail_y, text_width, max(40, self.prev_button.top - detail_y - 10))
        old_clip = screen.get_clip()
        screen.set_clip(detail_box)
        self._text(screen, current.get('noi_dung_chi_tiet') or '(Không có nội dung chi tiết)', detail_box.x, detail_box.y, detail_box.width, DARK, self.font, 6)
        screen.set_clip(old_clip)
        self._button(screen, self.prev_button, "< TRUOC", disabled=(selected <= 0))
        page = self.bold.render(f"{selected + 1}/{len(clues)}", True, DARK)
        screen.blit(page, page.get_rect(center=(self.prev_button.right + (self.next_button.left - self.prev_button.right) // 2, self.prev_button.centery)))
        self._button(screen, self.next_button, "TIEP THEO >", disabled=(selected >= len(clues) - 1))
        self._button(screen, self.bookmark_button, "[*] BO DANH DAU" if is_marked else "[*] DANH DAU", selected=is_marked)

    def _draw_review(self, screen):
        self._panel(screen,self.left,"DANH SÁCH CÂU SAI"); self._panel(screen,self.right,"HỌC ÔN TẬP CÂU SAI"); questions=self.review.get_active_questions(); selected=max(0,min(self.review.selected_index,len(questions)-1)) if questions else 0
        for index,question in enumerate(questions):
            rect=pygame.Rect(48,195+index*72-self.review.list_scroll,400,62); pygame.draw.rect(screen,(231,211,171) if index==selected else LIGHT,rect,border_radius=7); pygame.draw.rect(screen,COPPER,rect,1,border_radius=7); self._text(screen,question.location_name,60,rect.y+8,370,DARK,self.bold,2); self._text(screen,question.status.value,60,rect.y+38,370,GREEN if question.status.value=="MASTERED" else RED,self.font,1)
        if questions:
            question=questions[selected]; self._text(screen,f"Câu hỏi: {question.question}",515,195,500,RED,self.bold,4); self._text(screen,"ĐÁP ÁN ĐÚNG",515,300,500,GREEN,self.bold,1); correct=question.options[question.correct_index] if question.options else "Chưa có dữ liệu"; self._text(screen,correct,515,330,500,DARK,self.font,3); self._text(screen,"GIẢI THÍCH",515,395,500,GREEN,self.bold,1); self._text(screen,question.explanation or "Đọc lại nguồn sử liệu.",515,425,500,DARK,self.font,6)
        else: self._text(screen,"Chưa có câu sai cần ôn tập.",515,220,500,DARK,self.font,3)
        self._button(screen,self.save_button,"LƯU TIẾN ĐỘ"); self._button(screen,self.map_button,"QUAY LẠI BẢN ĐỒ")

    def draw(self,screen):
        screen.fill(BG); self._draw_header(screen); self._draw_inventory(screen) if self.tab=="inventory" else self._draw_review(screen)
