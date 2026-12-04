"""Full campaign E2E through real Pygbag canvas, disposable SQLite only."""
import json
import os
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
from task4.timeline_data import TIMELINE_QUEST_CONFIGS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "review-browser-acceptance"
OUT.mkdir(parents=True, exist_ok=True)

def main():
    with tempfile.TemporaryDirectory(prefix="full-browser-") as directory:
        dbpath = Path(directory) / "game.db"
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = dict(os.environ, SQLITE_DB_PATH=str(dbpath),
                   JWT_SECRET=secrets.token_urlsafe(48), PYTHONUTF8="1",
                   WEB_BUILD_DIR=str(ROOT / "build/web-source/build/web"))
        with (OUT / "server.log").open("w", encoding="utf-8") as log:
            server = subprocess.Popen([sys.executable, "-m", "uvicorn", "task5.server.app:app",
                                       "--host", "127.0.0.1", "--port", str(port)],
                                      cwd=ROOT, env=env, stdout=log, stderr=log)
            try:
                for _ in range(100):
                    try:
                        urlopen(base + "/api/health", timeout=1).close()
                        break
                    except OSError:
                        time.sleep(.2)
                else:
                    raise RuntimeError("Server startup failed")
                with sync_playwright() as p:
                    browser = p.chromium.launch(channel="msedge", headless=True)
                    try:
                        run(browser.new_page(viewport={"width": 1280, "height": 720}), base, dbpath)
                    finally:
                        browser.close()
            finally:
                server.terminate()
                server.wait(timeout=20)

