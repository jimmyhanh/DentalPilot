from test_main import H, app, Base, engine
from fastapi.testclient import TestClient
from mfa import code
import time
def test_treatment_mfa():
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a, TestClient(app,headers=H) as b:
        password="test-password-123"
        for client,email in [(a,"v8a@example.com"),(b,"v8b@example.com")]:
            assert client.post("/register",json={"clinic":email,"email":email,"password":password}).status_code==201
        id=a.post("/patients",json={"display_name":"Synthetic"}).json()["id"]
        c=a.put("/treatment/catalog",json={"code":"DEMO","description":"Example","fee":12345}).json()["id"]
        body={"items":[{"catalog_id":c,"tooth":8,"phase":"restorative","insurance":2345}]}
        assert b.post(f"/patients/{id}/plans",json=body).status_code==404
        p=a.post(f"/patients/{id}/plans",json=body).json()
        assert p["patient_portion"]==10000
        url=f"/patients/{id}/plans/{p['id']}/decision"
        assert a.post(url,json={"revision":0,"status":"consented","note":"demo"}).status_code==409
        assert a.post(url,json={"revision":0,"status":"reviewed","note":"demo"}).status_code==200
        assert a.post(url,json={"revision":0,"status":"consented","note":"demo"}).status_code==409
        assert a.post(url,json={"revision":1,"status":"consented","note":"demo"}).status_code==200
        secret=a.post("/mfa/setup",json={"password":password}).json()["secret"]
        step=int(time.time())//30
        assert a.post("/mfa/confirm",json={"password":password,"otp":code(secret,step-1)}).status_code==200
        assert a.get("/me").status_code==401
        credentials={"email":"v8a@example.com","password":password}
        assert a.post("/login",json=credentials).status_code==401
        assert a.post("/login",json={**credentials,"otp":code(secret,step)}).status_code==200
        assert a.post("/login",json={**credentials,"otp":code(secret,step)}).status_code==401

def test_migration_repeat():
    from migrate import upgrade
    from sqlalchemy import text
    upgrade();upgrade()
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM dental_schema_version WHERE version=8")).scalar()==1
