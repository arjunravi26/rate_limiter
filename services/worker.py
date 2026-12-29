import asyncio
import random

from database import claim_job, finish_job


async def worker():

    while True:

        job = await claim_job()

        if job is None:
            await asyncio.sleep(0.2)
            continue

        job_id, attempts = job

        # Simulate job execution
        await asyncio.sleep(random.randint(1, 5))

        # 80% success and 20% failure
        success = random.random() >= 0.2

        await finish_job(job_id, attempts, success)