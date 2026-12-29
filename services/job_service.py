from services.db_service import insert
from typing import Dict


class Service:
    def __init__(self):
        pass

    async def insert_job(self, client_id: str, payload: Dict) -> str | None:
        try:
            job_id = await insert(client_id, payload)
            return job_id
        except Exception:
            raise
