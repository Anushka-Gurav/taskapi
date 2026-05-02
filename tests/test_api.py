"""
Basic integration tests using TestClient + SQLite (in-memory).
Run: pytest tests/ -v
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.session import get_db, Base

SQLALCHEMY_TEST_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
Base.metadata.create_all(bind=engine)
client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def register_and_login(email="test@example.com", username="testuser", password="Secret123"):
    client.post("/api/v1/auth/register", json={"email": email, "username": username, "password": password})
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return res.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register():
    res = client.post("/api/v1/auth/register", json={
        "email": "a@b.com", "username": "alice", "password": "password123"
    })
    assert res.status_code == 201
    assert res.json()["email"] == "a@b.com"


def test_register_duplicate_email():
    client.post("/api/v1/auth/register", json={"email": "a@b.com", "username": "alice", "password": "pass1234"})
    res = client.post("/api/v1/auth/register", json={"email": "a@b.com", "username": "bob", "password": "pass1234"})
    assert res.status_code == 400


def test_login_success():
    token = register_and_login()
    assert token is not None


def test_login_wrong_password():
    client.post("/api/v1/auth/register", json={"email": "a@b.com", "username": "alice", "password": "pass1234"})
    res = client.post("/api/v1/auth/login", json={"email": "a@b.com", "password": "wrongpass"})
    assert res.status_code == 401


def test_me_endpoint():
    token = register_and_login()
    res = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert res.status_code == 200
    assert res.json()["username"] == "testuser"


def test_create_task():
    token = register_and_login()
    res = client.post("/api/v1/tasks/", json={"title": "My Task", "priority": "high"}, headers=auth_header(token))
    assert res.status_code == 201
    assert res.json()["title"] == "My Task"


def test_list_tasks():
    token = register_and_login()
    client.post("/api/v1/tasks/", json={"title": "Task 1"}, headers=auth_header(token))
    client.post("/api/v1/tasks/", json={"title": "Task 2"}, headers=auth_header(token))
    res = client.get("/api/v1/tasks/", headers=auth_header(token))
    assert res.status_code == 200
    assert res.json()["total"] == 2


def test_update_task():
    token = register_and_login()
    task_id = client.post("/api/v1/tasks/", json={"title": "Old"}, headers=auth_header(token)).json()["id"]
    res = client.put(f"/api/v1/tasks/{task_id}", json={"title": "New", "status": "done"}, headers=auth_header(token))
    assert res.status_code == 200
    assert res.json()["title"] == "New"


def test_delete_task():
    token = register_and_login()
    task_id = client.post("/api/v1/tasks/", json={"title": "Delete me"}, headers=auth_header(token)).json()["id"]
    res = client.delete(f"/api/v1/tasks/{task_id}", headers=auth_header(token))
    assert res.status_code == 204


def test_cannot_access_others_task():
    token1 = register_and_login("a@b.com", "user1", "pass1234!")
    token2 = register_and_login("c@d.com", "user2", "pass1234!")
    task_id = client.post("/api/v1/tasks/", json={"title": "Private"}, headers=auth_header(token1)).json()["id"]
    res = client.get(f"/api/v1/tasks/{task_id}", headers=auth_header(token2))
    assert res.status_code == 403


def test_protected_without_token():
    res = client.get("/api/v1/tasks/")
    assert res.status_code == 403
