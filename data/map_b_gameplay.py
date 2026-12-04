"""Versioned B content. No player tables are rewritten; legacy A stays addressable."""
import json
from pathlib import Path
import sqlite3

BASE = 80000
SPECIAL = {20: 'Pac Bo', 25: 'Ba Dinh', 29: 'Dien Bien Phu', 30: 'Dinh Doc Lap'}

# Nhân chứng & lời thoại chuẩn theo từng sự kiện (tránh lệch niên đại và tránh lộ sự kiện tương lai).
EVENT_NPCS = {
    2: {
        'ten_nhan_vat': 'Người dân Gia Định 1862',
        'loi_thoai': 'Ngày 5/6/1862, triều đình Huế cử Phan Thanh Giản và Lâm Duy Hiệp vào Gia Định ký Hiệp ước Nhâm Tuất, cắt nhượng ba tỉnh miền Đông Nam Kỳ và đảo Côn Lôn cho Pháp.',
    },
    3: {
        'ten_nhan_vat': 'Nghĩa quân Trương Định',
        'loi_thoai': 'Bất chấp lệnh bãi binh của triều đình, Bình Tây Đại nguyên soái Trương Định vẫn ở lại Tân Hòa, Gò Công cùng nhân dân chiến đấu giữ đất cho đến hơi thở cuối cùng.',
    },
    4: {
        'ten_nhan_vat': 'Thị vệ Kinh thành Huế',
        'loi_thoai': 'Ngày 6/6/1884 tại Kinh thành Huế, Hiệp ước Patenôtre được ký kết, chính thức xác lập ách bảo hộ của thực dân Pháp trên toàn lãnh thổ Việt Nam.',
    },
    5: {
        'ten_nhan_vat': 'Thị vệ Kinh thành Huế',
        'loi_thoai': 'Sau trận phản công Kinh thành Huế bất thành đêm 4 rạng 5/7/1885, Thượng thư Tôn Thất Thuyết đã phò vua Hàm Nghi ra Tân Sở (Quảng Trị) hạ Chiếu Cần Vương kêu gọi toàn quốc đánh Pháp.',
    },
    8: {
        'ten_nhan_vat': 'Sĩ phu Đông Kinh Nghĩa Thục',
        'loi_thoai': 'Tháng 3/1907, các sĩ phu Lương Văn Can, Nguyễn Quyền lập trường Đông Kinh Nghĩa Thục tại Hà Nội dạy học miễn phí, truyền bá chữ Quốc ngữ và tư tưởng duy tân cứu nước.',
    },
    9: {
        'ten_nhan_vat': 'Người dân bến cảng Nhà Rồng',
        'loi_thoai': 'Ngày 5/6/1911, tôi tận mắt thấy người thanh niên yêu nước Văn Ba bước lên chiếc tàu buôn Amiral Latouche-Tréville rời bến cảng Nhà Rồng sang phương Tây tìm đường cứu nước.',
    },
    12: {
        'ten_nhan_vat': 'Học viên lớp huấn luyện Quảng Châu',
        'loi_thoai': 'Tháng 6/1925 tại Quảng Châu, đồng chí Nguyễn Ái Quốc sáng lập Hội Việt Nam Cách mạng Thanh niên và cho ra mắt tuần báo Thanh Niên số đầu tiên để truyền bá lý luận cách mạng về nước.',
    },
    13: {
        'ten_nhan_vat': 'Học viên lớp huấn luyện Quảng Châu',
        'loi_thoai': 'Đầu năm 1927, những bài giảng lý luận cách mạng của đồng chí Nguyễn Ái Quốc tại Quảng Châu được tập hợp xuất bản thành cuốn sách Đường Kách mệnh.',
    },
    14: {
        'ten_nhan_vat': 'Cán bộ liên lạc quốc tế',
        'loi_thoai': 'Mùa Xuân 1930 tại Hương Cảng, đồng chí Nguyễn Ái Quốc chủ trì Hội nghị hợp nhất các tổ chức cộng sản, thành lập Đảng Cộng sản Việt Nam và thông qua Chánh cương vắn tắt.',
    },
    17: {
        'ten_nhan_vat': 'Cán bộ liên lạc quốc tế',
        'loi_thoai': 'Tháng 10/1930 tại Hương Cảng, Hội nghị Ban Chấp hành Trung ương lần thứ nhất do đồng chí Trần Phú chủ trì đã thông qua Luận cương chính trị và đổi tên Đảng thành Đảng Cộng sản Đông Dương.',
    },
    19: {
        'ten_nhan_vat': 'Người dân Sài Gòn - Gia Định 1940',
        'loi_thoai': 'Đêm 22 rạng 23/11/1940, Khởi nghĩa Nam Kỳ bùng nổ khắp các tỉnh Nam Bộ. Lần đầu tiên lá cờ đỏ sao vàng năm cánh tung bay rực rỡ trước hàng ngũ quần chúng cách mạng.',
    },
    20: {
        'ten_nhan_vat': 'Đồng chí dẫn đường người Tày',
        'loi_thoai': 'Sáng mùng 2 Tết Tân Tỵ (28/1/1941), sương mù giăng kín núi rừng biên giới. Tôi vinh dự dẫn đường đón Bác qua cột mốc 108 trở về hang Pác Bó trực tiếp lãnh đạo cách mạng.',
    },
    21: {
        'ten_nhan_vat': 'Đồng chí dẫn đường người Tày',
        'loi_thoai': 'Tháng 5/1941 tại Pác Bó, Hội nghị Trung ương lần thứ 8 dưới sự chủ trì của Bác đã đặt nhiệm vụ giải phóng dân tộc lên hàng đầu và quyết định thành lập Mặt trận Việt Minh.',
    },
    22: {
        'ten_nhan_vat': 'Chiến sĩ Đội VNTTGPQ',
        'loi_thoai': 'Ngày 22/12/1944 tại khu rừng Trần Hưng Đạo (Nguyên Bình, Cao Bằng), Đội Việt Nam Tuyên truyền Giải phóng quân gồm 34 chiến sĩ chính thức thành lập dưới sự chỉ huy của đồng chí Võ Nguyên Giáp.',
    },
    24: {
        'ten_nhan_vat': 'Chiến sĩ Tự vệ Thành Hoàng Diệu',
        'loi_thoai': 'Sáng 19/8/1945, hàng chục vạn nhân dân Thủ đô mít tinh tại Nhà hát Lớn rồi tiến chiếm Phủ Khâm sai và các cơ quan đầu não, giành chính quyền trọn vẹn tại Hà Nội.',
    },
    25: {
        'ten_nhan_vat': 'Chiến sĩ Tự vệ Thành Hoàng Diệu',
        'loi_thoai': 'Chiều 2/9/1945 tại Quảng trường Ba Đình, trước hơn nửa triệu đồng bào, Chủ tịch Hồ Chí Minh trang nghiêm đọc Tuyên ngôn Độc lập khai sinh nước Việt Nam Dân chủ Cộng hòa.',
    },
    26: {
        'ten_nhan_vat': 'Chiến sĩ Tự vệ Thành Hoàng Diệu',
        'loi_thoai': 'Đêm 19/12/1946, Chủ tịch Hồ Chí Minh ra Lời kêu gọi Toàn quốc kháng chiến. Tiếng pháo từ Pháo đài Láng gầm vang mở đầu cuộc kháng chiến trường kỳ bảo vệ Thủ đô và Tổ quốc.',
    },
    27: {
        'ten_nhan_vat': 'Chiến sĩ Trung đoàn Thủ đô',
        'loi_thoai': 'Thu - Đông 1947, quân và dân ta trên chiến khu Việt Bắc đã bẻ gãy cuộc hành quân Léa tại Đoan Hùng, sông Lô, đèo Bông Lau, bảo vệ an toàn cơ quan đầu não kháng chiến.',
    },
    28: {
        'ten_nhan_vat': 'Chiến sĩ Chiến dịch Biên Giới',
        'loi_thoai': 'Ngày 16/9/1950, quân ta nổ súng tấn công cứ điểm Đông Khê mở màn Chiến dịch Biên Giới Thu - Đông 1950 dưới sự trực tiếp thị sát của Chủ tịch Hồ Chí Minh, giành quyền chủ động chiến lược.',
    },
    30: {
        'ten_nhan_vat': 'Chiến sĩ Lữ đoàn Xe tăng 203',
        'loi_thoai': 'Trưa ngày 30/4/1975, xe tăng 390 húc đổ cánh cổng chính Dinh Độc Lập; Đại đội trưởng xe tăng 843 Bùi Quang Thận tiến vào dinh, chạy lên nóc phất cao lá cờ chiến thắng.',
    },
}

