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
                            page.mouse.click(x, y)

                        def login(account):
                            click(640, 450)
                            page.keyboard.type(account[0], delay=40)
                            click(640, 535)
                            page.keyboard.type(account[1], delay=40)
                            click(640, 620)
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
                            page.keyboard.press(key)
                            page.wait_for_timeout(1000)
                            assert state()['scene'] == scene, state()
                            page.keyboard.press('Escape')
                            page.wait_for_timeout(500)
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
                        result = dict(channel=args.channel, canvas=True, events=30, physical_locations=19,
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