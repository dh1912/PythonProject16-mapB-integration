"""Notebook dùng provider trên web và không tăng tiến độ khi chỉ đọc."""
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pygame

from scenes.investigation_scene import InvestigationScene
from task4.clue_notebook_scene import ClueNotebookScene


def test_investigation_location_asset_is_loaded_by_location_id():
    pygame.init()
    try:
        scene = InvestigationScene(investigation_data={"Test": {"witness": "", "clues": []}})
        scene.set_location({"id": 5, "name": "Test"})
        assert scene.location_asset_path is not None
        assert scene.location_asset_path.endswith("loc_05_tan_trao.png")
    finally:
        pygame.quit()


def test_investigation_character_asset_is_loaded_for_witness():
    pygame.init()
    try:
        data = {
            "Test Location": {
                "event": "Test event",
                "year": "1945",
                "witness": "Người dân bến cảng",
                "dialogue": "Dialogue",
                "clues": [],
            }
        }
        scene = InvestigationScene(investigation_data=data)
        scene.set_location({"name": "Test Location", "display_name": "Test Location"})
        assert scene.character_asset_path is not None
        assert scene.character_asset_path.endswith("nv_nguoi_dan_cang_bien.png")
        screen = pygame.Surface((1080, 720))
        scene.draw(screen)
    finally:
        pygame.quit()


def test_investigation_evidence_asset_is_loaded_for_clue():
    pygame.init()
    try:
        scene = InvestigationScene(investigation_data={"Test": {"witness": "", "clues": [{"id": "5", "name": "Cột mốc", "detail": "D"}]}})
        scene.set_location({"name": "Test"})
        scene.collect(0)
        assert scene.evidence_asset_path is not None
        assert scene.evidence_asset_path.endswith("clue_05_cot_moc_108.png")
    finally:
        pygame.quit()


def test_investigation_character_asset_missing_uses_fallback():

    pygame.init()
    try:
        scene = InvestigationScene(investigation_data={
            "Test Location": {"witness": "Nhân vật không có ảnh", "dialogue": "D", "clues": []}
        })
        scene.set_location({"name": "Test Location"})
        assert scene.character_image is None
        assert scene.character_asset_path is None
    finally:
        pygame.quit()


def test_web_notebook_provider_never_opens_sqlite():

    rows=[{'ma_manh_moi':1,'tieu_de_manh_moi':'A'}]
    with patch.object(sys,'platform','emscripten'), patch('data.db_queries.get_db_connection',side_effect=AssertionError('Cấm truy cập DB')):
        scene=ClueNotebookScene(data_provider=lambda:rows)
        scene.load_all_clues()
        assert scene.current_clue==rows[0]
        assert scene.bookmarked==set()



def test_bookmark_button_toggles_mark_on_and_off():
    """Nút đánh dấu trong túi đồ phải bật/tắt được, kể cả khi Game xử lý kết quả."""
    from main import Game, WIDTH, HEIGHT
    from task4.inventory_review_scene import InventoryReviewScene

    pygame.init()
    try:
        rows = [{"ma_manh_moi": 7, "tieu_de_manh_moi": "Tài liệu A"}]
        notebook = ClueNotebookScene(WIDTH, HEIGHT, data_provider=lambda: rows)
        notebook.load_all_clues()
        review = SimpleNamespace(
            get_active_questions=lambda: [],
            selected_index=0,
            list_scroll=0,
            feedback_message="",
            handle_event=lambda event: None,
        )
        scene = InventoryReviewScene(notebook, review, WIDTH, HEIGHT)
        game = Game.__new__(Game)
        game.scene = "inventory_review"
        game.display = pygame.Surface((WIDTH, HEIGHT))
        game.notebook_scene = notebook
        game.inventory_review_scene = scene
        click = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=scene.bookmark_button.center
        )

        game.handle_event(click)
        assert 7 in notebook.bookmarked

        game.handle_event(click)
        assert 7 not in notebook.bookmarked

        # Phím B cũng toggle được và không làm lỗi danh sách rỗng.
        game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b))
        assert 7 in notebook.bookmarked
        game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b))
        assert 7 not in notebook.bookmarked

        notebook.clues_list = []
        notebook.current_clue = None
        assert game.handle_event(click) is None
        assert scene.draw(pygame.Surface((WIDTH, HEIGHT))) is None

        # Font SysFont thiếu glyph trang trí -> không được render ra ô vuông nữa.
        root = Path(__file__).resolve().parents[1]
        source = (root / "task4" / "inventory_review_scene.py").read_text(encoding="utf-8")
        assert not any(glyph in source for glyph in ("★", "◀", "▶", "✓"))
    finally:
        pygame.quit()


def test_clicking_investigation_clue_selects_and_shows_detail():
    pygame.init()
    try:
        data = {
            "Test Location": {
                "event": "Test event",
                "year": "1945",
                "witness": "Witness",
                "dialogue": "Dialogue",
                "clues": [{
                    "id": "clue-1",
                    "name": "Tài liệu chiến dịch",
                    "detail": "Nội dung chi tiết để người đọc xem trong nhật ký.",
                }],
            }
        }
        scene = InvestigationScene(investigation_data=data)
        scene.set_location({"name": "Test Location", "display_name": "Test Location"})
        event = SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, button=1, pos=(100, 445))
        scene.handle_event(event)

        assert scene.selected_clue["id"] == "clue-1"
        assert scene.selected_clue["detail"] == "Nội dung chi tiết để người đọc xem trong nhật ký."
        assert "clue-1" in scene.collected_clues
    finally:
        pygame.quit()


