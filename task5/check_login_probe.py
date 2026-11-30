"""Probe login flow step-by-step in browser canvas."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import json
import secrets


def probe(build, output, channel):
    from playwright.sync_api import sync_playwright
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(build)))
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    result = dict(channel=channel, steps=[], errors=[], console=[], network=[], failed=[])
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, channel=channel if channel == 'msedge' else None)
            try:
                page = browser.new_page(viewport=dict(width=1280, height=900))
                page.on('pageerror', lambda e: result['errors'].append(str(e)))
                page.on('console', lambda m: result['console'].append(dict(type=m.type, text=m.text)))
                page.on('response', lambda r: result['network'].append(dict(url=r.url, status=r.status)))
                page.on('requestfailed', lambda r: result['failed'].append(dict(url=r.url)))
                page.goto(f'http://127.0.0.1:{server.server_port}/?acceptance=1', wait_until='domcontentloaded')
                # Wait for readiness
                for _ in range(60):
                    page.wait_for_timeout(1000)
                    if page.evaluate('Boolean(window.task5GameReady)'):
                        break
                result['ready'] = page.evaluate('Boolean(window.task5GameReady)')
                output.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(output.parent / (output.stem + '-0-login.png')))
                result['state_after_load'] = page.evaluate('JSON.parse(window.task5UiState || "{}")')
                result['canvas_box'] = page.locator('#canvas').bounding_box()
                # Try to click username field and type
                page.mouse.click(640, 450)
                page.wait_for_timeout(1000)
                page.keyboard.type('testuser_' + secrets.token_hex(4), delay=50)
                page.wait_for_timeout(1000)
                page.screenshot(path=str(output.parent / (output.stem + '-1-typed-user.png')))
                result['state_after_user'] = page.evaluate('JSON.parse(window.task5UiState || "{}")')
                page.mouse.click(640, 535)
                page.wait_for_timeout(1000)
                page.keyboard.type(secrets.token_urlsafe(16), delay=50)
                page.wait_for_timeout(1000)
                page.screenshot(path=str(output.parent / (output.stem + '-2-typed-pass.png')))
                result['state_after_pass'] = page.evaluate('JSON.parse(window.task5UiState || "{}")')
                page.mouse.click(640, 620)
                page.wait_for_timeout(3000)
                page.screenshot(path=str(output.parent / (output.stem + '-3-after-click.png')))
                result['state_after_click'] = page.evaluate('JSON.parse(window.task5UiState || "{}")')
                result['final_scene'] = result['state_after_click'].get('scene')
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: result.get(k) for k in ('channel', 'ready', 'steps', 'errors', 'state_after_user', 'state_after_pass', 'state_after_click', 'final_scene')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--channel', choices=['chromium', 'msedge'], default='chromium')
    args = parser.parse_args()
    probe(args.build, args.output, args.channel)


if __name__ == '__main__':
    main()