from test_main import H,app,Base,engine
from fastapi.testclient import TestClient
from cloud_security import encrypt_secret,decrypt_secret
def test_cloud():
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a, TestClient(app,headers=H) as b:
        for client,email in [(a,"cloud-a@example.com"),(b,"cloud-b@example.com")]:
            assert client.post("/register",json={"clinic":email,"email":email,"password":"test-password-123"}).status_code==201
        assert a.post("/cloud/clinics",json={"name":"Child","email":"child@example.com","password":"test-password-123"}).status_code==201
        assert len(a.get("/cloud/clinics").json())==2
        assert len(b.get("/cloud/clinics").json())==1
        assert a.get("/cloud/subscription").json()["tier"]=="free"
        assert a.post("/cloud/checkout",json={"tier":"professional"}).status_code==503
        assert a.get("/ready").status_code==200
        assert "dental_database_up 1" in a.get("/metrics").text
        value=encrypt_secret("EXAMPLE")
        assert "EXAMPLE" not in value and decrypt_secret(value)=="EXAMPLE"

def test_recovery():
    import time
    from mfa import code
    from cloud_security import Recovery
    from sqlalchemy.orm import Session
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a:
        password="test-password-123"
        creds={"email":"recover@example.com","password":password}
        assert a.post("/register",json={**creds,"clinic":"Recovery"}).status_code==201
        secret=a.post("/mfa/setup",json={"password":password}).json()["secret"]
        step=int(time.time())//30
        assert a.post("/mfa/confirm",json={"password":password,"otp":code(secret,step-1)}).status_code==200
        assert a.post("/login",json={**creds,"otp":code(secret,step)}).status_code==200
        codes=a.post("/mfa/recovery",json={"password":password,"otp":code(secret,step+1)}).json()["codes"]
        assert len(codes)==8
        with Session(engine) as s: assert s.get(Recovery,codes[0]) is None
        assert a.post("/login",json={**creds,"recovery_code":codes[0]}).status_code==200
        assert a.post("/login",json={**creds,"recovery_code":codes[0]}).status_code==401