def run(page, base, dbpath):
    result = {"completed": [], "timeline": [], "page_errors": [], "status": "RUNNING"}
    page.on("pageerror", lambda e: result["page_errors"].append(str(e)))
    def save():
        (OUT / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    def state():
        return page.evaluate("JSON.parse(window.task5UiState || '{}')")
    def xy(x, y):
        canvas = page.locator("#canvas")
        box = canvas.bounding_box()
        w, h = canvas.evaluate("c => [c.width,c.height]")
        scale = min(w / 1280, h / 720)
        return (box["x"] + ((w-1280*scale)/2+x*scale)*box["width"]/w,
                box["y"] + ((h-720*scale)/2+y*scale)*box["height"]/h)
    def click(x, y, wait=180):
        page.mouse.click(*xy(x,y))
        page.wait_for_timeout(wait)
    def scene(expected, timeout=15000):
        page.wait_for_function("(s)=>JSON.parse(window.task5UiState || '{}').scene===s",
                               arg=expected, timeout=timeout)
        page.wait_for_timeout(350)
    def count(n):
        page.wait_for_function("(n)=>JSON.parse(window.task5UiState || '{}').completed_count===n",
                               arg=n, timeout=15000)
    def enter(x,y,v):
        click(x,y)
        page.keyboard.type(v, delay=30)
    last_submit = 0
    def answer(i, timeline=False):
        nonlocal last_submit
        # Respect the existing 30/minute API quota; do not disable it.
        delay = 2.15 - (time.monotonic()-last_submit)
        if delay > 0:
            page.wait_for_timeout(delay*1000)
        if timeline:
            click(880,326+55*i)
        with page.expect_response(lambda r: r.url.endswith("/quiz/submit"), timeout=15000) as response:
            if timeline:
                click(890,560)
            else:
                click(640,324+65*i)
        last_submit = time.monotonic()
        r = response.value
        assert r.status == 200, (r.status, r.text())
        return r.json()
    user = "full_" + secrets.token_hex(5)
    password = "T" + secrets.token_hex(10)
    try:
        page.goto(base+"/web/?acceptance=1", wait_until="domcontentloaded")
        page.wait_for_function("window.task5GameReady===true", timeout=120000)
        page.wait_for_timeout(600)
        click(750,200)
        enter(500,260,user)
        enter(500,325,password)
        enter(500,390,"Full Campaign QA")
        with page.expect_response(lambda r: r.url.endswith("/auth/register"), timeout=15000) as reg:
            click(640,457)
        assert reg.value.status == 201, reg.value.status
        scene("map")
        result["registration"] = True
        print("REGISTER GUI PASS", flush=True)
        content = page.request.get(base+"/game/content?campaign=map_b").json()
        locations = content["locations"]
        assert len(locations)==30 and len(content["physical_locations"])==19
        for n, loc in enumerate(locations[:1], 1):
            name = loc["name"]
            print("START", n, name, loc.get("legacy_timeline"), flush=True)
            result["current"] = {"number":n,"name":name}
            save()
            # After returning from a completed quest the next unlocked event is selected.
            for _ in range(25):
                click(1010,511,350)
                if state().get("scene")=="investigation":
                    break
                page.wait_for_timeout(250)
            scene("investigation")
            clues = content["investigation_data"][name]["clues"]
            for i, clue in enumerate(clues):
                with page.expect_response(lambda r: r.url.endswith("/clues/collect"), timeout=12000) as resp:
                    click(400,460+i*62)
                assert resp.value.status==200, resp.value.text()
                page.wait_for_timeout(500)
            page.wait_for_timeout(450)
            click(1165,222)
            timeline = loc.get("legacy_timeline")
            if timeline:
                scene("task4_timeline")
                for i in range(4):
                    page.mouse.move(*xy(520,260+i*92))
                    page.mouse.down()
                    page.mouse.move(*xy(890,238+i*88), steps=8)
                    page.mouse.up()
                    page.wait_for_timeout(120)
                page.screenshot(path=str(OUT / f"timeline-{n:02d}.png"))
                # The shipped timeline has an Enter-only validation action.
                page.keyboard.press("Enter")
                scene("task4_quiz")
                for q in TIMELINE_QUEST_CONFIGS[timeline]["questions"]:
                    page.wait_for_timeout(450)
                    assert answer(q["answer"], timeline=True)["correct"]
                result["timeline"].append(n)
            else:
                scene("deduction")
                with closing(sqlite3.connect(dbpath)) as c:
                    correct = c.execute("SELECT answer FROM map_b_questions WHERE event_id=?",
                                        (loc["event_id"],)).fetchone()[0]
                page.wait_for_function("JSON.parse(window.task5UiState || '{}').question_ready", timeout=15000)
                if n==1:
                    assert not answer((correct+1)%4)["correct"]
                    page.wait_for_timeout(750)
                assert answer(correct)["correct"]
            count(n)
            current=state()
            result["completed"].append({"number":n,"id":loc["id"],"name":name,"score":current["score"],"timeline":bool(timeline)})
            print("COMPLETE",n,"/30", "score",current["score"],flush=True)
            page.screenshot(path=str(OUT / f"quest-{n:02d}.png"))
            save()
            if timeline:
                click(880,560)
            else:
                click(1045,558)
            scene("map")
        assert state()["completed_count"]==1
        click(1159,51)
        scene("profile")
        click(930,525)
        scene("review")
        page.screenshot(path=str(OUT/"review-before.png"))
        import io
        import pygame
        surface=pygame.image.load(io.BytesIO(page.screenshot()))
        # The review UI marks the correct choice with a green background.
        # Locate that displayed choice rather than calling the retry API directly.
        x,y=xy(1038,105)
        _,bottom=xy(1038,605)
        rows=[i for i in range(round(y),round(bottom))
              if tuple(surface.get_at((round(x),i)))[:3]==(220,242,222)]
        assert rows, "No visible correct review option"
        target_y=(rows[0]+rows[-1])/2
        def retry():
            with page.expect_response(lambda r:r.url.endswith("/review/retry"), timeout=15000) as response:
                page.mouse.click(*[xy(850,105)[0],target_y])
            assert response.value.status==200, response.value.text()
            page.wait_for_timeout(750)
            return response.value.json()
        first=retry()
        assert first["is_correct"] and first["points_awarded"]==15, first
        second=retry()
        assert second["is_correct"] and second["points_awarded"]==0, second
        result["review_reward"]=15
        result["duplicate_reward"]=0
        print("REVIEW MOUSE RETRY PASS +15; duplicate +0",flush=True)
        page.screenshot(path=str(OUT/"review-after.png"))
        click(985,41)
        scene("profile")
        click(1124,64)
        scene("map")
        score=state()["score"]
        click(670,508)
        scene("login")
        assert state()["username_length"]==state()["password_length"]==0
        enter(500,280,user)
        enter(500,355,password)
        click(640,432)
        scene("map")
        count(1)
        assert state()["score"]==score
        result["restore"] = True
        result["final_score"] = score
        with closing(sqlite3.connect(dbpath)) as c:
            result["integrity_check"] = c.execute("PRAGMA integrity_check").fetchone()[0]
        assert result["integrity_check"]=="ok"
        assert not result["page_errors"], result["page_errors"]
        result["status"]="PASS"
        page.screenshot(path=str(OUT/"final-map.png"))
        print("REVIEW ACCEPTANCE PASS",score,flush=True)
    except Exception as exc:
        result["status"]="FAIL"
        result["error"]=str(exc)
        try:
            result["last_ui"]=state()
            page.screenshot(path=str(OUT/"failure.png"))
        except Exception:
            pass
        print("FAIL",result["current"] if "current" in result else "startup",str(exc),flush=True)
        raise
    finally:
        save()

if __name__=="__main__":
    main()
