from pydantic import BaseModel
from typing import Dict

class SubmitData(BaseModel):
    client_id: str
    payload: Dict


