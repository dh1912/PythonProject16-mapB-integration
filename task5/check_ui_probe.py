"""Probe UI state via Playwright; no credentials/headers captured."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import json


def probe(build, output, channel):
    from playwright.sync_api import sync_playwright
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(build)))
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    result = dict(channel=channel, ui_state=None, errors=[], console=[], network=[], failed=[])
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
                # Poll readiness and UI state without simulating input.
                for _ in range(60):
                    page.wait_for_timeout(1000)
                    ready = page.evaluate('Boolean(window.task5GameReady)')
                    if ready:
                        break
                result['ready'] = page.evaluate('Boolean(window.task5GameReady)')
                result['ui_state'] = page.evaluate('JSON.parse(window.task5UiState || "{}")')
                result['canvas_size'] = page.locator('#canvas').bounding_box()
                output.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(output.with_suffix('.png')))
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: result.get(k) for k in ('channel', 'ready', 'ui_state', 'errors', 'canvas_size')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--channel', choices=['chromium', 'msedge'], default='chromium')
    args = parser.parse_args()
    probe(args.build, args.output, args.channel)


if __name__ == '__main__':
    main()