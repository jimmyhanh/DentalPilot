from test_main import H, TestClient, app, Base, engine
from main import attempts
import asyncio
import mind

def test_agents():
    for case in mind.CASES:
        result=asyncio.run(mind.execute(case))
        assert len(result["findings"])==6
        assert all(f["missing"] and f["conclusion"]=="No diagnosis established" for f in result["findings"])
        assert all(e["source"].startswith("fixture:"+case) for f in result["findings"] for e in f["evidence"])
    assert "emergency" in asyncio.run(mind.execute("urgent_demo"))["warnings"][-1]

def test_mind_and_revision():
    attempts.clear()
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a, TestClient(app,headers=H) as b:
        for c,e in [(a,"mind1@example.com"),(b,"mind2@example.com")]:
            assert c.post("/register",json={"clinic":e,"email":e,"password":"test-password-123"}).status_code==201
        assert a.post("/mind/runs",json={"case_id":"urgent_demo","patient":"bad"}).status_code==422
        response=a.post("/mind/runs",json={"case_id":"urgent_demo"})
        assert response.status_code==201
        rid=response.json()["id"]; url=f"/mind/runs/{rid}/review"
        assert b.get("/mind/runs").json()==[]
        assert b.post(url,json={"decision":"rejected"}).status_code==404
        assert a.post(url,json={"decision":"accepted_for_research"}).status_code==200
        assert a.post(url,json={"decision":"rejected"}).status_code==409
        for role in ("assistant","receptionist"):
            email=role+"mind@example.com"
            assert a.post("/staff",json={"email":email,"password":"test-password-123","role":role}).status_code==201
            with TestClient(app,headers=H) as c:
                assert c.post("/login",json={"email":email,"password":"test-password-123"}).status_code==200
                assert c.get("/mind/runs").status_code==403
                assert c.post("/mind/runs",json={"case_id":"urgent_demo"}).status_code==403
        pid=a.post("/patients",json={"display_name":"Synthetic"}).json()["id"]
        w=f"/patients/{pid}/workspace"
        assert a.get(w).json()["revision"]==0
        assert a.put(w,json={"revision":0}).json()["revision"]==1
        assert a.put(w,json={"revision":0}).status_code==409
        assert a.put(w,json={}).status_code==409
        assert a.put(w,json={"revision":1}).json()["revision"]==2
        assert a.get(w+"/history").json()[0]["chart"]["revision"]==1
    attempts.clear()

def test_secondary(monkeypatch):
    monkeypatch.setenv("MIND_DEEPSEEK_ENABLED","true")
    class Fake:
        def __init__(self,model): pass
        async def review(self,prompt): return "Mock critique"
    monkeypatch.setattr(mind,"OllamaProvider",Fake)
    result=asyncio.run(mind.execute("endo_demo",True))
    assert result["reviewer_status"]=="unverified_model_output"
    assert result["critique"]=="Mock critique"
