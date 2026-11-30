"""Read-only B atlas; quest/progress IDs remain owned by the original A map."""
import os
import pygame
from task3.map_b_catalog import CATALOG
from task3.map_b_npc import EVENT_PIXEL_COORDS, EVENT_OFFSET, MapExplorerNPC


def build_markers():
    locations = {r['ma_dia_diem']: r for r in CATALOG['locations']}
    result = []
    for event in sorted(CATALOG['events'], key=lambda r: (r['nam_dien_ra'], r['ma_su_kien'])):
        loc = locations[event['ma_dia_diem']]
        eid = event['ma_su_kien']
        result.append(dict(event, location_name=loc['ten_dia_diem'],
                           source_xy=EVENT_PIXEL_COORDS.get(eid, (loc['toa_do_x'], loc['toa_do_y']))))
    return result


class HistoryAtlas:
    MAP = pygame.Rect(24, 104, 690, 560)
    INFO = pygame.Rect(730, 104, 526, 560)
    BACK = pygame.Rect(24, 674, 210, 34)
    PREV = pygame.Rect(748, 608, 115, 38)
    NEXT = pygame.Rect(1122, 608, 115, 38)
    SLIDER = pygame.Rect(285, 674, 425, 34)

    def __init__(self):
        self.events = build_markers()
        self.index = 0
        self.font = pygame.font.SysFont('segoeui,arial', 17)
        self.bold = pygame.font.SysFont('segoeui,arial', 19, bold=True)
        self.year = 1858
        self.dragging = False
        raw = pygame.image.load(os.path.join(os.path.dirname(__file__), '..', 'bando_b.jpg'))
        w,h = raw.get_size()
        if (w,h) != (997,886):
            raise ValueError('Unexpected B map dimensions')
        scale = min((self.MAP.w-20)/w, (self.MAP.h-20)/h)
        size = (round(w*scale), round(h*scale))
        self.image = pygame.transform.smoothscale(raw, size)
        self.image_rect = self.image.get_rect(center=self.MAP.center)
        self.scale = scale
        self.points = []
        for event in self.events:
            x,y = event['source_xy']; dx,dy = EVENT_OFFSET.get(event['ma_su_kien'], (0,0))
            self.points.append((round(self.image_rect.x+x*scale+dx), round(self.image_rect.y+y*scale+dy)))
        self.npc = MapExplorerNPC(*self.points[0])

    def select(self, index):
        self.index = max(0,min(len(self.events)-1,index))
        self.year = self.events[self.index]['nam_dien_ra']
        self.npc.move_to(*self.points[self.index])

    def select_year(self, x):
        ratio=max(0,min(1,(x-self.SLIDER.left)/self.SLIDER.width))
        year=round(1858+ratio*117)
        self.select(min(range(len(self.events)),key=lambda i: abs(self.events[i]['nam_dien_ra']-year)))
        self.year=year

    def handle_event(self,event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE,pygame.K_m): return 'back'
            if event.key == pygame.K_LEFT: self.select(self.index-1)
            if event.key == pygame.K_RIGHT: self.select(self.index+1)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.BACK.collidepoint(event.pos): return 'back'
            if self.PREV.collidepoint(event.pos): self.select(self.index-1); return
            if self.NEXT.collidepoint(event.pos): self.select(self.index+1); return
            if self.SLIDER.collidepoint(event.pos): self.dragging=True; self.select_year(event.pos[0]); return
            x,y=event.pos
            hits=[i for i,p in enumerate(self.points) if (p[0]-x)**2+(p[1]-y)**2 <= 12**2]
            if hits:
                hits.sort(key=lambda i: (self.points[i][0]-x)**2+(self.points[i][1]-y)**2)
                self.select(hits[(hits.index(self.index)+1)%len(hits)] if self.index in hits and len(hits)>1 else hits[0])
        elif event.type == pygame.MOUSEMOTION and self.dragging: self.select_year(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP: self.dragging=False

    def text(self,screen,text,x,y,font=None,color=(56,43,32)):
        screen.blit((font or self.font).render(str(text),True,color),(x,y))

    def wrap(self,text,width,font=None):
        font=font or self.font; lines=[]; line=''
        for word in str(text or '').split():
            trial=(line+' '+word).strip()
            if line and font.size(trial)[0]>width: lines.append(line);line=word
            else: line=trial
        if line: lines.append(line)
        return lines

    def button(self,screen,rect,label):
        pygame.draw.rect(screen,(91,58,38),rect,border_radius=6)
        image=self.font.render(label,True,(255,249,229));screen.blit(image,image.get_rect(center=rect.center))

    def draw(self,screen,dt=1/60):
        screen.fill((235,222,191))
        self.text(screen,'BẢN ĐỒ LỊCH SỬ • 1858–1975',24,20,self.bold)
        self.text(screen,'19 địa điểm • 30 sự kiện | Tra cứu độc lập, không cộng điểm hoặc mở khóa nhiệm vụ',24,57)
        pygame.draw.rect(screen,(188,193,170),self.MAP,border_radius=10)
        pygame.draw.rect(screen,(247,236,207),self.INFO,border_radius=10)
        screen.blit(self.image,self.image_rect)
        old=screen.get_clip();screen.set_clip(self.MAP)
        for i,(x,y) in enumerate(self.points):
            color=(184,128,48) if self.events[i]['nam_dien_ra']<=self.year else (135,135,135)
            pygame.draw.circle(screen,color,(x,y),7 if i==self.index else 5)
            pygame.draw.circle(screen,(255,249,229),(x,y),7 if i==self.index else 5,1)
        pygame.draw.circle(screen,(76,91,112),self.points[self.index],12,2)
        self.npc.update(min(max(dt,0),0.1));self.npc.draw(screen);screen.set_clip(old)
        e=self.events[self.index];y=120
        self.text(screen,f'{self.index+1}/30  •  Sự kiện #{e["ma_su_kien"]}',748,y,self.bold);y+=32
        for line in self.wrap(e['ten_su_kien'],490,self.bold): self.text(screen,line,748,y,self.bold);y+=24
        for line in self.wrap(e['location_name']+' | '+str(e['ngay_thang_chi_tiet']),490): self.text(screen,line,748,y);y+=21
        y+=10
        for line in self.wrap(e['tom_tat_dien_bien'],490):
            if y>476:break
            self.text(screen,line,748,y);y+=21
        y=max(y+10,490)
        for line in self.wrap('Nguồn: '+e['nguon_trich_dan'],490)[:4]: self.text(screen,line,748,y);y+=19
        self.button(screen,self.BACK,'← Nhiệm vụ (Esc)');self.button(screen,self.PREV,'← Trước');self.button(screen,self.NEXT,'Sau →')
        pygame.draw.line(screen,(161,105,59),(self.SLIDER.left,self.SLIDER.centery),(self.SLIDER.right,self.SLIDER.centery),5)
        x=round(self.SLIDER.left+(self.year-1858)/117*self.SLIDER.width)
        pygame.draw.circle(screen,(139,43,39),(x,self.SLIDER.centery),8)
        self.text(screen,str(self.year),730,681,self.bold)
