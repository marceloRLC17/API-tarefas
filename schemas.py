from pydantic import BaseModel
from typing import Optional
from typing import Literal

class UserCreate(BaseModel):
    username: str
    password: str


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: Literal["alta", "media", "baixa"]

class TaskUpdate(BaseModel):
    title: Optional[str]
    description: Optional[str]
    completed: Optional[bool]
    priority: Optional[str]

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool
    priority: str

    class Config:
        orm_mode = True