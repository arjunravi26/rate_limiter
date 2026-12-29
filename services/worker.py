import asyncio
import random

from services.db_service import claim_job, finish_job


async def worker():

    while True:

        job = await claim_job()

        if job is None:
            await asyncio.sleep(0.2)
            continue

        job_id, attempts = job

        await asyncio.sleep(random.randint(1, 5))

        success = random.random() >= 0.2

        await finish_job(job_id, attempts, success)