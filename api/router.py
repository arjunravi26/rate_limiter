from fastapi import APIRouter
from fastapi.exceptions import HTTPException
from api.schema import SubmitData
from services.job_service import service
router = APIRouter()


@router.post("/submit")
async def submit_work(data: SubmitData):
    try:
        result = await service.insert_job(client_id=data.client_id, payload=data.payload)
        if result is None:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Maximum 10 jobs per minute."
            )
        return result
    except Exception:
        raise

@router.get("/jobs/{job_id}")
async def job_status(job_id: str):
    job = await service.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return {
        "job_id": job["id"],
        "status": job["status"],
        "attempts": job["attempts"]
    }
