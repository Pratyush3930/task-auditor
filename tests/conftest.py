import pytest
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.dependencies import get_task_service
from app.main import create_app
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate


class InMemoryTaskService:
    def __init__(self) -> None:
        self._store: dict[str, TaskOut] = {}

    async def create_task(self, payload: TaskCreate) -> TaskOut:
        task_id = str(ObjectId())
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        task = TaskOut(
            id=task_id,
            title=payload.title,
            description=payload.description,
            status=payload.status,
            created_at=now,
            updated_at=now,
        )
        self._store[task_id] = task
        return task

    async def list_tasks(self, offset: int = 0, limit: int = 50) -> list[TaskOut]:
        tasks = sorted(self._store.values(), key=lambda task: task.created_at, reverse=True)
        return tasks[offset : offset + limit]

    async def update_task(self, task_id: str, payload: TaskUpdate) -> TaskOut | None:
        existing = self._store.get(task_id)
        if existing is None:
            return None

        values = payload.model_dump(exclude_none=True)
        updated = existing.model_copy(update=values)

        from datetime import datetime, timezone

        updated = updated.model_copy(update={"updated_at": datetime.now(timezone.utc)})
        self._store[task_id] = updated
        return updated


@pytest.fixture
async def client():
    app = create_app(connect_db=False)
    service = InMemoryTaskService()
    app.dependency_overrides[get_task_service] = lambda: service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
