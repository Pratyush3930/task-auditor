from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, WebSocket, WebSocketDisconnect, status

from app.dependencies import get_task_service, get_ws_manager
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services.task_service import TaskService
from app.ws.manager import ConnectionManager

router = APIRouter()
TaskIdParam = Annotated[str, Path(pattern=r"^[0-9a-fA-F]{24}$")]


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    task_service: TaskService = Depends(get_task_service),
    ws_manager: ConnectionManager = Depends(get_ws_manager),
) -> TaskOut:
    created = await task_service.create_task(payload)
    await ws_manager.broadcast({"event": "task.created", "task": created.model_dump(mode="json")})
    return created


@router.get("/tasks", response_model=list[TaskOut])
async def list_tasks(
    task_service: TaskService = Depends(get_task_service),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[TaskOut]:
    return await task_service.list_tasks(offset=offset, limit=limit)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: TaskIdParam,
    payload: TaskUpdate,
    task_service: TaskService = Depends(get_task_service),
    ws_manager: ConnectionManager = Depends(get_ws_manager),
) -> TaskOut:
    updated = await task_service.update_task(task_id, payload)

    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    await ws_manager.broadcast({"event": "task.updated", "task": updated.model_dump(mode="json")})
    return updated


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.websocket("/ws/notifications")
async def notifications_websocket(
    websocket: WebSocket,
    ws_manager: ConnectionManager = Depends(get_ws_manager),
) -> None:
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(websocket)
