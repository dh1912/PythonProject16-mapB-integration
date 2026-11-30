"""Probe login flow with real uvicorn API, detailed step-by-step clicks."""
import argparse
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import json
from urllib.request import urlopen


def probe(build: Path, output: Path, channel: str):
    from playwright.sync_api import sync_playwright
    root = build.parents[3]
    with tempfile.TemporaryDirectory(prefix='map-b-api-probe-clicks-') as directory:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        import os
        env = dict(os.environ, SQLITE_DB_PATH=str(Path(directory)/'probe.db'),
                   JWT_SECRET=secrets.token_urlsafe(48), PYTHONUTF8='1',
                   WEB_BUILD_DIR=str(build))
        with (output.parent / 'api-probe-clicks-server.log').open('w', encoding='utf-8') as log:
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
                    browser = pw.chromium.launch(headless=True, channel=channel if channel == 'msedge' else None)
                    try:
                        page = browser.new_page(viewport=dict(width=1280, height=900))
                        errors = []
                        page.on('pageerror', lambda e: errors.append(str(e)))
                        page.on('console', lambda m: log.write(m.text + '\n'))
                        page.goto(base + '/web/?acceptance=1', wait_until='domcontentloaded')
                        for _ in range(60):
                            page.wait_for_timeout(1000)
                            if page.evaluate('Boolean(window.task5GameReady)'):
                                break
                        result = dict(channel=channel,
                                      ready=page.evaluate('Boolean(window.task5GameReady)'),
                                      errors=errors,
                                      ui_states=[],
                                      clicks=[])
                        output.parent.mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=str(output.parent / (output.stem + '-0-login.png')))

                        # Wait for username field to be focused
                        page.wait_for_timeout(2000)
                        result['focus_before_type'] = page.evaluate('document.activeElement.tagName')

                        result['clicks'].append('0-login')
                        result['ui_states'].append(page.evaluate('JSON.parse(window.task5UiState || "{}")'))

                        username = 'probe_' + secrets.token_hex(5)
                        password = secrets.token_urlsafe(16)
                        resp = page.request.post(base + '/auth/register',
                                                 data=dict(username=username, password=password,
                                                           fullname='Probe'))
                        result['register_status'] = resp.status

                        # Click username field
                        page.mouse.click(640, 450)
                        page.wait_for_timeout(1000)
                        page.keyboard.type(username, delay=50)
                        page.wait_for_timeout(1000)
                        page.screenshot(path=str(output.parent / (output.stem + '-1-typed-user.png')))
                        result['clicks'].append('1-typed-user')
                        result['ui_states'].append(page.evaluate('JSON.parse(window.task5UiState || "{}")'))

                        # Click password field
                        page.mouse.click(640, 535)
                        page.wait_for_timeout(1000)
                        page.keyboard.type(password, delay=50)
                        page.wait_for_timeout(1000)
                        page.screenshot(path=str(output.parent / (output.stem + '-2-typed-pass.png')))
                        result['clicks'].append('2-typed-pass')
                        result['ui_states'].append(page.evaluate('JSON.parse(window.task5UiState || "{}")'))

                        # Click login button
                        page.mouse.click(640, 620)
                        page.wait_for_timeout(5000)
                        page.screenshot(path=str(output.parent / (output.stem + '-3-after-login.png')))
                        result['clicks'].append('3-after-login')
                        result['ui_states'].append(page.evaluate('JSON.parse(window.task5UiState || "{}")'))
                        result['final_scene'] = result['ui_states'][-1].get('scene')
                        result['final_errors'] = errors
                        print(json.dumps(result))
                    finally:
                        browser.close()
            finally:
                server.terminate()
                server.wait(timeout=20)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--channel', choices=['chromium', 'msedge'], default='chromium')
    args = parser.parse_args()
    probe(args.build, args.output, args.channel)


if __name__ == '__main__':
    main()