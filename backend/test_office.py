from test_main import H, TestClient, app, Base, engine
def test_office():
    Base.metadata.drop_all(engine)
    with TestClient(app,headers=H) as a, TestClient(app,headers=H) as b:
        for c,e in [(a,"office1@example.com"),(b,"office2@example.com")]:
            assert c.post("/register",json={"clinic":e,"email":e,"password":"test-password-123"}).status_code==201
        id=a.post("/patients",json={"display_name":"Demo"}).json()["id"]
        assert a.put(f"/patients/{id}/clinical",json={"allergies":[{"allergen":"Demo"}]}).status_code==200
        assert b.get(f"/patients/{id}/clinical").status_code==404
        assert a.put(f"/patients/{id}/profile",json={"address":"Demo"}).status_code==200
        booking={"patient_id":id,"starts":"2026-12-01T10:00:00Z","ends":"2026-12-01T11:00:00Z","reason":"Exam"}
        assert b.post("/appointments",json=booking).status_code==404
        res=a.post("/appointments",json=booking); assert res.status_code==201,res.text
        assert b.put("/appointments/"+res.json()["id"],json=booking).status_code==404
        assert a.post("/appointments",json={**booking,"ends":booking["starts"]}).status_code==422
        staff=a.post("/staff",json={"email":"office-staff@example.com","password":"test-password-123","role":"receptionist"}).json()["id"]
        assert a.get("/staff").json() == [{
            "id": staff, "email": "office-staff@example.com",
            "role": "receptionist", "revoked": False,
        }]
        assert b.get("/staff").json() == []
        assert b.post(f"/staff/{staff}/revoke").status_code == 404
        with TestClient(app,headers=H) as c:
            assert c.post("/login",json={"email":"office-staff@example.com","password":"test-password-123"}).status_code==200
            assert c.get(f"/patients/{id}/clinical").status_code==403
            assert c.get("/staff").status_code == 403
            assert a.post(f"/staff/{staff}/revoke").status_code==200
            assert c.get("/me").status_code==401
            assert c.post("/login", json={
                "email": "office-staff@example.com", "password": "test-password-123",
            }).status_code == 401
        assert a.get("/staff").json()[0]["revoked"] is True
        assert a.post(f"/staff/{staff}/revoke").status_code == 200
        assert [entry["action"] for entry in a.get("/audit").json()].count("staff.revoke") == 1
