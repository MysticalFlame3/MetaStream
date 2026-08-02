from pydantic import BaseModel
from typing import Dict, Any

class DLQPayload(BaseModel):
    original_payload: Dict[str, Any]
    error_reason: str
    retry_count: int