# Tên địa điểm cụ thể gắn với từng sự kiện để hiển thị chính xác bối cảnh địa lý.
EVENT_LOCATION_NAMES = {
    2: 'Gia Định (Sài Gòn)',
    3: 'Tân Hòa, Gò Công (Gia Định)',
    5: 'Kinh thành Huế - Tân Sở (Quảng Trị)',
    8: 'Đông Kinh Nghĩa Thục (Hà Nội)',
    9: 'Bến Nhà Rồng (Sài Gòn)',
    19: 'Sài Gòn - Nam Kỳ',
    22: 'Rừng Trần Hưng Đạo (Cao Bằng)',
    28: 'Đông Khê (Cao Bằng - Việt Bắc)',
}


def _npc_for_event(sid, base_npc):
    override = EVENT_NPCS.get(sid)
    if not override:
        return base_npc
    merged = dict(base_npc)
    merged.update(override)
    return merged


def migrate(conn):
    source = Path(__file__).with_name('map_b_catalog.sqlite3')
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as catalog:
        catalog.row_factory = sqlite3.Row
        tables = {name: [dict(r) for r in catalog.execute('SELECT * FROM ' + name)]
                  for name in ('dia_diem', 'su_kien_lich_su', 'nhan_vat', 'manh_moi', 'cau_hoi_on_tap')}
    if len(tables['dia_diem']) != 19 or len(tables['su_kien_lich_su']) != 30:
        raise ValueError('B catalog must contain 19 locations and 30 events')
    for row in tables['dia_diem']:
        sid = row['ma_dia_diem']
        conn.execute('INSERT INTO map_b_locations VALUES(?,?,?,?,?,?) ON CONFLICT DO NOTHING',
                     (BASE+sid, sid, row['ten_dia_diem'], row['toa_do_x'], row['toa_do_y'], row['mo_ta']))
        _mapping(conn, 'location', sid)
    npcs = {r['ma_dia_diem']: r for r in tables['nhan_vat']}
    for row in tables['su_kien_lich_su']:
        sid = row['ma_su_kien']
        npc_payload = _npc_for_event(sid, npcs[row['ma_dia_diem']])
        conn.execute('INSERT INTO map_b_events VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING',
                     (BASE+sid, sid, BASE+row['ma_dia_diem'], BASE+sid, f'map_b:event:{sid}',
                      row['ten_su_kien'], row['nam_dien_ra'], row['ngay_thang_chi_tiet'],
                      row['tom_tat_dien_bien'], row['nguon_trich_dan'],
                      json.dumps(npc_payload, ensure_ascii=False), SPECIAL.get(sid)))
        _mapping(conn, 'event', sid)
        _mapping(conn, 'quest', sid)
    for row in tables['manh_moi']:
        sid = row['ma_manh_moi']
        conn.execute('INSERT INTO map_b_evidence VALUES(?,?,?,?,?) ON CONFLICT DO NOTHING',
                     (BASE+sid, sid, BASE+row['ma_su_kien'], row['tieu_de_manh_moi'], row['noi_dung_chi_tiet']))
        _mapping(conn, 'clue', sid)
    for row in tables['cau_hoi_on_tap']:
        sid = row['ma_cau_hoi']
        conn.execute('INSERT INTO map_b_questions VALUES(?,?,?,?,?,?,?) ON CONFLICT DO NOTHING',
                     (BASE+sid, sid, BASE+row['ma_su_kien'], row['noi_dung_cau_hoi'],
                      json.dumps([row['dap_an_'+c] for c in 'abcd'], ensure_ascii=False),
                      ord(row['dap_an_dung'].strip())-65, row['giai_thich_chi_tiet']))
        _mapping(conn, 'question', sid)


