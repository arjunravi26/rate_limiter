from fastapi import APIRouter
from fastapi.exceptions import HTTPException
from api.schema import SubmitData
from services.job_service import service
router = APIRouter()


@router.post("/submit")
async def submit_work(data: SubmitData):
    try:
        result = await service(client_id=data.client_id, payload=data.payload)
        if result is None:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Maximum 10 jobs per minute."
            )
        return result
    except Exception:
        raise
