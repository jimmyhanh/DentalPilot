from test_main import H, TestClient, app, Base, engine
from vision import preprocess
def test_vision_and_history():
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a, TestClient(app,headers=H) as b:
        for c,e in [(a,"vision1@example.com"),(b,"vision2@example.com")]:
            assert c.post("/register",json={"clinic":e,"email":e,"password":"test-password-123"}).status_code==201
        id=a.post("/patients",json={"display_name":"Synthetic"}).json()["id"]
        url=f"/patients/{id}/vision"
        assert len(preprocess("bitewing_demo"))==8192
        assert a.get("/vision/fixtures/bitewing_demo").content.startswith(b"\\x89PNG")
        assert a.get("/vision/fixtures/unknown").status_code==404
        assert a.post(url,json={"case_id":"bitewing_demo","image":"bad"}).status_code==422
        assert a.post(url,json={"case_id":"bitewing_demo","provider":"yolo"}).status_code==503
        r=a.post(url,json={"case_id":"bitewing_demo"}); assert r.status_code==201
        data=r.json(); assert data["synthetic"] and len(data["findings"])==2
        review=url+"/"+data["id"]+"/review"
        assert b.get(url).status_code==404
        assert b.post(review,json={"decision":"rejected"}).status_code==404
        assert a.post(review,json={"decision":"accepted_for_research"}).status_code==200
        assert a.post(review,json={"decision":"rejected"}).status_code==409
        w=f"/patients/{id}/workspace"
        assert a.put(w,json={"exam":{"notes":"first"}}).status_code==200
        assert a.put(w,json={"revision":1,"exam":{"notes":"second"}}).status_code==200
        assert a.get(w+"/history").json()[0]["chart"]["exam"]["notes"]=="first"
        assert b.get(w+"/history").status_code==404
        assert a.post(f"/patients/{id}/archive").status_code==200
        assert a.post(url,json={"case_id":"bitewing_demo"}).status_code==409
