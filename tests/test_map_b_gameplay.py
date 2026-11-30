"""Real SQLite migration, all thirty quests, and graph-driven B map regression."""
import json
import sqlite3
from unittest.mock import patch

import pygame
import pytest

from data.sqlite_store import initialize, connect
from data import map_b_gameplay
from task5.server import repository as repo


@pytest.fixture
def store(tmp_path, monkeypatch):
    path = tmp_path / 'campaign.db'
    monkeypatch.setenv('SQLITE_DB_PATH', str(path))
    initialize(path)
    return path


def test_migration_preserves_all_player_tables_and_legacy_content(store):
    user = repo.create_user('migration_b', 'unchanged-hash', 'Old player')
    uid = user['ma_nguoi_dung']
    conn = connect()
    conn.execute("UPDATE nguoi_dung SET vai_tro='teacher' WHERE ma_nguoi_dung=?", (uid,))
    conn.execute('UPDATE tien_do_choi SET diem_tri_thuc=777,du_lieu_nhiem_vu=? WHERE ma_nguoi_dung=?',
                 (json.dumps({'4': {'clue_ids': ['5']}, '_task5': {'correct_streak': 3}}), uid))
    conn.execute('INSERT INTO answer_log(ma_nguoi_dung,ma_cau_hoi,dung_sai,diem,thoi_gian) VALUES(?,?,1,30,5)', (uid, 'quest_bonus:4'))
    conn.execute("INSERT INTO review_items(ma_nguoi_dung,ma_cau_hoi,question_text,options_json,correct_index) VALUES(?,'old','Old','[]',0)", (uid,))
    conn.execute("INSERT INTO question_sessions VALUES('keep-session',?,'1',1,9999999999,NULL,NULL)", (uid,))
    conn.execute('INSERT INTO tui_do_nguoi_choi(ma_nguoi_dung,ma_manh_moi) VALUES(?,5)', (uid,))
    tables = ['nguoi_dung', 'tai_khoan_bao_mat', 'tien_do_choi', 'review_items', 'question_sessions', 'answer_log', 'tui_do_nguoi_choi', 'dia_diem', 'su_kien_lich_su', 'manh_moi', 'cau_hoi_on_tap']
    before = {t: conn.execute('SELECT * FROM '+t).fetchall() for t in tables}
    conn.execute('PRAGMA user_version=7')
    conn.commit()
    conn.close()
    initialize(store)
    initialize(store)
    conn = connect()
    assert before == {t: conn.execute('SELECT * FROM '+t).fetchall() for t in tables}
    assert conn.execute('PRAGMA integrity_check').fetchone()['integrity_check']=='ok'
    assert conn.execute('PRAGMA foreign_key_check').fetchall()==[]
    assert conn.execute('SELECT COUNT(*) AS n FROM map_b_locations').fetchone()['n']==19
    assert conn.execute('SELECT COUNT(*) AS n FROM map_b_events').fetchone()['n']==30
    conn.close()
    assert list(store.parent.glob('campaign.db.backup-v8-*'))


def test_migration_transaction_rolls_back(store):
    with sqlite3.connect(store) as conn:
        conn.execute('PRAGMA user_version=7')
    original = map_b_gameplay.migrate
    def fail(conn):
        original(conn)
        conn.execute("UPDATE map_b_events SET title='must roll back'")
        raise RuntimeError('injected migration fault')
    with patch.object(map_b_gameplay, 'migrate', fail), pytest.raises(RuntimeError):
        initialize(store)
    with sqlite3.connect(store) as conn:
        assert conn.execute('PRAGMA user_version').fetchone()[0]==7
        assert not conn.execute("SELECT 1 FROM map_b_events WHERE title='must roll back'").fetchall()
    initialize(store)


