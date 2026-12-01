from test_main import H, TestClient, app, Base, engine

def test_workspace():
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a, TestClient(app,headers=H) as b:
        for c,e in [(a,"chart1@example.com"),(b,"chart2@example.com")]:
            assert c.post("/register",json={"clinic":e,"email":e,"password":"test-password-123"}).status_code==201
        id=a.post("/patients",json={"display_name":"Demo"}).json()["id"]
        url=f"/patients/{id}/workspace"
        assert a.get(url).json()["teeth"]==[]
        chart={"teeth":[{"number":32,"surfaces":{"M":"restoration"}}],"perio":[{"number":32,"sites":{"MB":{"depth":4}}}],"annotations":[{"x":.5,"y":.5,"label":"Demo"}],"exam":{"notes":"Demo"}}
        assert a.put(url,json=chart).status_code==200
        assert a.get(url).json()["perio"][0]["sites"]["MB"]["depth"]==4
        assert b.get(url).status_code==404
        assert b.put(url,json=chart).status_code==404
        assert a.put(url,json={"teeth":[{"number":33}]}).status_code==422
        assert a.put(url,json={"teeth":[{"number":1},{"number":1}]}).status_code==422
        assert a.put(url,json={"annotations":[{"x":2,"y":0,"label":"Demo"}]}).status_code==422
        for role in ("assistant","receptionist"):
            email=role+"chart@example.com"
            assert a.post("/staff",json={"email":email,"password":"test-password-123","role":role}).status_code==201
            with TestClient(app,headers=H) as c:
                assert c.post("/login",json={"email":email,"password":"test-password-123"}).status_code==200
                assert c.get(url).status_code==(200 if role=="assistant" else 403)
                assert c.put(url,json=chart).status_code==403
        assert a.post(f"/patients/{id}/archive").status_code==200
        assert a.put(url,json=chart).status_code==409
