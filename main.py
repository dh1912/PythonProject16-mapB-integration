
import sys
import argparse
import os
import threading
import queue
import json
import uuid
import time

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

import pygame
from task5.font_utils import task5_font

from scenes.login_scene import LoginScene
from scenes.map_b_gameplay_scene import MapBGameplayScene as MapScene
from scenes.investigation_scene import InvestigationScene
from scenes.deduction_scene import DeductionScene
from scenes.quit_scene import QuitScene
from scenes.review_scene import ReviewScene
from task4 import Clue, ClueInventory, DeductionTimelineBoard, QuizSystem, TimelineScene, QuestStateMachine
from task4.inventory_review_scene import InventoryReviewScene
from task5 import ScoringEngine, ReviewManager, DisplaySettingsScene, LeaderboardScene

try:
    from config import SCREEN_WIDTH, SCREEN_HEIGHT, TARGET_FPS, SCREEN_TITLE
    # Canvas logic chuẩn HD 16:9; các scene được vẽ trực tiếp ở 1280x720.
    WIDTH = 1280
    HEIGHT = 720
    DISPLAY_WIDTH = SCREEN_WIDTH
    DISPLAY_HEIGHT = SCREEN_HEIGHT
except ImportError:
    WIDTH = 1280
    HEIGHT = 720
    DISPLAY_WIDTH = 1280
    DISPLAY_HEIGHT = 720
    TARGET_FPS = 60
    SCREEN_TITLE = "Hành Trình Lịch Sử Việt Nam"

try:
    from services.logger import setup_logger
    logger = setup_logger("GameDirector")
except ImportError:
    import logging
    logger = logging.getLogger("GameDirector")


def parse_window_size():
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--width", type=int, default=DISPLAY_WIDTH, help="Cửa sổ rộng (px)")
    parser.add_argument("--height", type=int, default=DISPLAY_HEIGHT, help="Cửa sổ cao (px)")
    args, _ = parser.parse_known_args()
    return max(640, args.width), max(360, args.height)


def key_is(event, letter):
    """Kiem tra phim vua nhan co phai chu `letter` khong.

    Nhan theo CA ma phim (event.key) LAN ky tu go ra (event.unicode),
    nen van dung khi bat Caps Lock hoac Shift.
    """
    if event.key == getattr(pygame, "K_" + letter):
        return True

    typed = getattr(event, "unicode", "")
    return bool(typed) and typed.lower() == letter


