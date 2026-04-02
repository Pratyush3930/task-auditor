import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_task_service
from app.main import create_app
from conftest import InMemoryTaskService


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_create_and_list_tasks(client):
    create_response = await client.post(
        "/tasks",
        json={"title": "Write docs", "description": "README", "status": "todo"},
    )
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["title"] == "Write docs"
    assert created["description"] == "README"
    assert created["status"] == "todo"
    assert "id" in created

    list_response = await client.get("/tasks")
    assert list_response.status_code == 200
    tasks = list_response.json()
    assert len(tasks) == 1
    assert tasks[0]["id"] == created["id"]


@pytest.mark.asyncio
async def test_list_tasks_supports_offset_and_limit(client):
    await client.post("/tasks", json={"title": "Task 1", "description": "", "status": "todo"})
    await client.post("/tasks", json={"title": "Task 2", "description": "", "status": "todo"})
    await client.post("/tasks", json={"title": "Task 3", "description": "", "status": "todo"})

    response = await client.get("/tasks", params={"offset": 1, "limit": 1})
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Task 2"


@pytest.mark.asyncio
async def test_list_tasks_with_invalid_limit_returns_422(client):
    response = await client.get("/tasks", params={"limit": 101})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_patch_task_updates_requested_fields_only(client):
    create_response = await client.post(
        "/tasks",
        json={"title": "Initial", "description": "Desc", "status": "todo"},
    )
    task_id = create_response.json()["id"]

    patch_response = await client.patch(f"/tasks/{task_id}", json={"status": "done"})
    assert patch_response.status_code == 200
    patched = patch_response.json()
    assert patched["title"] == "Initial"
    assert patched["description"] == "Desc"
    assert patched["status"] == "done"


@pytest.mark.asyncio
async def test_patch_invalid_object_id_returns_422(client):
    response = await client.patch("/tasks/not-an-object-id", json={"status": "done"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_patch_missing_task_returns_404(client):
    response = await client.patch("/tasks/64f06c0dcb8fa4f1d9f0a111", json={"status": "done"})
    assert response.status_code == 404


def test_websocket_receives_create_broadcast():
    app = create_app(connect_db=False)
    service = InMemoryTaskService()
    app.dependency_overrides[get_task_service] = lambda: service

    with TestClient(app) as client:
        with client.websocket_connect("/ws/notifications") as websocket:
            response = client.post(
                "/tasks",
                json={"title": "Realtime", "description": "WS", "status": "todo"},
            )
            assert response.status_code == 201

            message = websocket.receive_json()
            assert message["event"] == "task.created"
            assert message["task"]["title"] == "Realtime"
            assert message["task"]["status"] == "todo"
