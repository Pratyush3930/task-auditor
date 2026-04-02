from datetime import datetime, timezone

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo import ReturnDocument

from app.schemas.task import TaskCreate, TaskOut, TaskUpdate


class TaskService:
    def __init__(self, collection: AsyncIOMotorCollection):
        self.collection = collection

    @staticmethod
    def _serialize(document: dict) -> TaskOut:
        return TaskOut(
            id=str(document["_id"]),
            title=document["title"],
            description=document.get("description", ""),
            status=document["status"],
            created_at=document["created_at"],
            updated_at=document["updated_at"],
        )

    async def create_task(self, payload: TaskCreate) -> TaskOut:
        now = datetime.now(timezone.utc)
        inserted_id = ObjectId()
        to_insert = {
            "_id": inserted_id,
            "title": payload.title,
            "description": payload.description,
            "status": payload.status.value,
            "created_at": now,
            "updated_at": now,
        }
        await self.collection.insert_one(to_insert)
        return TaskOut(
            id=str(inserted_id),
            title=payload.title,
            description=payload.description,
            status=payload.status,
            created_at=now,
            updated_at=now,
        )

    async def list_tasks(self, offset: int = 0, limit: int = 50) -> list[TaskOut]:
        documents = (
            await self.collection.find()
            .sort("created_at", -1)
            .skip(offset)
            .limit(limit)
            .to_list(length=limit)
        )
        return [self._serialize(document) for document in documents]

    async def update_task(self, task_id: str, payload: TaskUpdate) -> TaskOut | None:
        update_doc = payload.model_dump(exclude_none=True, mode="json")
        update_doc["updated_at"] = datetime.now(timezone.utc)

        updated = await self.collection.find_one_and_update(
            {"_id": ObjectId(task_id)},
            {"$set": update_doc},
            return_document=ReturnDocument.AFTER,
        )

        if updated is None:
            return None
        return self._serialize(updated)
