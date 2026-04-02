from fastapi import Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from starlette.requests import HTTPConnection

from app.services.task_service import TaskService
from app.ws.manager import ConnectionManager


def get_database(connection: HTTPConnection) -> AsyncIOMotorDatabase:
    database = getattr(connection.app.state, "mongodb_database", None)
    if database is None:
        raise HTTPException(status_code=500, detail="Database is not initialized")
    return database


def get_task_service(database: AsyncIOMotorDatabase = Depends(get_database)) -> TaskService:
    return TaskService(database["tasks"])


def get_ws_manager(connection: HTTPConnection) -> ConnectionManager:
    return connection.app.state.ws_manager
