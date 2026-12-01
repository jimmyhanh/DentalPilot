import os
os.environ["DATABASE_URL"]="sqlite:///./test-dental-v2.db"
os.environ["COOKIE_SECURE"]="false"
os.environ["MFA_ENCRYPTION_KEY"]="AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
from fastapi.testclient import TestClient
from main import app, Base, engine
H={"origin":"http://localhost:3000","x-dental-request":"1"}
def test_isolation_and_roles():
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a, TestClient(app,headers=H) as b:
        for client,email in [(a,"a@example.com"),(b,"b@example.com")]:
            assert client.post("/register",json={"clinic":email,"email":email,"password":"test-password-123"}).status_code==201
        p=a.post("/patients",json={"display_name":"Synthetic"}); assert p.status_code==201
        id=p.json()["id"]
        assert b.get("/patients/"+id).status_code==404
        assert b.get("/patients").json()==[]
        assert b.put("/patients/"+id,json={"display_name":"Other"}).status_code==404
        assert a.post("/staff",json={"email":"staff@example.com","password":"test-password-123","role":"receptionist"}).status_code==201
        with TestClient(app,headers=H) as c:
            assert c.post("/login",json={"email":"staff@example.com","password":"test-password-123"}).status_code==200
            assert c.post("/patients/"+id+"/archive").status_code==403
            assert c.get("/audit").status_code==403
        assert a.post("/patients/"+id+"/archive").status_code==200
        assert a.get("/patients").json()==[]
        assert a.post("/patients/"+id+"/restore").status_code==200
        assert a.post("/logout").status_code==200
        assert a.get("/patients").status_code==401
