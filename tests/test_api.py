import os
import pytest

os.environ["HRM_AUTOCREATE"] = "0"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    from app.main import create_app
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json["status"] == "ok"


def test_department_crud_and_duplicate(client):
    assert client.post("/api/departments", json={"name": "IT"}).status_code == 201
    assert client.post("/api/departments", json={"name": "IT"}).status_code == 409
    assert client.post("/api/departments", json={}).status_code == 400
    assert client.get("/api/departments").json[0]["name"] == "IT"


def test_position_salary_validation(client):
    assert client.post("/api/positions", json={"title": "Dev", "salary": -5}).status_code == 400
    r = client.post("/api/positions", json={"title": "Dev", "salary": 450000})
    assert r.status_code == 201 and r.json["salary"] == 450000


def test_employee_hire_list_fire(client):
    dep = client.post("/api/departments", json={"name": "HR"}).json["id"]
    pos = client.post("/api/positions", json={"title": "Manager", "salary": 500000}).json["id"]
    r = client.post("/api/employees", json={
        "full_name": "Айгерім Серікова", "email": "aigerim@hrm.kz",
        "hire_date": "2025-09-01", "department_id": dep, "position_id": pos})
    assert r.status_code == 201
    emp = r.json["id"]
    lst = client.get(f"/api/employees?department_id={dep}").json
    assert lst[0]["department"] == "HR" and lst[0]["position"] == "Manager"
    assert client.get("/api/stats").json == [{"department": "HR", "employees": 1}]
    assert client.delete(f"/api/employees/{emp}").status_code == 204
    assert client.delete(f"/api/employees/{emp}").status_code == 404


def test_employee_validation(client):
    assert client.post("/api/employees", json={"full_name": "X", "email": "bad"}).status_code == 400
    assert client.post("/api/employees", json={
        "full_name": "X", "email": "x@a.kz", "hire_date": "01.01.2025"}).status_code == 400
    assert client.post("/api/employees", json={
        "full_name": "X", "email": "x@a.kz", "department_id": 99}).status_code == 404
