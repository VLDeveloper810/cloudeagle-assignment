from pydantic import BaseModel, Field
from typing import Optional, List

class AskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="A natural language question about a country",
        json_schema_extra={"example": "What is the population of Germany?"}
    )

class AskResponse(BaseModel):
    answer: str
    country: Optional[str] = None
    fields_used: List[str] = []
    source: Optional[str] = None
    error: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    version: str
    service: str
