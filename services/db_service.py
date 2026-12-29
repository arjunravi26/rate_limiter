import aiosqlite
import json
import time
import uuid
import asyncio

DB_PATH = "database/jobs.db"


async def db_creation():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS job_queue(
        id TEXT PRIMARY KEY,
        client_id TEXT NOT NULL,
        payload TEXT NOT NULL,
        status TEXT DEFAULT 'QUEUED',
        attempts INTEGER DEFAULT 0,
        created_at REAL NOT NULL,
        run_at real NOT NULL
        )

        """)
        await db.commit()


async def insert(client_id: str, payload: dict):

    async with aiosqlite.connect(DB_PATH) as db:

        await db.execute("BEGIN IMMEDIATE")
        now = time.time()
        cursor = await db.execute("""
            SELECT COUNT(*) FROM job_queue
            WHERE client_id = ? AND created_at > ?
        """, (client_id, now - 60))

        no_jobs = (await cursor.fetchone())[0]

        if no_jobs >= 10:
            await db.rollback()
            return None

        job_id = str(uuid.uuid4())

        await db.execute("""
            INSERT INTO job_queue (
                id, client_id, payload, created_at, run_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            job_id,
            client_id,
            json.dumps(payload),
            now,
            now
        ))

        await db.commit()

        return job_id


async def get_job(job_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute(
            "SELECT * FROM job_queue WHERE id = ?",
            (job_id,)
        )

        row = await cursor.fetchone()

        if row is None:
            return None

        job = dict(row)
        job["payload"] = json.loads(job["payload"])

        return job


async def claim_job():

    async with aiosqlite.connect(DB_PATH) as db:

        await db.execute("BEGIN IMMEDIATE")

        cursor = await db.execute("""
            SELECT id, attempts
            FROM job_queue
            WHERE status = 'QUEUED'
            AND run_at <= ?
            AND client_id NOT IN (
                SELECT client_id
                FROM job_queue
                WHERE status = 'RUNNING'
                GROUP BY client_id
                HAVING COUNT(*) >= 2
            )
            ORDER BY created_at, rowid
            LIMIT 1
        """, (time.time(),))

        job = await cursor.fetchone()

        if job:
            await db.execute("""
                UPDATE job_queue
                SET status = 'RUNNING'
                WHERE id = ?
            """, (job[0],))

        await db.commit()

        return job

async def finish_job(job_id, attempts, success):

    status = "DONE" if success else "FAILED"
    next_run = time.time()

    if not success and attempts < 3:

        status = "QUEUED"
        next_run += 2 ** attempts

    async with aiosqlite.connect(DB_PATH) as db:

        await db.execute("""
            UPDATE job_queue
            SET status = ?,
                attempts = attempts + 1,
                run_at = ?
            WHERE id = ?
        """, (status, next_run, job_id))

        await db.commit()


if __name__ == "__main__":
    asyncio.run(db_creation())
