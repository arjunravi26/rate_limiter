import asyncio
import aiosqlite

from fastapi import FastAPI
from contextlib import asynccontextmanager

from services.db_service import db_creation, DB_PATH
from services.worker import worker
from api.router import router

@asynccontextmanager
async def lifespan(app: FastAPI):

    await db_creation()

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE job_queue
            SET status = 'QUEUED'
            WHERE status = 'RUNNING'
        """)
        await db.commit()

    workers = [
        asyncio.create_task(worker())
        for _ in range(4)
    ]

    try:
        yield

    finally:
        for task in workers:
            task.cancel()

        await asyncio.gather(
            *workers,
            return_exceptions=True
        )


app = FastAPI(lifespan=lifespan)
app.include_router(router=router)