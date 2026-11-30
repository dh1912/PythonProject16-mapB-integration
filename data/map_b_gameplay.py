"""Versioned B content. No player tables are rewritten; legacy A stays addressable."""
import json
from pathlib import Path
import sqlite3

BASE = 80000
SPECIAL = {20: 'Pac Bo', 25: 'Ba Dinh', 29: 'Dien Bien Phu', 30: 'Dinh Doc Lap'}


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
        conn.execute('INSERT INTO map_b_events VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING',
                     (BASE+sid, sid, BASE+row['ma_dia_diem'], BASE+sid, f'map_b:event:{sid}',
                      row['ten_su_kien'], row['nam_dien_ra'], row['ngay_thang_chi_tiet'],
                      row['tom_tat_dien_bien'], row['nguon_trich_dan'],
                      json.dumps(npcs[row['ma_dia_diem']], ensure_ascii=False), SPECIAL.get(sid)))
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
        # id is the legacy protocol quest address, NEVER the physical location ID.
        item = dict(id=e['quest_id'], quest_id=e['quest_id'], event_id=e['event_id'],
                    location_id=e['location_id'], source_event_id=e['source_id'],
                    name=e['quest_key'], display_name=e['title'], location_name=loc['name'],
                    start=e['year'], end=e['year'], event_time=e['date'],
                    description=e['summary'], source=e['citation'], legacy_timeline=e['legacy_timeline'],
                    source_x=loc['x'], source_y=loc['y'])
        result.append(item)
        npc = json.loads(e['npc_json'])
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