class Game:
    def __init__(self):
        # =====================================
        # 1. KHOI TAO GAME
        # =====================================
        # A stale dummy driver (used by headless tests) creates no visible window.
        if os.environ.get("SDL_VIDEODRIVER", "").lower() == "dummy":
            os.environ.pop("SDL_VIDEODRIVER", None)
        pygame.init()

        self.window_size = parse_window_size()
        self.fullscreen = False
        self.display = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
        if sys.platform == "emscripten":
            # SDL browser có thể ép kích thước khác yêu cầu; scale theo Surface thật.
            self.window_size = self.display.get_size()
        # Keep a fixed logical canvas so existing scene coordinates/layout remain valid.
        self.screen = pygame.Surface((WIDTH, HEIGHT)).convert()
        pygame.display.set_caption("Game Lịch Sử Việt Nam")
        self.clock = pygame.time.Clock()
        self.delta_time = 0.0
        self.elapsed_time = 0.0
        self.transition_alpha = 255.0
        self.transition_speed = 850.0
        self.previous_scene = "login"
        self.hint_font = task5_font(16)
        self.notice_font = task5_font(18, bold=True)

        # =============================================================
        # 2. GỌI TẦNG DỊCH VỤ / SQL ĐỂ ĐỔ DỮ LIỆU VÀO GAME
        # =============================================================
        from services.game_data_service import create_game_data_service
        game_data_service = create_game_data_service()
        self.data_service = game_data_service
        self.task5_server_enabled = game_data_service.__class__.__name__ == "ApiGameDataService"
        self.online_content_ready = not self.task5_server_enabled
        self.game_data = {
            "locations": game_data_service.locations,
            "investigation_data": game_data_service.investigation_data,
            "questions": game_data_service.questions,
            "is_connected": False,
            "status_message": "Đang tải dữ liệu CSDL...",
        }
        self._data_queue = queue.Queue()
        if sys.platform == "emscripten":
            # Browser: không chạy thread/SQL; nội dung tĩnh lấy từ cache offline.
            from services.game_data_service import FALLBACK_LOCATIONS, FALLBACK_INVESTIGATION_DATA, FALLBACK_QUESTIONS
            self.game_data = {"locations": FALLBACK_LOCATIONS, "investigation_data": FALLBACK_INVESTIGATION_DATA,
                              "questions": FALLBACK_QUESTIONS, "is_connected": False,
                              "status_message": "Nội dung offline; tiến độ qua API"}
        elif not self.task5_server_enabled:
            self._data_loader = threading.Thread(target=self._load_game_data, args=(game_data_service,), daemon=True)
            self._data_loader.start()
        else:
            self.game_data["status_message"] = "Đang chờ nội dung chính thức API"
            if sys.platform != 'emscripten':
                self._data_loader = threading.Thread(target=self._load_game_data, args=(game_data_service,), daemon=True)
                self._data_loader.start()

        # =============================================================
        # 3. KHỞI TẠO CÁC MÀN HÌNH (GIAO DIỆN NHẬN DỮ LIỆU ĐÃ MAP)
        # =============================================================
        self.login_scene = LoginScene(data_service=self.data_service)
        self.map_scene = MapScene(
            locations=self.game_data["locations"],
            db_status=self.game_data["status_message"]
        )
        self.investigation_scene = InvestigationScene(
            investigation_data=self.game_data["investigation_data"]
        )
        self.deduction_scene = DeductionScene(
            questions=self.game_data["questions"]
        )
        self.quit_scene = QuitScene()
        self.task4_scene = None

        # Khởi tạo Hệ thống Tính điểm & Ôn tập tư liệu (Task 5)
        self.scoring_engine = ScoringEngine()
        self.guest_session_id = uuid.uuid4().hex
        self.review_manager = ReviewManager(guest_id=self.guest_session_id, persistent=not self.task5_server_enabled)
        self.review_scene = ReviewScene(
            review_manager=self.review_manager,
            scoring_engine=self.scoring_engine,
            retry_submitter=(self.data_service.retry_review_async if getattr(self.data_service, "async_auth_enabled", False) else self.data_service.retry_review) if self.task5_server_enabled else None,
        )
        self.settings_scene = DisplaySettingsScene(self.window_size, self.fullscreen)
        self.leaderboard_scene = LeaderboardScene(self.data_service)
        from scenes.profile_scene import ProfileScene
        self.profile_scene = ProfileScene()
        self.scene_before_settings = "review"

        # Quản lý phiên đăng nhập và tiến độ người chơi
        self.current_user = None
        self.score = 0
        self.last_score_delta = 0
        self.completed = set()
        self.map_scene.completed = self.completed
        from task4 import QuestManager
        self.quest_manager = QuestManager(self.game_data["locations"], self.completed)
        self.map_scene.quest_manager = self.quest_manager

        # Khởi đầu tại màn hình Đăng nhập
        self.scene = "login"
        self.scene_before_quit = "login"
        self.running = True

        self.notice = ""
        self.notice_until = 0
        self.notebook_scene = None
        self.inventory_review_scene = None

    def open_clue_notebook(self):
        """Xem tư liệu không thu thập manh mối hoặc hoàn thành nhiệm vụ tự động."""
        from task4.clue_notebook_scene import ClueNotebookScene
        provider = (lambda: self.game_data.get('notebook', [])) if self.game_data.get('notebook') else None
        self.notebook_scene = ClueNotebookScene(WIDTH, HEIGHT, data_provider=provider)
        self.notebook_scene.font_title = self.notice_font
        self.notebook_scene.font_meta = self.hint_font
        self.notebook_scene.font_content = self.hint_font
        self.notebook_scene.font_button = self.hint_font
        if self.task5_server_enabled and getattr(self.data_service,'async_auth_enabled',False):
            import asyncio
            self._notebook_task=asyncio.create_task(self.data_service.load_notebook_async())
        else:
            self.notebook_scene.load_all_clues()
        collected_ids = set(str(cid) for cid in getattr(self.investigation_scene, "collected_clues", ()))
        for cset in getattr(getattr(self, "quest_manager", None), "collected_clues", {}).values():
            collected_ids.update(str(cid) for cid in cset)
        self.inventory_review_scene = InventoryReviewScene(
            self.notebook_scene, self.review_scene, WIDTH, HEIGHT, collected_clue_ids=collected_ids
        )
        self.scene_before_notebook = self.scene
        self.scene = 'inventory_review'

    def _load_game_data(self, service):
        """Load SQL data off the Pygame thread so the window remains responsive."""
        try:
            self._data_queue.put((True, service.load_game_data()))
        except Exception as error:
            self._data_queue.put((False, error))

    def _apply_loaded_game_data(self, data):
        if self.task5_server_enabled:
            self.online_content_ready = bool(data.get('is_connected'))
        self.game_data = data
        self.map_scene.locations = data["locations"]
        self.map_scene.db_status = data["status_message"]
        self.investigation_scene.investigation_data = data["investigation_data"]
        self.deduction_scene.questions_bank = data["questions"]
        from task4 import QuestManager
        self.quest_manager = QuestManager(data["locations"], self.completed)
        self.map_scene.quest_manager = self.quest_manager
        if self.current_user:
            progress = getattr(self.data_service, '_progress', {})
            self.quest_manager = QuestManager(data['locations'], self.completed, progress.get('task4', {}))
            self.map_scene.quest_manager = self.quest_manager
            self.restore_task4_progress()
            self.map_scene.prepare_markers()
            self.map_scene.restore_position(progress.get('current_loc_id'))

    def apply_user_session(self, user, progress):
        """Thiết lập thông tin người chơi và nạp tiến trình lưu từ CSDL."""
        self.current_user = user
        self.score = progress.get("score", 0)
        self.scoring_engine = ScoringEngine(self.score)
        self.scoring_engine.correct_streak = max(0, int(progress.get("correct_streak", 0)))
        self.review_manager = ReviewManager(user_id=user.get("ma_nguoi_dung", 0), persistent=not self.task5_server_enabled)
        self.review_scene.review_manager = self.review_manager
        self.review_scene.scoring_engine = self.scoring_engine
        self.review_scene.retry_submitter = (self.data_service.retry_review_async if getattr(self.data_service, "async_auth_enabled", False) else self.data_service.retry_review) if self.task5_server_enabled else None
        if self.task5_server_enabled and user.get("ma_nguoi_dung", 0) > 0:
            try:
                remote_items = self.data_service.get_review_items()
                self.review_manager.questions = {
                    str(item["id"]): self.review_manager._to_question(str(item["id"]), item)
                    for item in remote_items
                }
            except Exception as exc:
                self.notify(f"Không tải được kho ôn tập từ API: {exc}")
        self.completed = progress.get("completed", set())
        self.map_scene.completed = self.completed
        self.quest_manager = self.quest_manager.__class__(
            self.game_data["locations"], self.completed, progress.get("task4", {})
        )
        self.map_scene.quest_manager = self.quest_manager
        self.restore_task4_progress()
        if hasattr(self.map_scene, 'prepare_markers'):
            self.map_scene.prepare_markers()
            self.map_scene.restore_position(progress.get('current_loc_id'))

        display_name = user.get("ho_va_ten") or user.get("ten_dang_nhap")
        self.map_scene.player_name = display_name
        self._sync_score_views()

        max_year = progress.get("max_year", 1914)
        if 1914 <= max_year <= 1975:
            self.map_scene.selected_year = max_year

        self.scene = "map"
        self.notify(f"Đăng nhập thành công! Chào {display_name}")

    # =================================================================
    # CAC LENH DIEU HUONG (moi phim chi goi mot ham o day)
    # =================================================================
    def notify(self, text):
        self.notice = text
        self.notice_until = pygame.time.get_ticks() + 2800

    def _sync_score_views(self):
        """Đồng bộ điểm và chuỗi trả lời đúng với các Scene; ScoringEngine là nguồn điểm desktop."""
        self.score = int(self.scoring_engine.total_score)
        streak = max(0, int(getattr(self.scoring_engine, "correct_streak", 0)))
        self.map_scene.score = self.score
        self.map_scene.streak = streak
        self.deduction_scene.score = self.score
        self.deduction_scene.streak = streak
        if hasattr(self, "task4_scene") and self.task4_scene:
            self.task4_scene.score = self.score
            self.task4_scene.streak = streak

    def award_answer(self, is_correct: bool, elapsed_seconds: float = 0.0, base_points: int = 30):
        """Chấm một đáp án offline duy nhất bằng ScoringEngine."""
        self.last_score_delta = self.scoring_engine.record_answer(is_correct, elapsed_seconds, base_points)
        self._sync_score_views()
        return self.last_score_delta

    def award_fixed_points(self, points: int):
        old = self.scoring_engine.total_score
        self.scoring_engine.add_points(points)
        self.last_score_delta = self.scoring_engine.total_score - old
        self._sync_score_views()
        return self.last_score_delta

    def _open_leaderboard(self):
        user = self.current_user or {}
        self.leaderboard_scene.current_player_name = user.get("ho_va_ten") or user.get("ten_dang_nhap") or ""
        self.leaderboard_scene.current_player_score = self.score
        self.leaderboard_scene.refresh()
        self.scene = "leaderboard"

    def _open_profile(self):
        wrong_cnt = len(self.review_manager.questions) if getattr(self, "review_manager", None) else 0
        total_locs = len(self.map_scene.locations) if getattr(self, "map_scene", None) else 30
        self.profile_scene.update_data(
            user=self.current_user,
            score=self.score,
            streak=getattr(self.scoring_engine, "correct_streak", 0),
            completed_count=len(self.completed),
            total_locations=total_locs,
            wrong_count=wrong_cnt,
        )
        self.scene = "profile"

    def open_quit(self):
        """Phim Q: mo man hinh xac nhan thoat tu BAT KY man hinh nao."""
        if self.scene != "quit":
            self.scene_before_quit = self.scene
            self.scene = "quit"

    def apply_display_settings(self, resolution, fullscreen):
        """Apply display preferences while preserving the fixed logical canvas."""
        width, height = map(int, resolution)
        self.fullscreen = bool(fullscreen)
        if self.fullscreen:
            self.display = pygame.display.set_mode((width, height), pygame.FULLSCREEN)
            self.window_size = self.display.get_size()
        else:
            self.window_size = (max(640, width), max(360, height))
            self.display = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
        self.settings_scene.resolution = (width, height)
        self.settings_scene.fullscreen = self.fullscreen

    def open_investigation(self):
        if self.task5_server_enabled and not self.online_content_ready:
            self.notify('Chưa tải được nội dung API; không dùng ID cache để chơi online.')
            return
        """Phim Enter tren ban do: vao man hinh dieu tra."""
        location = self.map_scene.selected_location

        if location is None:
            self.notify("Hãy chọn một địa điểm trên bản đồ")
            return

        if self.map_scene.status(location) == "locked":
            self.notify("Địa điểm chưa mở khóa")
            return

        if hasattr(self.map_scene, 'ready_to_investigate') and not self.map_scene.ready_to_investigate():
            self.notify('NPC đang di chuyển hoặc chưa có đường đi hợp lệ.')
            return
        self.investigation_scene.set_location(location)
        if sys.platform == 'emscripten' and hasattr(self, '_web_evidence_answers'):
            self._web_evidence_answers = self.investigation_scene.export_official_evidence_answers()
        self.quest_manager.start(location)
        # Only the active event's confirmed clues belong in its investigation UI.
        self.investigation_scene.collected_clues = set(
            self.quest_manager.collected_clues.get(location["name"], set())
        )
        if self.task5_server_enabled and self.current_user:
            self.data_service.sync_user_progress(self.current_user['ma_nguoi_dung'],
                location['id'], max(1914,location.get('start',1914)), self.score, self.completed)
        self.scene = "investigation"

    def open_deduction(self):
        if self.task5_server_enabled and not self.online_content_ready:
            self.notify('Chưa tải được nội dung API; hãy kết nối và tải lại.')
            return
        """Phim D: sang man hinh suy luan (tu ban do hoac man hinh dieu tra)."""
        if self.scene not in ("map", "investigation"):
            return

        location = self.map_scene.selected_location

        if location is None:
            self.notify("Hãy chọn một địa điểm trên bản đồ trước")
            return

        if self.scene == "investigation":
            location = self.investigation_scene.location
            if location is None:
                return

        if self.map_scene.status(location) == "locked":
            self.notify("Địa điểm chưa mở khóa")
            return

        already_done = location["name"] in self.completed

        if not already_done:
            if not self.investigation_scene.is_complete(location):
                self.notify("Cần thu thập đủ manh mối trước (ENTER để điều tra, bấm vào manh mối)")
                return
            self.quest_manager.clues_complete(location)

        from task4 import TIMELINE_QUEST_CONFIGS
        if (location.get('legacy_timeline') or location["name"]) in TIMELINE_QUEST_CONFIGS and not already_done:
            self.open_timeline_deduction(location)
            return

        self.deduction_scene.score = self.score
        self.deduction_scene.streak = max(0, int(getattr(self.scoring_engine, "correct_streak", 0)))
        self.deduction_scene.last_score_delta = 0
        self.deduction_scene.set_location(location)
        self._answer_started_at = time.monotonic()
        self.quest_manager.clues_complete(location)
        self.scene = "deduction"

    def open_pac_bo_timeline(self, location):
        """Backward-compatible wrapper for Pác Bó timeline."""
        self.open_timeline_deduction(location)

    def open_timeline_deduction(self, location):
        """Enter Task 4's generalized 4-stage cause-effect timeline/quiz scene."""
        loc_name = location["name"]
        data = self.investigation_scene.investigation_data.get(loc_name, {})
        field_clues = data.get("clues", [])
        if field_clues and not all(c["id"] in self.investigation_scene.collected_clues for c in field_clues):
            self.notify(f"Hãy thu thập đủ manh mối {location.get('display_name', loc_name)} trước khi mở bàn suy luận.")
            return

        from task4 import TIMELINE_QUEST_CONFIGS
        config = TIMELINE_QUEST_CONFIGS.get(location.get('legacy_timeline') or loc_name)
        if not config:
            self.deduction_scene.score = self.score
            self.deduction_scene.last_score_delta = 0
            self.deduction_scene.set_location(location)
            self.quest_manager.clues_complete(location)
            self.scene = "deduction"
            return

        self.current_timeline_location = location
        self.current_timeline_config = config
        self.quest_manager.start(location)
        self.quest_manager.clues_complete(location)

        clues = config["clues"]
        self.task4_machine = QuestStateMachine(clue.id for clue in clues)
        self.task4_machine.start()
        self.task4_inventory = ClueInventory()
        for clue in clues:
            self.task4_inventory.add(clue)
            self.task4_machine.collect_clue(clue.id)
        self.task4_board = DeductionTimelineBoard(self.task4_inventory, self.task4_machine)
        self.task4_scene = TimelineScene(self.task4_inventory, self.task4_board)
        self.task4_scene.score = self.score
        self.deduction_scene.score = self.score
        self.deduction_scene.set_location(location)
        self.task4_questions = QuizSystem(config["questions"])
        self.task4_quiz_index = 0
        self.task4_selected_option = None
        self.task4_feedback = "Kéo từng mảnh vào đúng ô, sau đó nhấn Enter để xác thực."
        self.scene = "task4_timeline"

    def go_back(self):
        """Phim ESC: quay lai man hinh truoc."""
        if self.scene == "quit":
            self.scene = self.scene_before_quit
        elif self.scene == "review":
            self.scene = "map"
        elif self.scene == "settings":
            self.scene = self.scene_before_settings
        elif self.scene == "deduction":
            self.scene = "investigation"
        elif self.scene in ("task4_timeline", "task4_quiz"):
            self.scene = "investigation"
        elif self.scene == "investigation":
            self.scene = "map"
        elif self.scene == "map":
            self.open_quit()

    def handle_quit_result(self, result):
        if result == "quit":
            self.running = False
        elif result == "back":
            self.scene = self.scene_before_quit

    def handle_deduction_event(self, event):
        """Điểm nối Task 5: xác minh đáp án trước khi scene tiến sang câu tiếp."""
        scene = self.deduction_scene
        choice = None
        if not scene.finished:
            if event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_4:
                choice = event.key-pygame.K_1
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                opt_x = getattr(scene, "_option_x", 250)
                opt_w = getattr(scene, "_option_w", 780)
                for index in range(len(scene.questions[scene.question_index]["options"])):
                    if pygame.Rect(opt_x, 300+index*65, opt_w, 49).collidepoint(event.pos):
                        choice = index
                        break
        if choice is None:
            self.handle_deduction_result(scene.handle_event(event))
            return
        if getattr(self, "_deduction_task", None) is not None:
            return
        question = scene.questions[scene.question_index]
        scene.last_answer_choice = choice
        elapsed = max(0.25, time.monotonic()-getattr(self, "_answer_started_at", time.monotonic()))
        user_id = self.current_user.get("ma_nguoi_dung", 0) if self.current_user else 0
        if self.task5_server_enabled and user_id > 0:
            question_id = question.get("id")
            if question_id is None:
                self.notify("Câu hỏi cache chưa có mã server; cần tải bộ câu hỏi từ API trước khi chấm.")
                return
            if getattr(self.data_service, "async_auth_enabled", False):
                import asyncio
                self._deduction_context = (scene.question_index, choice, user_id)
                self._deduction_task = asyncio.create_task(self.data_service.submit_answer_async(str(question_id), choice, elapsed))
                return
            try:
                response = self.data_service.submit_answer(str(question_id), choice, elapsed)
            except Exception as exc:
                self.notify(f"Chưa chấm được đáp án: {exc}")
                return
            self.apply_deduction_response(response, choice)
        else:
            correct = choice == question["answer"]
            if correct:
                self.award_answer(True, elapsed)
            self._deduction_answer_scored = True
            self.handle_deduction_result(scene.choose(choice))
            self._deduction_answer_scored = False

    def apply_deduction_response(self, response, choice):
        """Chỉ tổng điểm server mới được áp dụng trong phiên API."""
        self.scoring_engine.total_score = int(response["total_score"])
        if "correct_streak" in response:
            self.scoring_engine.correct_streak = max(0, int(response["correct_streak"]))
        elif not response.get("correct"):
            self.scoring_engine.correct_streak = 0
        self.last_score_delta = int(response.get("points_awarded", 0))
        if hasattr(self, "deduction_scene") and self.deduction_scene:
            self.deduction_scene.last_score_delta = self.last_score_delta
        self._sync_score_views()
        if not response["correct"]:
            self.deduction_scene.last_answer_correct = False
            self.deduction_scene.feedback = response.get("explanation", "Chưa chính xác.")
            self.data_service.prepare_question(self.deduction_scene.questions[self.deduction_scene.question_index]['id'])
            if getattr(self.data_service, "async_auth_enabled", False) is True and getattr(self, "_review_refresh_task", None) is None:
                import asyncio
                self._review_refresh_task = asyncio.create_task(self.data_service.refresh_reviews_async())
            return
        # Không để đáp án cache khác DB quyết định kết quả sau khi server đã chấm.
        question = self.deduction_scene.questions[self.deduction_scene.question_index]
        previous = question.get("answer")
        previous_explanation = question.get("explanation")
        question["answer"] = choice
        question["explanation"] = response.get("explanation", "")
        try:
            self._deduction_answer_scored = True
            self.handle_deduction_result(self.deduction_scene.choose(choice))
        finally:
            if previous is None:
                question.pop("answer", None)
            else:
                question["answer"] = previous
            if previous_explanation is None:
                question.pop("explanation", None)
            else:
                question["explanation"] = previous_explanation
            self._deduction_answer_scored = False

    def _request_quest_confirmation(self, location):
        if not location or getattr(self, '_quest_confirmed', False) or not self.task5_server_enabled or not self.current_user or self.current_user.get('ma_nguoi_dung',0) <= 0:
            return False
        if getattr(self, '_quest_task', None) is not None:
            return True
        self.save_task4_progress(location)
        if getattr(self.data_service, 'async_auth_enabled', False):
            import asyncio
            self._quest_location = location
            self._quest_task = asyncio.create_task(self.data_service.complete_quest_async(location['id'],location['name'],location.get('end',1914)))
            self.notify('Đang chờ máy chủ xác nhận nhiệm vụ…')
            return True
        try:
            response = self.data_service.complete_quest(location['id'],location['name'],location.get('end',1914))
            self._finish_confirmed_quest(location,response)
        except Exception as exc:
            self.notify(f'Nhiệm vụ chưa được xác nhận: {exc}')
            self.deduction_scene.finished = False
        return True

    def _finish_confirmed_quest(self, location, response):
        self.scoring_engine.total_score = int(response['total_score'])
        bonus = int(response.get('bonus', 0))
        total_added = max(0, int(getattr(self, 'last_score_delta', 0))) + bonus
        self.last_score_delta = total_added
        if hasattr(self, "deduction_scene") and self.deduction_scene:
            self.deduction_scene.last_score_delta = total_added
            self.deduction_scene.last_answer_correct = True
        self._sync_score_views()
        # Chỉ cập nhật trạng thái sau response thành công, không phụ thuộc scene hiện hành.
        self.completed.add(location['name'])
        self.quest_manager.completed.add(location['name'])
        self.quest_manager._refresh_unlocks()
        self.map_scene.completed = self.completed
        self.notice = ""
        self.notice_until = 0

    def handle_deduction_result(self, result):
        if result == "completed":
            location = self.deduction_scene.location
            if self._request_quest_confirmation(location):
                return
            if location and location["name"] not in self.completed:
                self.quest_manager.record_quiz_answer(location, self.deduction_scene.last_answer_correct)
                self.save_task4_progress(location)
                self.deduction_scene.last_answer_recorded = self.deduction_scene.last_answer_correct
                if not self.quest_manager.complete(location):
                    self.notify("Chưa đủ điều kiện hoàn thành quest. Hãy kiểm tra manh mối và quiz.")
                    return
                self.completed.add(location["name"])
                if self.task5_server_enabled and self.current_user and self.current_user.get("ma_nguoi_dung", 0) > 0:
                    try:
                        remote = self.data_service.complete_quest(
                            location.get("id", 1),
                            location.get("display_name", location["name"]),
                            max(location.get("end", 1914), self.map_scene.selected_year),
                        )
                        self.scoring_engine.total_score = int(remote["total_score"])
                        self.last_score_delta = int(remote.get("bonus", 0))
                        self._sync_score_views()
                    except Exception as exc:
                        self.notify(f"Không đồng bộ được quest lên API: {exc}")
                else:
                    self.award_fixed_points(30)
                self.deduction_scene.score = self.score
                self.deduction_scene.last_score_delta = 30
                self.map_scene.score = self.score
                self.map_scene.completed = self.completed
                self.quest_manager._refresh_unlocks()
                self.save_task4_progress(location)

            # Tìm địa điểm tiếp theo vừa được mở khóa
            next_loc = None
            if location and location.get("name") == "Ba Dinh":
                next_loc = next((l for l in self.game_data["locations"] if l["name"] == "Dien Bien Phu"), None)
            if not next_loc:
                for loc in self.game_data["locations"]:
                    if loc["name"] not in self.completed and self.map_scene.status(loc) != "locked":
                        next_loc = loc
                        break

            if next_loc:
                self.map_scene.selected_location = next_loc
                self.map_scene.selected_year = next_loc.get("start", self.map_scene.selected_year)
                next_name = next_loc.get("display_name", next_loc["name"])
                self.notify(f"Hoàn thành! +30 điểm | Đã mở khóa: {next_name}!")
            else:
                self.notify(f"Hoàn thành xuất sắc! +30 điểm | Tổng điểm: {self.score}")

            # Đồng bộ tiến độ và điểm số vào bảng `tien_do_choi` trong MySQL
            user_id = self.current_user.get("ma_nguoi_dung", 0) if self.current_user else 0
            if user_id > 0:
                try:
                    game_data_service = self.data_service
                    loc_id = next_loc.get("id", location.get("id", 1)) if next_loc else location.get("id", 1)
                    year = max(location.get("end", 1914), next_loc.get("start", 1914) if next_loc else 1914)
                    game_data_service.sync_user_progress(
                        user_id=user_id,
                        current_loc_id=loc_id,
                        max_year=year,
                        score=self.score,
                        completed_set=self.completed
                    )
                except Exception as e:
                    print(f"Lỗi khi lưu tiến trình: {e}")
        elif result == "correct_question":
            location = self.deduction_scene.location
            if location and location["name"] not in self.completed:
                if not getattr(self, "_deduction_answer_scored", False):
                    self.award_answer(True, 30)
                self.deduction_scene.score = self.score
                self.deduction_scene.last_score_delta = 30
                self.map_scene.score = self.score
                self.notify(f"Chính xác! +30 điểm | Điểm hiện tại: {self.score}")
        elif result is None and self.deduction_scene.last_answer_correct is not None:
            # Ghi nhận câu trả lời sai vào Hệ thống Ôn tập Task 5
            if self.deduction_scene.last_answer_correct is False:
                loc = self.deduction_scene.location
                if loc:
                    q_idx = min(self.deduction_scene.question_index, len(self.deduction_scene.questions) - 1)
                    curr_q = self.deduction_scene.questions[q_idx]
                    self.last_score_delta = self.scoring_engine.record_wrong_once(f"deduct_{loc['name']}_{q_idx}")
                    self._sync_score_views()
                    self.review_manager.record_mistake(
                        question_id=f"deduct_{loc['name']}_{q_idx}",
                        location_name=loc.get("display_name", loc["name"]),
                        question_text=curr_q["question"],
                        options=curr_q["options"],
                        correct_index=curr_q["answer"],
                        user_choice=self.deduction_scene.last_answer_choice,
                        explanation=curr_q.get("explanation", "Kiểm chứng tư liệu lịch sử."),
                        source_title=curr_q.get("source_title", "Nguồn chung: dữ liệu trò chơi"),
                        source_author=curr_q.get("source_author", "Chưa có thông tin"),
                        source_publisher=curr_q.get("source_publisher", "Chưa có thông tin"),
                        source_citation=curr_q.get("source_citation", "Nguồn chung: chưa có trích dẫn riêng")
                    )
            self.quest_manager.record_quiz_answer(
                self.deduction_scene.location,
                self.deduction_scene.last_answer_correct,
            )
            self.save_task4_progress(self.deduction_scene.location)
            self.deduction_scene.last_answer_recorded = self.deduction_scene.last_answer_correct
        elif result == "map":
            self.scene = "map"
            if not self.map_scene.selected_location or self.map_scene.selected_location["name"] in self.completed:
                for loc in self.game_data["locations"]:
                    if loc["name"] not in self.completed and self.map_scene.status(loc) != "locked":
                        self.map_scene.selected_location = loc
                        self.map_scene.selected_year = loc.get("start", self.map_scene.selected_year)
                        break

    def handle_task4_quiz_answer(self, option_index):
        """Apply one answer and finish/save the integrated timeline quest."""
        if self.scene != "task4_quiz" or self.task4_quiz_index >= 3:
            return
        browser = self.task5_server_enabled and getattr(self.data_service, "async_auth_enabled", False)
        remote = getattr(self, "_browser_quiz_result", None)
        if browser and remote is None and self.current_user and self.current_user.get("ma_nguoi_dung", 0) > 0:
            if getattr(self, "_browser_quiz_task", None) is None:
                import asyncio
                question = self.task4_questions.questions[self.task4_quiz_index]
                elapsed = max(0.25, time.monotonic()-getattr(self, "_answer_started_at", time.monotonic()))
                self._browser_quiz_choice = option_index
                self._browser_quiz_task = asyncio.create_task(self.data_service.submit_answer_async("task4:"+str(question["id"]), option_index, elapsed))
                self.notify("Đang gửi đáp án…")
            return
        self._browser_quiz_result = None
        timer_key = ("task4", self.task4_quiz_index)
        elapsed = max(0.25, time.monotonic() - getattr(self, "_answer_started_at", time.monotonic()))
        # Online không chấm bằng đáp án trong WASM; kết quả chỉ từ response server.
        result = ({"correct": False, "explanation": "", "source": ""}
                  if self.task5_server_enabled else self.task4_questions.answer(self.task4_quiz_index, option_index))
        location = getattr(self, "current_timeline_location", None) or self.deduction_scene.location or self.investigation_scene.location
        if not location:
            location = next((loc for loc in self.game_data["locations"] if loc["name"] == "Pac Bo"), {"id": 4, "name": "Pac Bo", "end": 1945})

        q_data = self.task4_questions.questions[self.task4_quiz_index]
        task4_question_id = q_data.get("id", f"{location['name']}_q_{self.task4_quiz_index}")
        user_id = self.current_user.get("ma_nguoi_dung", 0) if self.current_user else 0
        if self.task5_server_enabled and user_id > 0:
            try:
                remote = remote if browser else self.data_service.submit_answer(f"task4:{task4_question_id}", option_index, elapsed)
                result["correct"] = bool(remote["correct"])
                result["explanation"] = remote.get("explanation", result.get("explanation", ""))
                result["source"] = remote.get("source", result.get("source", ""))
                self.scoring_engine.total_score = int(remote["total_score"])
                if "correct_streak" in remote:
                    self.scoring_engine.correct_streak = max(0, int(remote["correct_streak"]))
                elif not result["correct"]:
                    self.scoring_engine.correct_streak = 0
                self.last_score_delta = int(remote.get("points_awarded", 0))
                self._sync_score_views()
            except Exception as exc:
                self.notify(f"Chưa xác nhận đáp án; hãy thử lại: {exc}")
                return

        already_done = location["name"] in self.completed
        if not self.task5_server_enabled and not already_done and result["correct"]:
            self.award_answer(True, elapsed_seconds=elapsed, base_points=30)
        elif not (self.task5_server_enabled and result["correct"]):
            self.last_score_delta = 0

        self.map_scene.score = self.score
        self.deduction_scene.score = self.score
        if hasattr(self, "task4_scene"):
            self.task4_scene.score = self.score

        # Đồng bộ điểm ngay vào MySQL nếu người dùng đã đăng nhập và trả lời đúng lần đầu
        if user_id > 0 and result["correct"] and not already_done and not self.task5_server_enabled:
            try:
                game_data_service = self.data_service
                game_data_service.sync_user_progress(
                    user_id=user_id,
                    current_loc_id=location.get("id", 4),
                    max_year=max(self.current_user.get("max_year", 1914), location.get("end", 1945)),
                    score=self.score,
                    completed_set=self.completed
                )
            except Exception as e:
                pass

        # Nếu trả lời sai, tự động thêm vào phòng ôn tập Task 5
        if not result["correct"]:
            if not self.task5_server_enabled:
                self.last_score_delta = self.scoring_engine.record_wrong_once(
                    task4_question_id
                )
                self._sync_score_views()
            if not self.task5_server_enabled:
                self.review_manager.record_mistake(
                question_id=task4_question_id,
                location_name=location.get("display_name", location["name"]),
                question_text=q_data["question"],
                options=q_data["options"],
                correct_index=q_data["answer"],
                user_choice=option_index,
                explanation=result["explanation"],
                source_title=q_data.get("source", "Tài liệu Lịch sử chuẩn"),
                source_author="Viện Sử học / NXB Chính trị Quốc gia",
                source_publisher="NXB Chính trị Quốc gia Sự thật",
                source_citation=result.get("source", location.get("name", ""))
                )
        self.task4_feedback = (
            ("Chính xác! " if result["correct"] else "Chưa đúng. ")
            + result["explanation"] + " Nguồn: " + result["source"]
        )
        self.task4_quiz_index += 1
        if self.task4_quiz_index == 3:
            if self._request_quest_confirmation(location):
                return
            self.task4_machine.mark_quiz_completed()
            self.task4_machine.complete()
            self.quest_manager.clues_complete(location)
            self.quest_manager.record_quiz_answer(location, True)
            self.quest_manager.complete(location)
            self.completed.add(location["name"])
            self.map_scene.completed = self.completed
            self.quest_manager._refresh_unlocks()
            self.save_task4_progress(location)

            loc_label = getattr(self, "current_timeline_config", {}).get("event_label", location["name"]) if hasattr(self, "current_timeline_config") else location["name"]

            # Tìm địa điểm tiếp theo vừa được mở khóa (đặc biệt: Ba Đình sẽ mở thẳng Lòng chảo Điện Biên Phủ)
            next_loc = None
            if location.get("name") == "Ba Dinh":
                next_loc = next((l for l in self.game_data["locations"] if l["name"] == "Dien Bien Phu"), None)
            if not next_loc:
                for loc in self.game_data["locations"]:
                    if loc["name"] not in self.completed and self.map_scene.status(loc) != "locked":
                        next_loc = loc
                        break

            if next_loc:
                self.map_scene.selected_location = next_loc
                self.map_scene.selected_year = next_loc.get("start", self.map_scene.selected_year)
                next_name = next_loc.get("display_name", next_loc["name"])
                self.notify(f"Hoàn thành {loc_label}! +{self.task4_questions.score} điểm | Đã mở khóa: {next_name}!")
                self.task4_feedback += f" | Đã mở khóa {next_name}!"
            else:
                self.notify(f"Quest {loc_label} hoàn thành! +{self.task4_questions.score} điểm tri thức.")
                self.task4_feedback += f" | Quest {loc_label} hoàn thành!"

            user_id = self.current_user.get("ma_nguoi_dung", 0) if self.current_user else 0
            if user_id > 0:
                try:
                    game_data_service = self.data_service
                    target_loc = next_loc or location
                    loc_id = target_loc.get("id", location.get("id", 4))
                    year = max(location.get("end", 1945), target_loc.get("start", 1954), target_loc.get("end", 1954))
                    curr_max = self.current_user.get("max_year", 1914)
                    new_max_year = max(curr_max, year, 1954 if location.get("name") == "Ba Dinh" else 1945)
                    self.current_user["max_year"] = new_max_year
                    self.current_user["current_loc_id"] = loc_id
                    game_data_service.sync_user_progress(
                        user_id=user_id,
                        current_loc_id=loc_id,
                        max_year=new_max_year,
                        score=self.score,
                        completed_set=self.completed
                    )
                    print(f"[MySQL] Đã lưu hoàn thành {location['name']} và mở khóa {target_loc['name']} (năm {new_max_year})!")
                except Exception as e:
                    print(f"Lỗi lưu hoàn thành {location['name']} vào MySQL: {e}")

    def task4_save_payload(self):
        """Return Task 4 progress in the schema expected by a future FastAPI API."""
        from task4 import build_save_json
        quest_id = getattr(self, "current_timeline_config", {}).get("quest_id", "pac_bo_1941") if hasattr(self, "current_timeline_config") else "pac_bo_1941"
        return json.loads(build_save_json(
            quest_id, self.task4_machine, self.task4_inventory, self.task4_questions
        ))

    def draw_task4_quiz_mod(self):
        """Render the antique three-column investigation and history quiz screen."""
        bg, paper, light = (235, 222, 191), (247, 236, 207), (255, 249, 229)
        wood, copper, red, dark, green, gold = (91, 58, 38), (161, 105, 59), (139, 43, 39), (56, 43, 32), (57, 103, 70), (184, 128, 48)
        title_font = task5_font(23, bold=True)
        body = task5_font(17)
        bold = task5_font(16, bold=True)
        self.screen.fill(bg)

        def wrap(value, width, font=body):
            lines, current = [], ""
            for word in str(value).split():
                candidate = (current + " " + word).strip()
                if current and font.size(candidate)[0] > width:
                    lines.append(current); current = word
                else: current = candidate
            if current: lines.append(current)
            return lines[:4]

        def text(value, x, y, width, color=dark, font=body, max_lines=4):
            lines = wrap(value, width, font)
            for line in lines[:max_lines]:
                self.screen.blit(font.render(line, True, color), (x, y))
                y += font.get_linesize() + 3
            return y

        def panel(rect, caption):
            pygame.draw.rect(self.screen, wood, rect.inflate(8, 8), border_radius=14)
            pygame.draw.rect(self.screen, paper, rect, border_radius=12)
            pygame.draw.rect(self.screen, copper, rect, 2, border_radius=12)
            self.screen.blit(bold.render(caption, True, red), (rect.x + 15, rect.y + 13))

        header = pygame.Rect(28, 18, 1024, 88)
        pygame.draw.rect(self.screen, wood, header.inflate(8, 8), border_radius=14)
        pygame.draw.rect(self.screen, paper, header, border_radius=12)
        pygame.draw.rect(self.screen, copper, header, 2, border_radius=12)
        self.screen.blit(title_font.render("NHIỆM VỤ ĐIỀU TRA & MẢNH GHÉP", True, red), (50, 34))

        from scenes.base_scene import draw_flame_icon, draw_timer_icon, format_mmss
        elapsed = max(0.0, time.monotonic() - getattr(self, "_answer_started_at", time.monotonic())) if self.task4_quiz_index < 3 else 0.0
        timer_color = green if elapsed <= 30.0 else (165, 95, 35)
        timer_pill = pygame.Rect(515, 34, 115, 38)
        pygame.draw.rect(self.screen, light, timer_pill, border_radius=8)
        pygame.draw.rect(self.screen, timer_color, timer_pill, 2, border_radius=8)
        draw_timer_icon(self.screen, timer_pill.left + 20, timer_pill.centery, size=16, color=timer_color)
        self.screen.blit(bold.render(format_mmss(elapsed), True, timer_color), (timer_pill.left + 38, timer_pill.y + 10))

        streak = max(0, int(getattr(self.scoring_engine, "correct_streak", 0)))
        streak_pill = pygame.Rect(640, 34, 130, 38)
        streak_active = streak > 0
        pygame.draw.rect(self.screen, (255, 245, 226) if streak_active else light, streak_pill, border_radius=8)
        pygame.draw.rect(self.screen, (242, 92, 24) if streak_active else copper, streak_pill, 2, border_radius=8)
        draw_flame_icon(self.screen, streak_pill.left + 20, streak_pill.centery, size=20, active=streak_active)
        self.screen.blit(bold.render(f"Chuỗi: x{streak}", True, (195, 65, 18) if streak_active else dark), (streak_pill.left + 36, streak_pill.y + 10))

        self.screen.blit(bold.render(f"ĐIỂM SỐ: {self.score}", True, green), (795, 38))
        self.screen.blit(bold.render(f"MẢNH GHÉP: {self.task4_quiz_index}/3", True, dark), (895, 68))

        panel(pygame.Rect(28, 128, 286, 500), "MỤC TIÊU ĐIỀU TRA")
        text("Đối chiếu mảnh ghép và trả lời đủ câu hỏi để xác thực sự kiện lịch sử.", 48, 178, 245)
        location = getattr(self, "current_timeline_location", {}) or {}
        label = location.get("display_name", location.get("name", "Sự kiện lịch sử"))
        text(f"Sự kiện: {label}", 48, 260, 245, green, bold, max_lines=4)
        text("1. Đọc tư liệu và nhận diện mốc thời gian.", 48, 365, 245)
        text("2. Ghép đúng trình tự các mảnh chứng cứ.", 48, 425, 245)
        text("3. Gửi đáp án để nhận mảnh ghép tiếp theo.", 48, 485, 245)
        text("Trạng thái: đang xác thực", 48, 570, 245, red, bold)

        panel(pygame.Rect(330, 128, 390, 500), "MẢNH GHÉP / VĂN KIỆN")
        clues = list(self.task4_inventory.clues.values()) if getattr(self, "task4_inventory", None) else []
        for i in range(4):
            y = 205 + i * 88; rect = pygame.Rect(350, y, 350, 70)
            pygame.draw.rect(self.screen, light, rect, border_radius=8); pygame.draw.rect(self.screen, copper, rect, 1, border_radius=8)
            clue = clues[i] if i < len(clues) else None
            card_title = f"#{i + 1}: {clue.title if clue else 'Tư liệu lịch sử'}"
            detail = clue.detail if clue else "Tư liệu đang chờ xác thực."
            previous_clip = self.screen.get_clip()
            self.screen.set_clip(rect.inflate(-12, -6))
            next_y = text(card_title, 363, y + 5, 320, red, bold, max_lines=2)
            detail_font = task5_font(13)
            available = max(0, (rect.bottom - next_y - 3) // (detail_font.get_linesize() + 3))
            if available:
                detail_lines = wrap(detail, 320, detail_font)
                visible = detail_lines[:available]
                if len(detail_lines) > available:
                    visible[-1] = visible[-1].rstrip()
                    while visible[-1] and detail_font.size(visible[-1] + "...")[0] > 320:
                        visible[-1] = visible[-1][:-1]
                    visible[-1] += "..."
                for line in visible:
                    self.screen.blit(detail_font.render(line, True, dark), (363, next_y))
                    next_y += detail_font.get_linesize() + 3
            self.screen.set_clip(previous_clip)

        panel(pygame.Rect(736, 128, 316, 500), "CÂU HỎI TRẮC NGHIỆM")
        if self.task4_quiz_index < 3:
            question = self.task4_questions.questions[self.task4_quiz_index]
            text(f"Câu {self.task4_quiz_index + 1}/3", 755, 178, 270, red, bold)
            text(question["question"], 755, 205, 270, dark, bold, max_lines=4)
            for index, option in enumerate(question["options"][:4]):
                rect = pygame.Rect(755, 305 + index * 55, 278, 42)
                option_color = green if index == self.task4_selected_option else light
                pygame.draw.rect(self.screen, option_color, rect, border_radius=7); pygame.draw.rect(self.screen, copper, rect, 1, border_radius=7)
                text(f"{chr(65 + index)}. {option}", rect.x + 10, rect.y + 3, 258, light if index == self.task4_selected_option else dark, task5_font(14), max_lines=2)
            button = pygame.Rect(755, 540, 278, 42)
            pygame.draw.rect(self.screen, green, button, border_radius=8)
            self.screen.blit(bold.render("NHẬN MẢNH GHÉP", True, light), (790, 553))
        else:
            text("Nhiệm vụ hoàn thành!", 755, 190, 270, green, bold)
            text(label, 755, 225, 270, green, bold)
            text(f"Tổng điểm: {self.score}", 755, 350, 270)
            text("Đã xác thực câu hỏi và mở khóa tiến độ.", 755, 385, 270)
            pygame.draw.rect(self.screen, green, pygame.Rect(755, 540, 278, 42), border_radius=8)
            text("VỀ BẢN ĐỒ", 830, 550, 200, light, bold)
        text(self.task4_feedback or "Chọn A-D hoặc nhấn phím 1-4 để gửi câu trả lời.", 48, 645, 980, dark, body)

    def draw_task4_quiz(self):
        """Render the three-question review phase within the current scene manager."""
        self.screen.fill((245, 239, 220))
        font = task5_font(25, bold=True)
        score_font = task5_font(22, bold=True)
        bonus_font = task5_font(16, bold=True)
        body = task5_font(19)

        title_text = getattr(self, "current_timeline_config", {}).get("title", "ÔN TẬP SỬ LIỆU - PÁC BÓ 1941") if hasattr(self, "current_timeline_config") else "ÔN TẬP SỬ LIỆU - PÁC BÓ 1941"
        title = font.render(title_text, True, (180, 35, 45))
        self.screen.blit(title, (55, 40))

        # Khung hiển thị ĐIỂM SỐ đang có (cộng dồn sau mỗi câu đúng)
        score_box = pygame.Rect(780, 32, 215, 46)
        pygame.draw.rect(self.screen, (255, 255, 255), score_box, border_radius=10)
        pygame.draw.rect(self.screen, (45, 125, 80), score_box, 2, border_radius=10)
        score_text = score_font.render(f"Điểm : {self.score}", True, (45, 125, 80))
        self.screen.blit(score_text, score_text.get_rect(center=score_box.center))

        if getattr(self, "last_score_delta", 0) > 0 and self.task4_quiz_index > 0:
            plus_badge = bonus_font.render(f"+{self.last_score_delta}", True, (35, 155, 70))
            self.screen.blit(plus_badge, (score_box.right + 10, score_box.y + 12))

        loc_label = getattr(self, "current_timeline_config", {}).get("event_label", "Địa điểm") if hasattr(self, "current_timeline_config") else "Pác Bó"

        if self.task4_quiz_index < 3:
            question = self.task4_questions.questions[self.task4_quiz_index]
            self.screen.blit(body.render(f"Câu {self.task4_quiz_index + 1}/3 · +30 điểm/câu đúng", True, (50, 45, 40)), (60, 105))
            self.screen.blit(body.render(question["question"], True, (50, 45, 40)), (60, 155))
            for index, option in enumerate(question["options"]):
                rect = pygame.Rect(90, 220 + index * 72, 900, 54)
                pygame.draw.rect(self.screen, (255, 255, 255), rect, border_radius=8)
                pygame.draw.rect(self.screen, (210, 205, 195), rect, 2, border_radius=8)
                self.screen.blit(body.render(f"{chr(65 + index)}. {option}", True, (50, 45, 40)), (rect.x + 18, rect.y + 14))
        else:
            self.screen.blit(font.render(f"Quest {loc_label} Hoàn Thành! Đã Mở Khóa Vùng Tiếp Theo", True, (45, 125, 80)), (60, 140))
            self.screen.blit(body.render(f"Điểm bài quiz: {self.task4_questions.score}/90 điểm", True, (50, 45, 40)), (60, 195))
            self.screen.blit(body.render(f"Tổng điểm toàn game hiện có: {self.score} điểm", True, (180, 35, 45)), (60, 235))

            # Nút bấm Về bản đồ
            map_btn = pygame.Rect(60, 280, 320, 48)
            pygame.draw.rect(self.screen, (45, 125, 80), map_btn, border_radius=8)
            btn_txt = font.render("VỀ BẢN ĐỒ (ENTER)", True, (255, 255, 255))
            self.screen.blit(btn_txt, btn_txt.get_rect(center=map_btn.center))

        if self.task4_feedback:
            # Tự động chia dòng giải thích rõ ràng
            words = self.task4_feedback.split()
            lines = []
            cur = ""
            for w in words:
                cand = (cur + " " + w).strip()
                if body.size(cand)[0] < 960:
                    cur = cand
                else:
                    if cur:
                        lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
            y_fb = 535
            for fl in lines[:3]:
                fb_color = (45, 125, 80) if "Chính xác" in self.task4_feedback else (180, 35, 45)
                self.screen.blit(body.render(fl, True, fb_color), (60, y_fb))
                y_fb += 26

    # =================================================================
    # XU LY SU KIEN
    # =================================================================
    def logout_to_login(self):
        """End the account session and reset the login UI."""
        deduction = getattr(self, "_deduction_task", None)
        if deduction is not None:
            deduction.cancel()
            self._deduction_task = None
        task = getattr(self, "_browser_quiz_task", None)
        if task is not None:
            task.cancel()
            self._browser_quiz_task = None
        self._browser_quiz_result = None
        if self.review_scene.pending is not None:
            self.review_scene.pending[0].cancel()
            self.review_scene.pending = None
        if self.task5_server_enabled:
            self.data_service.logout()
        self.current_user = None
        self.scoring_engine = ScoringEngine()
        self.score = 0
        self.guest_session_id = uuid.uuid4().hex
        self.review_manager = ReviewManager(guest_id=self.guest_session_id, persistent=not self.task5_server_enabled)
        self.review_scene.review_manager = self.review_manager
        self.review_scene.scoring_engine = self.scoring_engine
        self.review_scene.retry_submitter = None
        self._sync_score_views()
        self.scene = "login"
        self.login_scene.reset_form()


    def handle_event(self, event):
        # Window lifecycle events must bypass fades and every scene/modal router.
        # run/run_async retain responsibility for pygame.quit() and shutdown.
        if event.type == pygame.QUIT:
            self.running = False
            return
        if self.scene == 'inventory_review':
            if event.type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP,pygame.MOUSEMOTION):
                width,height=self.display.get_size()
                scale=min(width/WIDTH,height/HEIGHT)
                pos=(int((event.pos[0]-(width-WIDTH*scale)/2)/scale),int((event.pos[1]-(height-HEIGHT*scale)/2)/scale))
                event=pygame.event.Event(event.type,{**event.dict,'pos':pos})
            result = self.inventory_review_scene.handle_event(event)
            if result == 'back':
                self.scene = getattr(self, 'scene_before_notebook', 'map')
            elif result == 'map':
                self.scene = 'map'
            # InventoryReviewScene đã tự toggle notebook.bookmarked (raw id + str id).
            # Không add lại ở đây: nếu không, nút "BỎ ĐÁNH DẤU" sẽ bị thêm lại ngay.
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_n and self.scene in ('map','investigation','review'):
            self.open_clue_notebook()
            return
        # Không chiếm ký tự q/Q của form; LoginScene tự kiểm tra focus nhập liệu.
        if event.type == pygame.KEYDOWN and key_is(event, "q") and self.scene != "login":
            self.running = False
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self.fullscreen = not self.fullscreen
            if self.fullscreen:
                self.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                self.window_size = self.display.get_size()
            else:
                self.window_size = parse_window_size()
                self.display = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
            return

        if self.transition_alpha > 100:
            return
        if event.type == pygame.VIDEORESIZE:
            # Không ép về canvas cũ; cho phép cửa sổ HD phóng to tự do.
            self.window_size = (max(640, event.w), max(360, event.h))
            if not self.fullscreen:
                self.display = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            display_size = self.display.get_size() if sys.platform == "emscripten" else self.window_size
            # UI giữ đúng tỉ lệ 1080x720; phần dư chỉ dành cho nền cửa sổ.
            scale = min(display_size[0] / WIDTH, display_size[1] / HEIGHT)
            offset_x = (display_size[0] - WIDTH * scale) / 2
            offset_y = (display_size[1] - HEIGHT * scale) / 2
            logical_pos = (
                max(0, min(WIDTH - 1, int((event.pos[0] - offset_x) / scale))),
                max(0, min(HEIGHT - 1, int((event.pos[1] - offset_y) / scale))),
            )
            event = pygame.event.Event(event.type, {**event.dict, "pos": logical_pos})
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.scene == "map" and pygame.Rect(586, 486, 180, 44).collidepoint(event.pos):
                self.logout_to_login()
                return
            if self.scene == "investigation" and pygame.Rect(1080, 200, 170, 44).collidepoint(event.pos):
                self.open_deduction()
                return
        if self.scene == "investigation" and event.type in (
                pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL):
            self.investigation_scene.handle_event(event)
            return
        # Atlas B is read-only and isolated from the quest state machine.
        if self.scene == "history_atlas":
            if self.history_atlas.handle_event(event) == "back":
                self.scene = "map"
            return
        if self.scene == "map" and (
            (event.type == pygame.KEYDOWN and event.key == pygame.K_m) or
            (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and
             pygame.Rect(586, 370, 180, 48).collidepoint(event.pos))
        ):
            from task3.map_b_atlas import HistoryAtlas
            self.history_atlas = HistoryAtlas()
            self.scene = "history_atlas"
            return
        if self.scene == "map" and (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and
            pygame.Rect(586, 428, 180, 48).collidepoint(event.pos)
        ):
            self.open_clue_notebook()
            return
        if self.scene == "investigation" and (
            event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and
            pygame.Rect(1080, 145, 170, 44).collidepoint(event.pos)
        ):
            self.open_clue_notebook()
            return

        # ---------------- MÀN HÌNH ĐĂNG NHẬP ----------------
        if self.scene == "login":
            result = self.login_scene.handle_event(event)
            if result and result.get("action") == "login_success":
                self.apply_user_session(result["user"], result["progress"])
            elif result and result.get("action") == "quit":
                self.running = False
            return

        # ---------------- TASK 5: REVIEW AND DISPLAY SETTINGS ----------------
        if self.scene == "settings":
            result = self.settings_scene.handle_event(event)
            if result == "back":
                self.scene = self.scene_before_settings
            elif isinstance(result, dict) and result.get("action") == "apply":
                self.apply_display_settings(result["resolution"], result["fullscreen"])
                self.scene = self.scene_before_settings
            return

        if self.scene == "review":
            if self.task5_server_enabled and event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                if getattr(self.data_service, "async_auth_enabled", False):
                    if getattr(self, "_review_refresh_task", None) is None:
                        import asyncio
                        self._review_refresh_task = asyncio.create_task(self.data_service.refresh_reviews_async())
                else:
                    try:
                        self.review_manager.questions = {
                            str(item["id"]): self.review_manager._to_question(str(item["id"]), item)
                            for item in self.data_service.get_review_items()
                        }
                    except Exception as exc:
                        self.notify(f"Không tải được câu ôn tập: {exc}")
            result = self.review_scene.handle_event(event)
            previous_score = self.score
            self._sync_score_views()
            if not self.task5_server_enabled and self.current_user and self.current_user.get("ma_nguoi_dung", 0) > 0 and previous_score != self.score:
                ok, message = self.data_service.sync_user_progress(
                    self.current_user["ma_nguoi_dung"], self.current_user.get("current_loc_id", 1),
                    self.current_user.get("max_year", 1914), self.score, self.completed)
                if not ok:
                    self.notify(f"Chưa lưu được điểm ôn tập: {message}")
            if result in ("map", "profile"):
                if result == "profile":
                    self._open_profile()
                else:
                    self.scene = "map"
            return

        if self.scene == "profile":
            res = self.profile_scene.handle_event(event)
            if res == "map":
                self.scene = "map"
            elif res == "review":
                self.review_scene.return_scene = "profile"
                self.review_scene.scoring_engine = self.scoring_engine
                self.scene = "review"
            return

        if self.scene == "leaderboard":
            if self.leaderboard_scene.handle_event(event) == "map":
                self.scene = "map"
            return

        # ---------------- HỘP XÁC NHẬN THOÁT ----------------
        if self.scene == "quit":
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self.handle_quit_result(self.quit_scene.handle_event(event))
            return

        # ---------------- BÀN PHÍM (CÁC MÀN HÌNH CHƠI) ----------------
        if event.type == pygame.KEYDOWN:
            # Cac phim chung
            if key_is(event, "q"):
                self.open_quit()
                return

            if event.key == pygame.K_ESCAPE:
                self.go_back()
                return

            if self.scene == "task4_timeline":
                self.task4_scene.handle_event(event)
                if self.task4_board.verified:
                    self.scene = "task4_quiz"
                    self.task4_feedback = "Timeline đúng! Bắt đầu 3 câu hỏi ôn tập."
                return

            if self.scene == "task4_quiz":
                if self.task4_quiz_index >= 3 and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE):
                    self.scene = "map"
                    if not self.map_scene.selected_location or self.map_scene.selected_location["name"] in self.completed:
                        for loc in self.game_data["locations"]:
                            if loc["name"] not in self.completed and self.map_scene.status(loc) != "locked":
                                self.map_scene.selected_location = loc
                                self.map_scene.selected_year = loc.get("start", self.map_scene.selected_year)
                                break
                    return
                if pygame.K_1 <= event.key <= pygame.K_4 and self.task4_quiz_index < 3:
                    self.handle_task4_quiz_answer(event.key - pygame.K_1)
                return

            # Đăng xuất tài khoản
            if key_is(event, "l") and self.scene == "map":
                self.logout_to_login()
                return

            # Mở phòng Ôn tập sử liệu (Task 5)
            if key_is(event, "r") and self.scene == "map":
                self.scene = "review"
                return

            if key_is(event, "b") and self.scene == "map":
                self.leaderboard_scene.refresh()
                self.scene = "leaderboard"
                return

            if key_is(event, "d"):
                self.open_deduction()
                return

            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.scene == "map":
                self.open_investigation()
                return

            # Cac phim rieng theo tung man hinh
            if self.scene == "investigation":
                self.investigation_scene.handle_event(event)
                self.sync_task4_clues()
            elif self.scene == "deduction":
                self.handle_deduction_event(event)
            return

        # Du phong: TEXTINPUT
        if event.type == getattr(pygame, "TEXTINPUT", None):
            typed = event.text.lower()
            if typed == "q":
                self.open_quit()
            elif typed in ("d", "đ"):
                self.open_deduction()
            elif typed == "l" and self.scene == "map":
                self.logout_to_login()
            return

        # ---------------- CHUỘT ----------------
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.scene == "map":
                result = self.map_scene.handle_event(event)
                if result == "leaderboard":
                    self._open_leaderboard()
                elif result == "profile":
                    self._open_profile()
                elif result == "settings":
                    self.scene_before_settings = "map"
                    if not self.fullscreen and self.window_size in self.settings_scene.RESOLUTIONS:
                        self.settings_scene.resolution = self.window_size
                    self.settings_scene.fullscreen = self.fullscreen
                    self.scene = "settings"
                elif result == "explore":
                    self.open_investigation()
            elif self.scene == "investigation":
                result = self.investigation_scene.handle_event(event)
                if result == "back":
                    self.scene = "map"
                self.sync_task4_clues()
            elif self.scene == "deduction":
                self.handle_deduction_event(event)
            elif self.scene == "task4_timeline":
                self.task4_scene.handle_event(event)
                if self.task4_board.verified:
                    self.scene = "task4_quiz"
                    self.task4_feedback = "Timeline đúng! Bắt đầu 3 câu hỏi ôn tập."
            elif self.scene == "task4_quiz":
                if self.task4_quiz_index >= 3:
                    self.scene = "map"
                    if not self.map_scene.selected_location or self.map_scene.selected_location["name"] in self.completed:
                        for loc in self.game_data["locations"]:
                            if loc["name"] not in self.completed and self.map_scene.status(loc) != "locked":
                                self.map_scene.selected_location = loc
                                self.map_scene.selected_year = loc.get("start", self.map_scene.selected_year)
                                break
                else:
                    answer_button = pygame.Rect(755, 540, 278, 42)
                    if answer_button.collidepoint(event.pos):
                        if self.task4_selected_option is not None:
                            self.handle_task4_quiz_answer(self.task4_selected_option)
                            self.task4_selected_option = None
                    else:
                        for index in range(4):
                            option_rect = pygame.Rect(755, 305 + index * 55, 278, 42)
                            if option_rect.collidepoint(event.pos):
                                self.task4_selected_option = index
                                break

        elif event.type == pygame.MOUSEMOTION and self.scene == "task4_timeline":
            self.task4_scene.handle_event(event)

        elif event.type == pygame.MOUSEBUTTONUP and self.scene == "task4_timeline":
            self.task4_scene.handle_event(event)
            if self.task4_board.verified:
                self.scene = "task4_quiz"
                self.task4_feedback = "Timeline đúng! Bắt đầu 3 câu hỏi ôn tập."

        elif event.type == pygame.MOUSEMOTION:
            if self.scene == "map":
                self.map_scene.handle_event(event)

        elif event.type == pygame.MOUSEBUTTONUP:
            if self.scene == "map":
                self.map_scene.handle_event(event)

    # =================================================================
    # VE GIAO DIEN
    # =================================================================
    def draw_hint(self, text, x, y):
        hint = self.hint_font.render(text, True, (50, 45, 40))
        self.screen.blit(hint, (x, y))

    def sync_task4_clues(self):
        """Keep collected clue IDs in Task 4 state in sync with the scene."""
        location = self.investigation_scene.location
        if not location:
            return
        data = self.investigation_scene.investigation_data.get(location["name"], {})
        required_ids = [clue["id"] for clue in data.get("clues", [])]
        previous_clues = set(self.quest_manager.collected_clues.get(location["name"], set()))
        before = set(self.quest_manager.collected_clues.get(location["name"], set()))
        if self.task5_server_enabled and self.current_user and self.current_user.get("ma_nguoi_dung", 0) > 0:
            pending = getattr(self, '_pending_clue_ids', set())
            for clue_id in set(self.investigation_scene.collected_clues) - previous_clues - pending:
                clue = next((item for item in data.get('clues', []) if str(item.get('id')) == str(clue_id)), None)
                if clue is None:
                    self.investigation_scene.collected_clues.discard(clue_id)
                    self.notify('Manh mối không có trong dữ liệu chính thức API.')
                    continue
                if getattr(self.data_service, 'async_auth_enabled', False):
                    import asyncio
                    pending.add(clue_id)
                    task = asyncio.create_task(self.data_service.collect_clue_async(location['id'], clue_id, clue.get('name', '')))
                    self._pending_clue_tasks[task] = (location, clue_id)
                else:
                    try:
                        self.data_service.collect_clue(location['id'], clue_id, clue.get('name', ''))
                    except Exception as exc:
                        self.investigation_scene.collected_clues.discard(clue_id)
                        self.notify(f'Chưa lưu được manh mối: {exc}')
                        continue
                    self.quest_manager.collect_clue(location, clue_id, required_ids)
            # Không merge vào state/không cho mở suy luận khi request đang chờ server.
            self.investigation_scene.collected_clues.intersection_update(previous_clues | self.quest_manager.collected_clues.get(location['name'], set()))
            self._pending_clue_ids = pending
            return
        for clue_id in self.investigation_scene.collected_clues:
            self.quest_manager.collect_clue(location, clue_id, required_ids)
        self.investigation_scene.collected_clues.update(
            self.quest_manager.collected_clues.get(location["name"], set())
        )
        if self.quest_manager.collected_clues.get(location["name"], set()) != previous_clues:
            self.save_task4_progress(location)
        newly_collected = self.quest_manager.collected_clues.get(location["name"], set()) - before
        if newly_collected:
            self.notify(f"Hoàn thành mục tiêu nhiệm vụ! Đã nhận {len(newly_collected)} manh mối.")

    def restore_task4_progress(self):
        """Restore per-location clue collection and quiz attempts after login."""
        for location in self.game_data["locations"]:
            data = self.investigation_scene.investigation_data.get(location["name"], {})
            required_ids = [clue["id"] for clue in data.get("clues", [])]
            saved = self.quest_manager.export_location_progress(location)
            self.quest_manager.restore_location_progress(
                location, saved["clue_ids"], saved["quiz_attempts"], required_ids
            )

    def save_task4_progress(self, location):
        """Persist Task 4 state for signed-in users; guests remain local-only."""
        user_id = self.current_user.get("ma_nguoi_dung", 0) if self.current_user else 0
        if user_id <= 0 or not location:
            return
        progress = self.quest_manager.export_location_progress(location)
        game_data_service = self.data_service
        success, message = game_data_service.sync_task4_progress(
            user_id,
            location.get("id", 0),
            progress["clue_ids"],
            progress["quiz_attempts"],
        )
        if not success:
            print(f"Không lưu được tiến trình Task 4: {message}")

    def draw(self):
        if self.scene == 'inventory_review':
            self.inventory_review_scene.draw(self.screen)
        elif self.scene == "login":
            self.login_scene.draw(self.screen)

        elif self.scene == "map":
            self.map_scene.draw(self.screen, self.delta_time)
            atlas_button = pygame.Rect(586, 370, 180, 48)
            pygame.draw.rect(self.screen, (91, 58, 38), atlas_button, border_radius=8)
            label = self.hint_font.render("30 SỰ KIỆN (M)", True, (255, 249, 229))
            self.screen.blit(label, label.get_rect(center=atlas_button.center))
            bag_button = pygame.Rect(586, 428, 180, 48)
            pygame.draw.rect(self.screen, (57, 103, 70), bag_button, border_radius=8)
            pygame.draw.rect(self.screen, (212, 160, 23), bag_button, 2, border_radius=8)
            bag_label = self.hint_font.render("TÚI ĐỒ (N)", True, (255, 249, 229))
            self.screen.blit(bag_label, bag_label.get_rect(center=bag_button.center))
            logout_button = pygame.Rect(586, 486, 180, 44)
            pygame.draw.rect(self.screen, (175, 35, 45), logout_button, border_radius=8)
            logout_label = self.hint_font.render("Đăng xuất (L)", True, (255, 249, 229))
            self.screen.blit(logout_label, logout_label.get_rect(center=logout_button.center))
            self.draw_hint("ENTER: Điều tra | D: Suy luận | N: Túi đồ | R: Ôn tập | M: 30 sự kiện | L: Đăng xuất | Q: Thoát", 140, 678)

        elif self.scene == "history_atlas":
            self.history_atlas.draw(self.screen, self.delta_time)

        elif self.scene == "review":
            self.review_scene.location_labels = {
                loc["name"]: loc.get("display_name", loc["name"])
                for loc in self.game_data["locations"]
            }
            self.review_scene.draw(self.screen)

        elif self.scene == "settings":
            self.settings_scene.draw(self.screen)

        elif self.scene == "leaderboard":
            self.leaderboard_scene.draw(self.screen)

        elif self.scene == "profile":
            self.profile_scene.draw(self.screen)

        elif self.scene == "investigation":
            self.investigation_scene.draw(self.screen)
            bag_button = pygame.Rect(1080, 145, 170, 44)
            pygame.draw.rect(self.screen, (57, 103, 70), bag_button, border_radius=8)
            pygame.draw.rect(self.screen, (212, 160, 23), bag_button, 2, border_radius=8)
            bag_label = self.hint_font.render("TÚI ĐỒ (N)", True, (255, 249, 229))
            self.screen.blit(bag_label, bag_label.get_rect(center=bag_button.center))
            deduction_button = pygame.Rect(1080, 200, 170, 44)
            ready = self.investigation_scene.is_complete()
            pygame.draw.rect(self.screen, (57, 103, 70) if ready else (120, 110, 95), deduction_button, border_radius=8)
            deduction_label = self.hint_font.render("Suy luận (D)", True, (255, 249, 229))
            self.screen.blit(deduction_label, deduction_label.get_rect(center=deduction_button.center))
            self.draw_hint(
                "Chọn nhiệm vụ hoặc phím 1-9 | N: Túi đồ | D: Suy luận | ESC: Quay lại | Q: Thoát",
                170, 678
            )

        elif self.scene == "deduction":
            if not getattr(self.deduction_scene, "finished", False):
                self.deduction_scene.elapsed_seconds = max(
                    0.0, time.monotonic() - getattr(self, "_answer_started_at", time.monotonic())
                )
            self.deduction_scene.streak = max(0, int(getattr(self.scoring_engine, "correct_streak", 0)))
            self.deduction_scene.draw(self.screen)
            # Scene deduction đã có footer; không vẽ đè hướng dẫn timeline lên đó.

        elif self.scene == "task4_timeline":
            self.task4_scene.draw(self.screen)
            self.draw_hint("Kéo thả mảnh ghép | R: Đặt lại | ENTER: Kiểm tra | ESC: Quay lại", 100, 680)

        elif self.scene == "task4_quiz":
            self.draw_task4_quiz_mod()
            self.draw_hint("Chọn A-D bằng phím 1-4 hoặc chuột | ESC: quay lại", 300, 675)

        elif self.scene == "quit":
            self.quit_scene.draw(self.screen)

        # Thong bao ngan (hien vai giay)
        if self.notice and pygame.time.get_ticks() < self.notice_until:
            # Toast nằm trong dải an toàn giữa banner và nội dung, không che map/nút.
            notice = self.notice
            while notice and self.notice_font.size(notice)[0] > WIDTH - 160:
                notice = notice[:-1]
            if notice != self.notice:
                notice = notice.rstrip() + "…"
            image = self.notice_font.render(notice, True, (255, 255, 255))
            box = image.get_rect(center=(WIDTH // 2, 96))
            box.inflate_ip(24, 10)
            pygame.draw.rect(self.screen, (180, 35, 45), box, border_radius=10)
            pygame.draw.rect(self.screen, (212, 160, 23), box, 2, border_radius=10)
            self.screen.blit(image, image.get_rect(center=box.center))

        if self.transition_alpha > 0:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((20, 18, 16, int(self.transition_alpha)))
            self.screen.blit(overlay, (0, 0))
            self.transition_alpha = max(
                0.0, self.transition_alpha - self.transition_speed * self.delta_time
            )

        # Nền phủ toàn bộ cửa sổ, nhưng UI/chữ/khung chỉ scale đồng nhất.
        # Không dùng scale_x/scale_y riêng vì sẽ kéo giãn chữ khi resize.
        display_size = self.display.get_size() if sys.platform == "emscripten" else self.window_size
        scale = min(display_size[0] / WIDTH, display_size[1] / HEIGHT)
        scaled_size = (
            max(1, round(WIDTH * scale)),
            max(1, round(HEIGHT * scale)),
        )
        scaled = pygame.transform.smoothscale(self.screen, scaled_size)
        # Phần dư hai bên vẫn là nền game, không dùng nền đen/letterbox.
        # Nhờ vậy cửa sổ luôn phủ kín HD trong khi UI vẫn giữ đúng tỉ lệ.
        background_color = self.screen.get_at((0, 0))[:3]
        self.display.fill(background_color)
        offset = (
            (display_size[0] - scaled_size[0]) // 2,
            (display_size[1] - scaled_size[1]) // 2,
        )
        self.display.blit(scaled, offset)
        if self.task5_server_enabled and self.current_user:
            labels = {'queued':'Đang chờ lưu...', 'pending':'Đang lưu tiến độ...',
                      'confirmed':'Đã lưu thành công.', 'failed':'Không thể lưu tiến độ.',
                      'reconciling':'Đang kiểm tra lại dữ liệu trên máy chủ...'}
            state = getattr(self.data_service, 'save_state', 'confirmed')
            text = self.hint_font.render(labels.get(state, ''), True,
                                         (180,35,45) if state == 'failed' else (45,125,80))
            self.display.blit(text, (8, 8))
        pygame.display.flip()

    # =================================================================
    # VONG LAP CHINH
    # =================================================================
    def step(self):
        notebook_task=getattr(self,'_notebook_task',None)
        if notebook_task is not None and notebook_task.done():
            self._notebook_task=None
            try:
                self.notebook_scene.clues_list=list(notebook_task.result())
                if self.notebook_scene.clues_list:self.notebook_scene.set_current(0)
            except Exception as exc:
                self.notify(f'Chưa tải được Nhật ký Manh mối: {exc}')
        if not hasattr(self, '_pending_clue_tasks'):
            self._pending_clue_tasks = {}
            self._pending_clue_ids = set()
        for task, (location, clue_id) in list(self._pending_clue_tasks.items()):
            if task.done():
                self._pending_clue_tasks.pop(task, None)
                self._pending_clue_ids.discard(clue_id)
                try:
                    task.result()
                    self.quest_manager.collect_clue(location, clue_id)
                    self.investigation_scene.collected_clues.add(clue_id)
                    self.notify('Máy chủ đã lưu manh mối.')
                except Exception as exc:
                    self.investigation_scene.collected_clues.discard(clue_id)
                    self.notify(f'Chưa lưu được manh mối; hãy thử lại: {exc}')
        quest = getattr(self, '_quest_task', None)
        if quest is not None and quest.done():
            self._quest_task = None
            try:
                self._finish_confirmed_quest(self._quest_location,quest.result())
            except Exception as exc:
                self.notify(f'Nhiệm vụ chưa được xác nhận, thử lại sau: {exc}')
                self.deduction_scene.finished = False
        deduction_task = getattr(self, "_deduction_task", None)
        if deduction_task is not None and deduction_task.done():
            self._deduction_task = None
            index, choice, user_id = self._deduction_context
            try:
                response = deduction_task.result()
                if self.scene == "deduction" and self.current_user and self.current_user.get("ma_nguoi_dung") == user_id and self.deduction_scene.question_index == index:
                    self.apply_deduction_response(response, choice)
            except Exception as exc:
                self.notify(f"Chưa chấm được đáp án, hãy thử lại: {exc}")
        refresh = getattr(self, "_review_refresh_task", None)
        if refresh is not None and refresh.done():
            self._review_refresh_task = None
            try:
                items = refresh.result()
                self.review_manager.questions = {str(item["id"]): self.review_manager._to_question(str(item["id"]), item) for item in items}
            except Exception as exc:
                self.notify(f"Không tải được kho ôn tập: {exc}")
        quiz_task = getattr(self, "_browser_quiz_task", None)
        if quiz_task is not None and quiz_task.done():
            self._browser_quiz_task = None
            try:
                self._browser_quiz_result = quiz_task.result()
                if self.scene == "task4_quiz":
                    self.handle_task4_quiz_answer(self._browser_quiz_choice)
                else:
                    self._browser_quiz_result = None
            except Exception as exc:
                self.notify(f"Chưa gửi được đáp án, hãy thử lại: {exc}")
        self.review_scene.poll_pending()
        self.leaderboard_scene.poll_pending()
        if self.task5_server_enabled and getattr(self.data_service, "async_auth_enabled", False):
            if self.data_service.network_errors:
                self.notify(self.data_service.network_errors.pop(0))
            if self.current_user and not self.data_service.pending_operations:
                self.scoring_engine.total_score = self.data_service._progress["score"]
                self._sync_score_views()
        if self.scene == "login":
            authentication = self.login_scene.poll_auth_result()
            if authentication:
                self.apply_user_session(authentication["user"], authentication["progress"])
        # Đồng hồ bắt đầu lại khi chuyển câu, không gán thời gian cố định cho đáp án.
        if self.scene == "task4_quiz":
            key = (self.scene, self.task4_quiz_index)
        elif self.scene == "deduction":
            key = (self.scene, self.deduction_scene.question_index)
        else:
            key = (self.scene, None)
        if getattr(self, "_answer_timer_key", None) != key:
            self._answer_timer_key = key
            self._answer_started_at = time.monotonic()
            if self.task5_server_enabled and self.current_user and key[1] is not None:
                try:
                    question = (self.task4_questions.questions[key[1]] if key[0] == 'task4_quiz'
                                else self.deduction_scene.questions[key[1]])
                    qid = str(question['id'])
                    self.data_service.prepare_question(('task4:' if key[0] == 'task4_quiz' else '')+qid)
                except (IndexError, KeyError):
                    pass
                except Exception as exc:
                    self.notify(f'Chưa mở được phiên câu hỏi: {exc}')
        try:
            succeeded, result = self._data_queue.get_nowait()
        except queue.Empty:
            pass
        else:
            if succeeded:
                self._apply_loaded_game_data(result)
            else:
                print(f"Không tải được dữ liệu CSDL: {result}")

        self.delta_time = min(self.clock.tick(60) / 1000.0, 0.05)
        self.elapsed_time += self.delta_time
        if self.scene != self.previous_scene:
            self.previous_scene = self.scene
            self.transition_alpha = 150.0

        for event in pygame.event.get():
            self.handle_event(event)

        self.draw()

    async def run_async(self):
        """Vòng lặp desktop/web nhường event loop mỗi frame."""
        import asyncio
        while self.running:
            self.step()
            await asyncio.sleep(0)

        pygame.quit()
        if sys.platform != "emscripten":
            sys.exit()

    def run(self):
        while self.running:
            self.step()

        pygame.quit()
        if sys.platform != "emscripten":
            sys.exit()


async def main():
    game = Game()
    await game.run_async()


if __name__ == "__main__":
    import asyncio
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

