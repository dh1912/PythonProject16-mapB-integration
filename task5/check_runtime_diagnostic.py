"""Bounded real browser runtime probe; writes no credentials, headers or DB data."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time


def probe(build, output, channel, headed):
    from playwright.sync_api import sync_playwright
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(build)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    result = dict(channel=channel, headed=headed, console=[], exceptions=[], network=[], failed=[])
    try:
        with sync_playwright() as pw:
            options = dict(channel='msedge') if channel == 'msedge' else {}
            browser = pw.chromium.launch(headless=not headed, **options)
            try:
                page = browser.new_page(viewport=dict(width=1280, height=900))
                page.on('console', lambda m: result['console'].append(dict(type=m.type, text=m.text)))
                page.on('pageerror', lambda e: result['exceptions'].append(str(e)))
                page.on('requestfailed', lambda r: result['failed'].append(dict(url=r.url, failure=r.failure)))
                page.on('response', lambda r: result['network'].append(dict(url=r.url, status=r.status, mime=r.headers.get('content-type'))))
                page.goto(f'http://127.0.0.1:{server.server_port}/?acceptance=1', wait_until='domcontentloaded')
                for tick in range(30):
                    page.wait_for_timeout(1000)
                    if tick in (8, 16):
                        page.mouse.click(640, 450)
                    if page.evaluate('Boolean(window.task5GameReady || window.minimalReady)'):
                        break
                result['ready'] = page.evaluate('Boolean(window.task5GameReady || window.minimalReady)')
                if not result['ready']:
                    page.evaluate('''() => Module.PyRun_SimpleString("exec(\"try:\\n from task5.api_game_data_service import ApiGameDataService\\nexcept BaseException:\\n import traceback\\n from pathlib import Path\\n Path('/tmp/api-import-error.txt').write_text(traceback.format_exc())\")")''')
                    page.wait_for_timeout(1000)
                    result['api_import_error'] = page.evaluate('''() => {try {return Module.FS.readFile('/tmp/api-import-error.txt',{encoding:'utf8'});}catch(e){return String(e);}}''')
                result['js_state'] = page.evaluate('''() => ({
                    module: typeof Module, python: typeof python, browserfs: typeof BrowserFS,
                    ume: window.MM && window.MM.UME,
                    module_keys: typeof Module === 'object' ? Object.keys(Module).filter(k=>/run|FS|python|print/i.test(k)) : [],
                    python_keys: typeof python === 'object' ? Object.keys(python) : [],
                    terminal: typeof term === 'object' && term.buffer ? Array.from({length:term.buffer.active.length},(_,i)=>term.buffer.active.getLine(i).translateToString()).join('\\n') : null
                })''')
                # Runtime stack introspection, not gameplay/readiness manipulation.
                code = "import sys,asyncio,traceback,json; from pathlib import Path; Path('/tmp/probe.txt').write_text(json.dumps({'exception': ''.join(traceback.format_exception(getattr(sys,'last_exc',None))) if getattr(sys,'last_exc',None) else repr(getattr(sys,'last_value',None)), 'tasks': [str(t) for t in asyncio.all_tasks()], 'modules': list(sys.modules), 'cwd':str(Path.cwd()), 'files': [str(p) for p in Path('/data/data').rglob('main.py')]}))"
                result['python_probe'] = page.evaluate('''code => {
                    const m = typeof Module === 'object' ? Module : window.python;
                    if (!m || !m.PyRun_SimpleString) return 'No PyRun_SimpleString';
                    m.PyRun_SimpleString(code);
                    try { return m.FS.readFile('/tmp/probe.txt', {encoding:'utf8'}); }
                    catch(e) { return String(e); }
                }''', code)
                page.wait_for_timeout(2000)
                result['python_probe_after_wait'] = page.evaluate('''() => {
                    try { return Module.FS.readFile('/tmp/probe.txt', {encoding:'utf8'}); }
                    catch(e) { return String(e); }
                }''')
                result['filesystem'] = page.evaluate('''() => {
                    const fs=Module.FS;
                    const walk = p => { try { return fs.readdir(p); } catch(e) {return String(e);} };
                    return {tmp:walk('/tmp'), data:walk('/data/data'), root:walk('/')};
                }''')
                import_probe = "try:\n import game_desktop\nexcept BaseException:\n import traceback\n from pathlib import Path\n Path('/tmp/import-error.txt').write_text(traceback.format_exc())"
                page.evaluate('(code) => Module.PyRun_SimpleString(code)', import_probe)
                page.wait_for_timeout(1000)
                result['import_error'] = page.evaluate('''() => {try {return Module.FS.readFile('/tmp/import-error.txt',{encoding:'utf8'});}catch(e){return String(e);}}''')
                output.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(output.with_suffix('.png')))
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: result.get(k) for k in ('channel', 'headed', 'ready', 'js_state', 'python_probe')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--channel', choices=['chromium', 'msedge'], default='chromium')
    parser.add_argument('--headed', action='store_true')
    args = parser.parse_args()
    probe(args.build, args.output, args.channel, args.headed)


if __name__ == '__main__':
    main()