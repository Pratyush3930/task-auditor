import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

from app.api.routes import router
from app.ws.manager import ConnectionManager


@asynccontextmanager
async def _lifespan(app: FastAPI):
    if getattr(app.state, "connect_db", True):
        load_dotenv(override=False)
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://db:27017")
        mongo_db = os.getenv("MONGODB_DB", "tasks_db")

        app.state.mongodb_client = AsyncIOMotorClient(mongo_uri)
        app.state.mongodb_database = app.state.mongodb_client[mongo_db]
    else:
        app.state.mongodb_client = None
        app.state.mongodb_database = None

    try:
        yield
    finally:
        await app.state.ws_manager.close_all()
        if app.state.mongodb_client is not None:
            app.state.mongodb_client.close()


def create_app(connect_db: bool = True) -> FastAPI:
    app = FastAPI(title="Real-Time Task Auditor", lifespan=_lifespan)
    app.state.connect_db = connect_db
    app.state.ws_manager = ConnectionManager()

    app.include_router(router)
    return app


app = create_app()
