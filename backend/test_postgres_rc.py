import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

import main
from test_main import H, TestClient, app


@pytest.fixture
def postgres_app(monkeypatch):
    database_url = os.getenv("RC_POSTGRES_URL")
    if not database_url:
        pytest.skip("Dedicated synthetic PostgreSQL database URL required")

    engine = create_engine(database_url)
    try:
        assert engine.dialect.name == "postgresql"
        with engine.connect() as connection:
            assert connection.execute(text(
                "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
            )).scalar_one() is False
        monkeypatch.setattr(main, "engine", engine)
        monkeypatch.setattr(main, "attempts", {})
        with TestClient(app, headers=H) as client:
            yield client, engine
    finally:
        engine.dispose()


def register(client):
    response = client.post("/register", json={
        "clinic": "Synthetic PostgreSQL clinic",
        "email": f"postgres-{uuid4().hex}@example.com",
        "password": "synthetic-test-password-123",
    })
    assert response.status_code == 201, response.text


def create_patient(client):
    response = client.post("/patients", json={"display_name": "Synthetic patient"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_postgres_rls(postgres_app):
    owner, engine = postgres_app
    other = TestClient(app, headers=H)
    register(owner)
    register(other)
    patient_id = create_patient(owner)
    other_id = create_patient(other)

    assert [row["id"] for row in owner.get("/patients").json()] == [patient_id]
    assert [row["id"] for row in other.get("/patients").json()] == [other_id]
    assert other.get(f"/patients/{patient_id}").status_code == 404
    assert other.put(
        f"/patients/{patient_id}", json={"display_name": "Other clinic"}
    ).status_code == 404

    owner_email = owner.get("/me").json()["email"]
    other_email = other.get("/me").json()["email"]
    with engine.begin() as connection:
        assert connection.execute(text(
            "SELECT relrowsecurity AND relforcerowsecurity FROM pg_class "
            "WHERE oid='patient_v2'::regclass"
        )).scalar_one() is True
        params = {"patient": patient_id, "other": other_id}
        patient_rows = text("SELECT id FROM patient_v2 WHERE id IN (:patient, :other)")
        assert connection.execute(patient_rows, params).scalars().all() == []
        connection.execute(text(
            "SELECT set_config('app.tenant', tenant_id, true) FROM users WHERE email = :email"
        ), {"email": owner_email}).scalar_one()
        assert connection.execute(patient_rows, params).scalars().all() == [patient_id]
        assert connection.execute(text(
            "UPDATE patient_v2 SET display_name = 'Other clinic' WHERE id = :other"
        ), params).rowcount == 0
        with pytest.raises(DBAPIError) as denied, connection.begin_nested():
            connection.execute(text(
                "INSERT INTO patient_v2 (id, tenant_id, display_name, archived) "
                "SELECT :id, tenant_id, 'Other clinic', false FROM users WHERE email = :email"
            ), {"id": str(uuid4()), "email": other_email})
        assert denied.value.orig.sqlstate == "42501"


def test_postgres_concurrent_workspace_writes(postgres_app):
    owner, _ = postgres_app
    register(owner)
    path = f"/patients/{create_patient(owner)}/workspace"
    assert owner.put(path, json={"revision": 0, "exam": {"notes": "Original"}}).status_code == 200
    ready = Barrier(2)

    def save(notes):
        with TestClient(app, headers=H, cookies=dict(owner.cookies)) as client:
            ready.wait(timeout=10)
            return client.put(path, json={"revision": 1, "exam": {"notes": notes}})

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(save, ["First writer", "Second writer"]))

    assert sorted(response.status_code for response in responses) == [200, 409]
    winner = next(response.json() for response in responses if response.status_code == 200)
    assert winner["revision"] == 2
    assert owner.get(path).json() == winner
    history = owner.get(f"{path}/history").json()
    assert [(item["chart"]["revision"], item["chart"]["exam"]["notes"]) for item in history] == [
        (1, "Original")
    ]
