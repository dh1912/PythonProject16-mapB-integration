import os,sys,time,socket,subprocess,tempfile,secrets,sqlite3,json
from pathlib import Path
from urllib.request import urlopen
from contextlib import closing
out=Path("data/desktop-full-acceptance")
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix="desktop-qa-") as tmp:
    db=Path(tmp)/"qa.db"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    os.environ.update(SQLITE_DB_PATH=str(db),JWT_SECRET=secrets.token_urlsafe(48),TASK5_SERVER_ENABLED="1",API_URL=base,PYTHONUTF8="1")
    with (out/"server.log").open("w",encoding="utf-8") as log:
        server=subprocess.Popen([sys.executable,"-m","uvicorn","task5.server.app:app","--host","127.0.0.1","--port",str(port)],stdout=log,stderr=log,env=os.environ.copy())
        try:
            for _ in range(100):
                try:
                    urlopen(base+"/api/health",timeout=1).close()
                    break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError("Backend not ready")
            import pygame
            from main import Game
            sys.argv=["desktop-qa","--width","1280","--height","720"]
            game=Game()
            def until(pred, timeout=12):
                end=time.monotonic()+timeout
                while not pred():
                    if time.monotonic()>end:
                        raise AssertionError((game.scene,game.notice,game.login_scene.message))
                    game.step()
                for _ in range(12): game.step()
            def click(x,y):
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(x,y)))
                game.step()
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=(x,y)))
                game.step()
            def enter(x,y,value):
                click(x,y)
                for char in value:
                    pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=ord(char.lower()),unicode=char))
                    game.step()
            user="desktop_"+secrets.token_hex(4)
            pw="Test"+secrets.token_hex(8)
            until(lambda:game.online_content_ready and game.transition_alpha==0)
            click(750,200)
            enter(500,260,user);enter(500,325,pw);enter(500,390,"Desktop QA")
            click(640,457)
            until(lambda:game.scene=="map" and game.transition_alpha==0)
            assert len(game.game_data["locations"])==30
            print("DESKTOP REGISTER PASS",pygame.display.get_driver(),pygame.display.get_surface().get_size(),flush=True)
            from task4.timeline_data import TIMELINE_QUEST_CONFIGS
            locations=list(game.game_data["locations"])
            records=[]
            last_submit=0
            def answer_click(x,y):
                global last_submit
                while time.monotonic()-last_submit<2.15:
                    game.step()
                click(x,y)
                last_submit=time.monotonic()
            for n,loc in enumerate(locations,1):
                print("START",n,loc["name"],flush=True)
                until(lambda:game.scene=="map" and game.transition_alpha==0)
                end=time.monotonic()+25
                while game.scene=="map" and time.monotonic()<end:
                    click(1010,511)
                    for _ in range(15):game.step()
                until(lambda:game.scene=="investigation" and game.transition_alpha==0)
                assert game.investigation_scene.location["name"]==loc["name"]
                click(400,460)
                until(lambda:game.investigation_scene.is_complete())
                click(1165,222)
                timeline=loc.get("legacy_timeline")
                if timeline:
                    until(lambda:game.scene=="task4_timeline" and game.transition_alpha==0)
                    for i in range(4):
                        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(520,260+i*92)))
                        game.step()
                        pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION,pos=(890,238+i*88),rel=(370,-22),buttons=(1,0,0)))
                        game.step()
                        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP,button=1,pos=(890,238+i*88)))
                        game.step()
                    pygame.image.save(game.screen,str(out/f"timeline-{n:02d}.png"))
                    pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN,unicode="\r"))
                    until(lambda:game.scene=="task4_quiz" and game.transition_alpha==0)
                    for i,q in enumerate(TIMELINE_QUEST_CONFIGS[timeline]["questions"]):
                        click(880,326+55*q["answer"])
                        answer_click(890,560)
                        until(lambda:game.task4_quiz_index==i+1)
                else:
                    until(lambda:game.scene=="deduction" and game.transition_alpha==0)
                    with closing(sqlite3.connect(db)) as c:
                        answer=c.execute("SELECT answer FROM map_b_questions WHERE event_id=?",(loc["event_id"],)).fetchone()[0]
                    answer_click(640,324+65*answer)
                until(lambda:len(game.completed)==n)
                score=game.score
                records.append({"number":n,"id":loc["id"],"score":score,"timeline":bool(timeline)})
                (out/"result.json").write_text(json.dumps({"status":"RUNNING","completed":records}),encoding="utf-8")
                pygame.image.save(game.screen,str(out/f"quest-{n:02d}.png"))
                print("COMPLETE",n,"/30",score,flush=True)
                click(880,560) if timeline else click(1045,558)
                until(lambda:game.scene=="map" and game.transition_alpha==0)
            click(670,508)
            until(lambda:game.scene=="login" and game.transition_alpha==0)
            assert all(not b.text for b in (game.login_scene.input_login_user,game.login_scene.input_login_pass))
            enter(500,280,user);enter(500,355,pw);click(640,432)
            until(lambda:game.scene=="map" and game.transition_alpha==0)
            assert len(game.completed)==30 and game.score==score
            pygame.image.save(game.screen,str(out/"restored.png"))
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            game.step()
            assert not game.running
            pygame.quit()
            (out/"result.json").write_text(json.dumps({"status":"PASS","score":score,"completed":records,"restore":True,"quit":True}),encoding="utf-8")
            print("DESKTOP FULL CAMPAIGN PASS",score,flush=True)
        finally:
            server.terminate()
            server.wait(timeout=20)