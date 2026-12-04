import os,sys,time,socket,subprocess,tempfile,secrets,sqlite3,json
from pathlib import Path
from urllib.request import urlopen
from contextlib import closing
out=Path("data/desktop-runtime-acceptance")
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
            click(1010,511)
            until(lambda:game.scene=="investigation" and game.transition_alpha==0)
            click(400,460)
            until(lambda:game.investigation_scene.is_complete())
            print("DESKTOP CLUE PASS",flush=True)
            click(1165,222)
            until(lambda:game.scene=="deduction" and game.transition_alpha==0)
            with closing(sqlite3.connect(db)) as c:
                answer=c.execute("SELECT answer FROM map_b_questions WHERE event_id=80001").fetchone()[0]
            click(640,324+65*answer)
            until(lambda:len(game.completed)==1)
            score=game.score
            pygame.image.save(game.screen,str(out/"completed.png"))
            click(1045,558)
            until(lambda:game.scene=="map" and game.transition_alpha==0)
            click(670,508)
            until(lambda:game.scene=="login" and game.transition_alpha==0)
            assert all(not b.text for b in (game.login_scene.input_login_user,game.login_scene.input_login_pass))
            enter(500,280,user);enter(500,355,pw);click(640,432)
            until(lambda:game.scene=="map" and game.transition_alpha==0)
            assert len(game.completed)==1 and game.score==score
            pygame.image.save(game.screen,str(out/"restored.png"))
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            game.step()
            assert not game.running
            pygame.quit()
            (out/"result.json").write_text(json.dumps({"status":"PASS","score":score,"completed":1,"restore":True,"quit":True}),encoding="utf-8")
            print("DESKTOP GAMEPLAY PASS",score,flush=True)
        finally:
            server.terminate()
            server.wait(timeout=20)