"""B event map, retaining A HUD/settings/actions and separate quest addresses."""
import math
import os

import pygame

from scenes.map_scene import MapScene, MAP_CONTENT_RECT, MAP_RECT, BLUE, WHITE, GOLD, GREEN, GRAY
from task3.map_b_npc import EVENT_PIXEL_COORDS, EVENT_OFFSET, MapExplorerNPC
from task3.map_graph import HistoryMapGraph


class MapBGameplayScene(MapScene):
    def __init__(self, locations=None, db_status=''):
        super().__init__(locations=[], db_status=db_status)
        raw = pygame.image.load(os.path.join(os.path.dirname(__file__), '..', 'bando_b.jpg'))
        self.map_source_size = raw.get_size()
        self.scale = min(MAP_CONTENT_RECT.w/raw.get_width(), MAP_CONTENT_RECT.h/raw.get_height())
        self.map_img_w = round(raw.get_width()*self.scale)
        self.map_img_h = round(raw.get_height()*self.scale)
        self.map_img_x = MAP_CONTENT_RECT.centerx-self.map_img_w//2
        self.map_img_y = MAP_CONTENT_RECT.centery-self.map_img_h//2
        self.map_image = pygame.transform.smoothscale(raw, (self.map_img_w, self.map_img_h))
        self.locations = locations or []
        self.selected_year = 1858
        self.timeline_years = (1858, 1885, 1911, 1930, 1945, 1954, 1975)
        self.npc = MapExplorerNPC(self.map_img_x, self.map_img_y)
        self.current_event = None
        self.route = []
        self.hovered = None
        self._mapped_signature = None

    def prepare_markers(self):
        signature = tuple(item.get('event_id') for item in self.locations)
        if signature == self._mapped_signature:
            return
        self._mapped_signature = signature
        self.graph = HistoryMapGraph()
        self.graph.adj.clear()
        self.locations.sort(key=lambda item: (item['start'], item.get('source_event_id', 0)))
        for item in self.locations:
            sid = item.get('source_event_id')
            x, y = EVENT_PIXEL_COORDS.get(sid, (item.get('source_x', 0), item.get('source_y', 0)))
            dx, dy = EVENT_OFFSET.get(sid, (0, 0))
            item['x'] = round(self.map_img_x+x*self.scale+dx)
            item['y'] = round(self.map_img_y+y*self.scale+dy)
            self.graph.adj[item['name']] = []
        # Explicit campaign travel links, not claimed to be historical road geometry.
        for a, b in zip(self.locations, self.locations[1:]):
            weight = max(1.0, math.hypot(a['x']-b['x'], a['y']-b['y']))
            self.graph.add_edge(a['name'], b['name'], weight)
            self.graph.add_edge(b['name'], a['name'], weight)
        if self.locations:
            self.restore_position(None)

    def restore_position(self, quest_id):
        if not self.locations:
            return
        item = next((r for r in self.locations if r['id']==quest_id), self.locations[0])
        self.npc.set_position(item['x'], item['y'])
        self.current_event = item['name']
        self.selected_location = item
        self.route = []

    def select_event(self, item):
        self.selected_location = item
        self.selected_year = item['start']
        self.message = ''
        if self.status(item) == 'locked':
            self.message = 'Sự kiện chưa mở khóa.'
            return False
        if self.npc.is_moving or self.route:
            self.message = 'Đang di chuyển; hãy chờ đến điểm dừng.'
            return False
        path = self.graph.find_path(self.current_event, item['name'])
        by_name = {r['name']: r for r in self.locations}
        if not path or any(self.status(by_name[n])=='locked' for n in path):
            self.message = 'Không có đường đi hợp lệ qua các nhiệm vụ đã mở.'
            return False
        self.route = path[1:]
        return True

    def ready_to_investigate(self):
        self.prepare_markers()
        item = self.selected_location
        if not item or self.status(item)=='locked':
            return False
        if self.current_event != item['name']:
            self.select_event(item)
            return False
        return not self.npc.is_moving and not self.route

    def draw_map_panel(self, screen):
        self.prepare_markers()
        panel = pygame.Rect(MAP_RECT)
        self.draw_panel_frame(screen, panel)
        old = screen.get_clip()
        screen.set_clip(panel)
        screen.blit(self.map_image, (self.map_img_x, self.map_img_y))
        mouse = pygame.mouse.get_pos()
        self.hovered = None
        for item in self.locations:
            color = {'done': GREEN, 'open': GOLD, 'locked': GRAY}[self.status(item)]
            pos = item['x'], item['y']
            pygame.draw.circle(screen, color, pos, 5)
            pygame.draw.circle(screen, WHITE, pos, 5, 1)
            if item is self.selected_location:
                pygame.draw.circle(screen, BLUE, pos, 10, 2)
            if math.hypot(mouse[0]-pos[0], mouse[1]-pos[1]) <= 12:
                self.hovered = item
        self.npc.draw(screen)
        if self.hovered:
            step_no = self.locations.index(self.hovered) + 1 if self.hovered in self.locations else self.hovered['source_event_id']
            label = self.small_font.render(f"{step_no}. {self.hovered['start']} · {self.hovered['display_name']}", True, WHITE)
            rect = label.get_rect(topleft=(panel.x+8, panel.bottom-28))
            pygame.draw.rect(screen, BLUE, rect.inflate(8, 4))
            screen.blit(label, rect)
        screen.set_clip(old)

    def year_from_mouse(self, mouse_x):
        return round(1858+max(0, min(1, (mouse_x-190)/900))*117)

    def draw_timeline(self, screen):
        from scenes.map_scene import TIMELINE_RECT
        self.draw_panel_frame(screen, TIMELINE_RECT)
        self.draw_text(screen, f'DÒNG THỜI GIAN 1858–1975 · {self.selected_year}', 48, 595, self.small_bold)
        pygame.draw.line(screen, GRAY, (190, 640), (1090, 640), 6)
        for year in self.timeline_years:
            x = 190+round((year-1858)/117*900)
            pygame.draw.circle(screen, GOLD, (x, 640), 6)
            self.draw_text(screen, str(year), x-18, 657, self.small_font)
        x = 190+round((max(1858,min(1975,self.selected_year))-1858)/117*900)
        pygame.draw.circle(screen, BLUE, (x, 640), 10, 2)

    def handle_event(self, event):
        self.prepare_markers()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            hud_action = self._hud_action(event.pos)
            if hud_action is not None:
                return hud_action
            if getattr(self, "explore_button", pygame.Rect()).collidepoint(event.pos):
                return 'explore'
            hits = [r for r in self.locations if math.hypot(event.pos[0]-r['x'], event.pos[1]-r['y'])<=14]
            if hits:
                index = hits.index(self.selected_location)+1 if self.selected_location in hits else 0
                self.select_event(hits[index % len(hits)])
                return
            if 190<=event.pos[0]<=1090 and abs(event.pos[1]-640)<=20:
                self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        if self.dragging and event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION):
            self.selected_year = self.year_from_mouse(event.pos[0])
            if self.locations:
                self.selected_location = min(self.locations, key=lambda r: abs(r['start']-self.selected_year))

    def draw(self, screen, dt=1/60):
        self.prepare_markers()
        remaining = max(0.0, dt)
        by_name = {r['name']: r for r in self.locations}
        while remaining > 0:
            if not self.npc.is_moving:
                if not self.route:
                    self.npc.update(remaining)
                    break
                target = by_name[self.route.pop(0)]
                self.npc.move_to(target['x'], target['y'], target['name'])
            distance = math.hypot(self.npc.target_x-self.npc.x, self.npc.target_y-self.npc.y)
            step = min(remaining, distance/self.npc.speed) if distance else remaining
            self.npc.update(step)
            remaining -= step
            if not self.npc.is_moving:
                self.current_event = self.npc.current_location or self.current_event
        super().draw(screen, dt)