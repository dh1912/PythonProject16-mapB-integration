"""Real canvas login, HUD and account isolation on ephemeral SQLite."""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen


def probe(build: Path, output: Path, channel: str):
    from playwright.sync_api import sync_playwright
    root = build.parents[3]
    with tempfile.TemporaryDirectory(prefix='map-b-browser-') as directory:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        env = dict(os.environ, SQLITE_DB_PATH=str(Path(directory)/'browser.db'),
                   JWT_SECRET=secrets.token_urlsafe(48), PYTHONUTF8='1',
                   WEB_BUILD_DIR=str(build))
        with (output.parent / f'{channel}-server.log').open('w', encoding='utf-8') as log:
            server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'task5.server.app:app',
                                       '--host', '127.0.0.1', '--port', str(port)],
                                      cwd=root, env=env, stdout=log, stderr=log)
            try:
                for _ in range(100):
                    try:
                        urlopen(base + '/api/health', timeout=1).close()
                        break
                    except OSError:
                        time.sleep(.2)
                with sync_playwright() as pw:
                    options = {'channel': 'msedge'} if channel == 'msedge' else {}
                    browser = pw.chromium.launch(headless=True, **options)
                    try:
                        page = browser.new_page(viewport={'width': 1280, 'height': 900})
                        errors = []
                        page.on('pageerror', lambda e: errors.append(str(e)))
                        page.on('console', lambda m: log.write(m.text + '\n'))
                        accounts = []
                        for _ in range(2):
                            account = ('mapb_' + secrets.token_hex(5), secrets.token_urlsafe(18))
                            response = page.request.post(base + '/auth/register',
                                                         data=dict(username=account[0], password=account[1],
                                                                   fullname='Map B Acceptance'))
                            assert response.status == 201, response.text()
                            accounts.append(account)
                        page.goto(base + '/web/?acceptance=1', wait_until='domcontentloaded')
                        page.wait_for_timeout(8000)
                        page.mouse.click(640, 450)
                        page.wait_for_function('document.querySelector("#canvas").width > 0', timeout=30000)
                        page.wait_for_timeout(15000)
                        awaited = False
                        try:
                            page.wait_for_function('window.task5GameReady === true', timeout=90000)
                            awaited = True
                        except Exception:
                            page.wait_for_timeout(15000)
                        if not awaited:
                            try:
                                page.wait_for_function('window.task5GameReady === true', timeout=90000)
                                awaited = True
                            except Exception:
                                pass
                        if not awaited:
                            try:
                                page.screenshot(path=str(output / f'{channel}-failure.png'), full_page=True)
                            except Exception:
                                page.screenshot(path=str(output / f'{channel}-failure.png'))
                            (output / f'{channel}-failure.txt').write_text(
                                page.locator('body').inner_text() + '\n' + json.dumps(errors), encoding='utf-8')
                            raise RuntimeError('Pygbag runtime did not signal task5GameReady')
                        page.wait_for_timeout(1000)

                        def state():
                            return page.evaluate('JSON.parse(window.task5UiState || "{}")')

                        def click(x, y):
                            canvas = page.locator("#canvas")
                            box = canvas.bounding_box()
                            width, height = canvas.evaluate("c => [c.width, c.height]")
                            scale = min(width / 1280, height / 720)
                            ox, oy = (width - 1280 * scale) / 2, (height - 720 * scale) / 2
                            page.mouse.click(box["x"] + (ox + x * scale) * box["width"] / width,
                                             box["y"] + (oy + y * scale) * box["height"] / height)
                            page.wait_for_timeout(250)

                        def login(account):
                            click(640, 280)
                            assert state().get("username_length") == 0, state()
                            assert state().get("password_length") == 0, state()
                            print("Clean login form confirmed", flush=True)
                            page.keyboard.type(account[0], delay=40)
                            click(640, 355)
                            assert state().get("password_length") == 0, state()
                            page.keyboard.type(account[1], delay=40)
                            click(640, 432)
                            page.wait_for_function(
                                'const s=JSON.parse(window.task5UiState || "{}"); '
                                's.scene === "map" || s.scene === "inventory_review" || s.scene === "leaderboard"',
                                timeout=60000)
                            page.wait_for_timeout(2000)

                        login(accounts[0])
                        st0 = state()
                        assert st0['event_count'] == 30, st0
                        assert st0['physical_location_count'] == 19, st0
                        assert st0['score'] == 0
                        if st0['scene'] == 'inventory_review':
                            page.keyboard.press('Escape')
                            page.wait_for_timeout(500)
                            assert state()['scene'] == 'map', state()
                        if st0['scene'] == 'leaderboard':
                            page.keyboard.press('Escape')
                            page.wait_for_timeout(500)
                            assert state()['scene'] == 'map', state()
                        page.screenshot(path=str(output / f'{channel}-map.png'))
                        for key, scene in [('b', 'leaderboard'), ('r', 'review')]:
                            if scene == 'leaderboard':
                                click(1105, 51)
                            else:
                                page.keyboard.press(key)
                            page.wait_for_timeout(1000)
                            assert state()['scene'] == scene, state()
                            page.keyboard.press('Escape')
                            page.wait_for_timeout(500)
                        def wait_scene(expected):
                            page.wait_for_function("(s)=>JSON.parse(window.task5UiState || '{}').scene===s",
                                                   arg=expected, timeout=12000)
                            page.wait_for_timeout(850)
                            print("Mouse scene:", expected, flush=True)
                            page.screenshot(path=str(output / f'{channel}-mouse-{expected}.png'))

                        for x, y, scene, bx, by in [
                            (1159, 51, 'profile', 1124, 64),
                            (1213, 51, 'settings', 105, 47),
                            (670, 394, 'history_atlas', 129, 690),
                            (670, 450, 'inventory_review', 1156, 53),
                        ]:
                            click(x, y)
                            wait_scene(scene)
                            click(bx, by)
                            wait_scene('map')

                        # Use the official first event from the disposable test database.
                        import sqlite3
                        from contextlib import closing
                        content = page.request.get(base+'/game/content?campaign=map_b').json()
                        loc = content['locations'][0]
                        with closing(sqlite3.connect(Path(directory)/'browser.db')) as db:
                            answer = db.execute('SELECT answer FROM map_b_questions WHERE event_id=?',
                                                (loc['event_id'],)).fetchone()[0]
                        click(1010, 511)
                        wait_scene('investigation')
                        with page.expect_response(lambda r: r.url.endswith('/clues/collect'), timeout=15000) as clue_response:
                            click(400, 460)
                        assert clue_response.value.status == 200
                        page.wait_for_timeout(1200)
                        print("Mouse clue collection PASS", flush=True)
                        click(1165, 222)
                        wait_scene('deduction')
                        page.wait_for_function("JSON.parse(window.task5UiState || '{}').question_ready", timeout=15000)
                        with page.expect_response(lambda r: r.url.endswith('/quiz/submit'), timeout=15000) as wrong_response:
                            click(640, 324 + ((answer+1)%4)*65)
                        assert wrong_response.value.status == 200 and not wrong_response.value.json()['correct']
                        page.wait_for_timeout(1600)
                        with page.expect_response(lambda r: r.url.endswith('/quest/complete'), timeout=20000) as completion:
                            click(640, 324 + answer*65)
                        assert completion.value.status == 200 and completion.value.json()['bonus'] == 30
                        page.wait_for_function("JSON.parse(window.task5UiState || '{}').completed_count===1", timeout=15000)
                        score_after = state()['score']
                        assert score_after > 0
                        print("Mouse quest completion PASS, score:", score_after, flush=True)
                        page.screenshot(path=str(output / f'{channel}-mouse-completed.png'))
                        click(1045, 558)
                        wait_scene('map')
                        click(670, 508)
                        wait_scene('login')
                        assert state()['username_length'] == state()['password_length'] == 0, state()
                        login(accounts[0])
                        assert state()['completed_count'] == 1 and state()['score'] == score_after, state()
                        print("Mouse logout and progress restore PASS", flush=True)
                        page.keyboard.press('l')
                        page.wait_for_timeout(500)
                        assert state()['scene'] == 'login'
                        login(accounts[1])
                        assert state()['score'] == 0 and state()['completed_count'] == 0
                        page.reload(wait_until='domcontentloaded')
                        page.wait_for_function('window.task5GameReady === true', timeout=180000)
                        page.wait_for_timeout(1000)
                        assert state().get('scene') == 'login', state()
                        assert not errors, errors
                        result = dict(channel=channel, canvas=True, events=30, physical_locations=19,
                                      login=True, leaderboard=True, review=True, account_switch=True,
                                      refresh_to_login=True, errors=errors,
                                      scope='Not a full quiz or transaction fault matrix')
                        (output / f'{channel}.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
                        print(json.dumps(result))
                    finally:
                        browser.close()
            finally:
                server.terminate()
                server.wait(timeout=20)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--channel', choices=('msedge', 'chromium'), default='chromium')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = root / 'data/map-b-acceptance'
    output.mkdir(exist_ok=True)
    probe(root / 'build' / 'web-source' / 'build' / 'web', output, args.channel)


if __name__ == '__main__':
    main()