from test_main import H,app,Base,engine
from fastapi.testclient import TestClient
def test_release_guards(monkeypatch):
    Base.metadata.drop_all(engine)
    monkeypatch.setenv("ENFORCE_ENTITLEMENTS","true")
    with TestClient(app,headers=H) as a:
        creds={"email":"rc@example.com","password":"test-password-123"}
        assert a.post("/register",json={**creds,"clinic":"RC"}).status_code==201
        assert a.get("/cloud/entitlements").json()["portfolio_create"] is False
        assert a.post("/cloud/clinics",json={**creds,"name":"Child"}).status_code==403
        assert a.post("/account/recover",json={**creds,"new_password":"new-password-123","recovery_code":"x"*32}).status_code==401
        assert a.get("/health").headers["x-frame-options"]=="DENY"
        assert a.post("/cloud/webhook",json={}).status_code==503