@pytest.mark.parametrize('event_source_id', range(1, 31))
def test_each_event_has_exact_content_links(store, event_source_id):
    conn = connect()
    content = map_b_gameplay.load_content(conn)
    loc = next(r for r in content['locations'] if r['source_event_id']==event_source_id)
    assert loc['event_id']==80000+event_source_id
    assert loc['quest_id']==loc['id']
    assert loc['location_id'] in {r['location_id'] for r in content['physical_locations']}
    inv = content['investigation_data'][loc['name']]
    assert inv['event']==loc['display_name'] and inv['witness'] and inv['dialogue'] and inv['source']
    assert len(inv['clues'])==1
    assert len(content['questions'][loc['name']])==1
    conn.close()


def test_all_thirty_event_quests_complete_without_duplicate_rewards(store):
    user = repo.create_user('all_b', 'test-only-hash', 'All events')
    uid = user['ma_nguoi_dung']
    content = repo.load_game_content(gameplay=True)
    assert len(content['locations'])==30 and len(content['physical_locations'])==19
    assert [r['source_event_id'] for r in content['locations']].index(12) < [r['source_event_id'] for r in content['locations']].index(11)
    for loc in content['locations']:
        with pytest.raises(repo.RepositoryError):
            repo.complete_quest(uid, loc['id'], loc['name'], loc['start'])
        repo.save_progress(uid, loc['id'], loc['start'], [], {})
        clues = content['investigation_data'][loc['name']]['clues']
        with pytest.raises(repo.RepositoryError):
            repo.save_progress(uid, loc['id'], loc['start'], [], {str(loc['id']): {'clue_ids': [clues[0]['id']]}})
        for clue in clues:
            repo.collect_clue(uid, loc['id'], clue['id'], clue['name'])
        for q in content['questions'][loc['name']]:
            session = repo.start_question(uid, q['id'])['session_id']
            result = repo.submit_answer(uid, q['id'], q['answer'], 30, session)
            assert result['correct']
            assert repo.submit_answer(uid, q['id'], q['answer'], 30, session)['points_awarded']==0
        assert repo.complete_quest(uid, loc['id'], loc['name'], loc['start'])['bonus']==30
        assert repo.complete_quest(uid, loc['id'], loc['name'], loc['start'])['bonus']==0
        assert loc['name'] in repo.load_progress(uid)['completed']
    assert len(repo.load_progress(uid)['completed'])==30
    initialize(store)
    assert len(repo.load_progress(uid)['completed'])==30


def test_new_content_http_redacts_answers(store):
    from fastapi.testclient import TestClient
    from task5.server.app import app
    with TestClient(app) as client:
        response = client.get('/game/content?campaign=map_b')
        assert response.status_code==200
        content = response.json()
        assert len(content['locations'])==30
        for items in content['questions'].values():
            for question in items:
                assert 'answer' not in question and 'explanation' not in question
        assert 'password_hash' not in response.text


def test_main_map_routes_npc_and_blocks_locked_nodes(store):
    from scenes.map_b_gameplay_scene import MapBGameplayScene
    from task4.quest_system import QuestManager
    pygame.init()
    try:
        content = repo.load_game_content(gameplay=True)
        scene = MapBGameplayScene(content['locations'])
        scene.quest_manager = QuestManager(scene.locations)
        scene.prepare_markers()
        assert len(scene.locations)==30
        assert scene.map_source_size==(997,886)
        assert scene.year_from_mouse(190)==1858 and scene.year_from_mouse(1090)==1975
        assert not scene.select_event(scene.locations[-1])
        first, second = scene.locations[:2]
        scene.quest_manager.completed.add(first['name'])
        scene.quest_manager._refresh_unlocks()
        assert scene.select_event(second)
        surface = pygame.Surface((1280,720))
        for _ in range(100): scene.draw(surface, .05)
        assert scene.current_event==second['name']
        assert scene.ready_to_investigate()
        assert scene.quest_manager.completed=={first['name']}
        for u, edges in scene.graph.adj.items():
            for v, weight in edges:
                assert v in scene.graph.adj and weight>=0
        scene.restore_position(first['id'])
        assert scene.current_event==first['name'] and not scene.npc.is_moving
        scene.graph.adj[first['name']]=[]
        assert not scene.select_event(second)
    finally:
        pygame.quit()