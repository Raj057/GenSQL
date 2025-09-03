from pydantic import BaseModel, Field
from typing import Optional, List, Any

class RegisterResponse(BaseModel):
    schema_id: str

class GenerateRequest(BaseModel):
    question: str
    dialect: str = "duckdb"
    schema_id: Optional[str] = None
    ddl: Optional[str] = None
    assumptions_ok: bool = False

class GenerateResponse(BaseModel):
    sql: str
    why: str
    confidence: float
    alternates: List[str] = Field(default_factory=list)
    preview: List[List[Any]] = Field(default_factory=list)
    columns: List[str] = Field(default_factory=list)
