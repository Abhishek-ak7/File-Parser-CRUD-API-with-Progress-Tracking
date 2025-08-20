from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
import uuid

class FileStatus(str, Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"

class FileBase(BaseModel):
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    status: FileStatus
    progress: int = Field(..., ge=0, le=100)

class FileCreate(BaseModel):
    pass

class FileUpdate(BaseModel):
    status: Optional[FileStatus] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    parsed_content: Optional[Dict[Any, Any]] = None

class FileResponse(FileBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class FileProgressResponse(BaseModel):
    file_id: uuid.UUID
    status: FileStatus
    progress: int

class FileContentResponse(BaseModel):
    id: uuid.UUID
    filename: str
    original_filename: str
    parsed_content: Dict[Any, Any]
    created_at: datetime

class FileListResponse(BaseModel):
    files: List[FileResponse]
    total: int

class ProcessingMessage(BaseModel):
    message: str = "File upload or processing in progress. Please try again later."

# Authentication schemas (bonus)
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class User(BaseModel):
    username: str
    disabled: Optional[bool] = None

class UserInDB(User):
    hashed_password: str