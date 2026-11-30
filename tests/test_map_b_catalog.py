import sqlite3
from pathlib import Path
from task3.map_b_catalog import CATALOG


def test_catalog_matches_sqlite():
    root = Path(__file__).resolve().parents[1]
    with sqlite3.connect(root / 'data/map_b_catalog.sqlite3') as conn:
        conn.row_factory = sqlite3.Row
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        for table,key,count in [('dia_diem','locations',19),('su_kien_lich_su','events',30)]:
            rows = [dict(r) for r in conn.execute('SELECT * FROM '+table)]
            assert len(rows) == count
            assert rows == CATALOG[key]
        assert not conn.execute("SELECT name FROM sqlite_master WHERE name IN ('nguoi_dung','tien_do_choi','tui_do_nguoi_choi')").fetchall()


def test_updated_events_and_relationships():
    locations = {r['ma_dia_diem'] for r in CATALOG['locations']}
    events = {r['ma_su_kien']:r for r in CATALOG['events']}
    assert all(r['ma_dia_diem'] in locations for r in events.values())
    assert (events[10]['nam_dien_ra'],events[10]['ma_dia_diem']) == (1917,15)
    assert (events[11]['nam_dien_ra'],events[11]['ma_dia_diem']) == (1926,16)
    assert not any('dap_an_dung' in r for r in events.values())