def test_changing_investigation_location_clears_selected_clue():
    scene = InvestigationScene(investigation_data={
        "A": {"clues": [{"id": "a", "name": "A", "detail": "Detail A"}]},
        "B": {"clues": [{"id": "b", "name": "B", "detail": "Detail B"}]},
    })
    scene.selected_clue = {"id": "a"}
    scene.set_location({"name": "B"})
    assert scene.selected_clue is None


def test_map_b_location_and_evidence_asset_mapping():
    from task4.inventory_review_scene import resolve_evidence_filename as resolve_inventory_clue
    pygame.init()
    try:
        scene = InvestigationScene(investigation_data={
            "map_b:event:2": {"event": "Hiệp ước Nhâm Tuất", "year": "1862", "witness": "Người dân bến cảng Nhà Rồng", "clues": [{"id": "80002", "name": "Hiệp ước Nhâm Tuất", "detail": "D"}]},
            "map_b:event:9": {"event": "Bến Nhà Rồng", "year": "1911", "witness": "Người dân bến cảng Nhà Rồng", "clues": [{"id": "80009", "name": "Thẻ thủy thủ", "detail": "D"}]},
            "map_b:event:4": {"event": "Hiệp ước Patenôtre", "year": "1884", "witness": "Thị vệ Kinh thành Huế", "clues": [{"id": "80004", "name": "Ấn triện Patenôtre", "detail": "D"}]},
            "map_b:event:20": {"event": "Pác Bó", "year": "1941", "witness": "Đồng chí dẫn đường người Tày", "clues": [{"id": "80020", "name": "Cột mốc 108", "detail": "D"}]},
        })
        # Gia Định 1862 dùng ảnh loc_gia_dinh_sai_gon_1862_1940.png & clue 80002 -> clue_02_hiep_uoc_nham_tuat_1862.png
        scene.set_location({"id": 80002, "event_id": 80002, "location_id": 80001, "source_event_id": 2, "name": "map_b:event:2"})
        assert scene.location_asset_path is not None
        assert scene.location_asset_path.endswith("loc_gia_dinh_sai_gon_1862_1940.png")
        assert "80002" in scene.evidence_images
        scene.collect(0)
        assert scene.evidence_asset_path is not None
        assert scene.evidence_asset_path.endswith("clue_02_hiep_uoc_nham_tuat_1862.png")
        screen = pygame.Surface((1080, 720))
        scene.draw(screen)

        # Bến Nhà Rồng 1911 dùng loc_01_ben_nha_rong.png & clue 80009 -> clue_01_the_thuy_thu.png
        scene.set_location({"id": 80009, "event_id": 80009, "location_id": 80001, "source_event_id": 9, "name": "map_b:event:9"})
        assert scene.location_asset_path is not None
        assert scene.location_asset_path.endswith("loc_01_ben_nha_rong.png")
        scene.collect(0)
        assert scene.evidence_asset_path is not None
        assert scene.evidence_asset_path.endswith("clue_01_the_thuy_thu.png")

        # Kinh thành Huế (location_id=80010) dùng loc_10_kinh_thanh_hue.png
        scene.set_location({"id": 80004, "event_id": 80004, "location_id": 80010, "source_event_id": 4, "name": "map_b:event:4"})
        assert scene.location_asset_path is not None
        assert scene.location_asset_path.endswith("loc_10_kinh_thanh_hue.png")

        # Bán đảo Sơn Trà (location_id=80012) dùng loc_12_ban_dao_son_tra.png
        scene.set_location({"id": 80001, "event_id": 80001, "location_id": 80012, "source_event_id": 1, "name": "map_b:event:1"})
        assert scene.location_asset_path is not None
        assert scene.location_asset_path.endswith("loc_12_ban_dao_son_tra.png")

        # Pác Bó (location_id=80004) & clue 80020 -> clue_05_cot_moc_108.png
        scene.set_location({"id": 80020, "event_id": 80020, "location_id": 80004, "source_event_id": 20, "name": "map_b:event:20"})
        assert scene.location_asset_path is not None
        assert scene.location_asset_path.endswith("loc_04_hang_pac_bo.png")
        scene.collect(0)
        assert scene.evidence_asset_path is not None
        assert scene.evidence_asset_path.endswith("clue_05_cot_moc_108.png")

        for sid in range(1, 31):
            assert resolve_inventory_clue(80000 + sid) is not None
        assert resolve_inventory_clue(80009) == "clue_01_the_thuy_thu.png"
        assert resolve_inventory_clue(80020) == "clue_05_cot_moc_108.png"
        assert resolve_inventory_clue(80030) == "clue_30_co_giai_phong_dinh_doc_lap_1975.png"
        assert resolve_inventory_clue(80031) is None
    finally:
        pygame.quit()