def _mapping(conn, entity, sid):
    conn.execute('INSERT INTO map_b_id_mapping VALUES(?,?,?) ON CONFLICT DO NOTHING', (entity, sid, BASE+sid))


def quest_catalog(conn):
    return [{'id': r['quest_id'], 'event_id': r['event_id'], 'location_id': r['location_id'],
             'name': r['quest_key'], 'start': r['year']}
            for r in conn.execute('SELECT * FROM map_b_events ORDER BY year,source_id').fetchall()]


def load_content(conn):
    locations = conn.execute('SELECT * FROM map_b_locations ORDER BY source_id').fetchall()
    events = conn.execute('SELECT * FROM map_b_events ORDER BY year,source_id').fetchall()
    clues = conn.execute('SELECT * FROM map_b_evidence ORDER BY clue_id').fetchall()
    questions = conn.execute('SELECT * FROM map_b_questions ORDER BY question_id').fetchall()
    physical = {r['location_id']: r for r in locations}
    result, investigation, quiz = [], {}, {}
    for e in events:
        loc = physical[e['location_id']]
        sid = e['source_id']
        # id is the legacy protocol quest address, NEVER the physical location ID.
        item = dict(id=e['quest_id'], quest_id=e['quest_id'], event_id=e['event_id'],
                    location_id=e['location_id'], source_event_id=sid,
                    name=e['quest_key'], display_name=e['title'],
                    location_name=EVENT_LOCATION_NAMES.get(sid, loc['name']),
                    start=e['year'], end=e['year'], event_time=e['date'],
                    description=e['summary'], source=e['citation'], legacy_timeline=e['legacy_timeline'],
                    source_x=loc['x'], source_y=loc['y'])
        result.append(item)
        npc = _npc_for_event(sid, json.loads(e['npc_json']))
        investigation[e['quest_key']] = dict(event=e['title'], year=str(e['year']), date=e['date'],
            summary=e['summary'], source=e['citation'], witness=npc['ten_nhan_vat'], dialogue=npc['loi_thoai'],
            clues=[dict(id=str(c['clue_id']), name=c['title'], detail=c['detail']) for c in clues if c['event_id']==e['event_id']])
        quiz[e['quest_key']] = [dict(id=str(q['question_id']), question=q['text'],
            options=json.loads(q['options_json']), answer=q['answer'], explanation=q['explanation'],
            source_citation=e['citation']) for q in questions if q['event_id']==e['event_id']]
    notebook = [dict(ma_manh_moi=c['clue_id'], tieu_de_manh_moi=c['title'], noi_dung_chi_tiet=c['detail'],
                     ten_su_kien=next(e['title'] for e in events if e['event_id']==c['event_id']),
                     nam_dien_ra=next(e['year'] for e in events if e['event_id']==c['event_id']),
                     ten_dia_diem=physical[next(e['location_id'] for e in events if e['event_id']==c['event_id'])]['name'],
                     ten_nhan_vat='', khu_vuc='') for c in clues]
    return dict(locations=result, physical_locations=locations, investigation_data=investigation, notebook=notebook,
                questions=quiz, is_connected=True, status_message='Map B: 19 địa điểm / 30 sự kiện')