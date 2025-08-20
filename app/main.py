from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, WebSocket, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import uuid
import os
import shutil
from datetime import datetime
import magic

from app import models, schemas, crud
from app.database import engine, get_db
from app.tasks import process_file
from app.websocket import manager, progress_tracker
from app.config import settings


models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="File Parser API",
    version="1.0.0",
    description="A CRUD API for file parsing with progress tracking"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/files", response_model=schemas.FileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
      
        file_id = uuid.uuid4()
        file_extension = os.path.splitext(file.filename)[1].lower().lstrip('.')
        unique_filename = f"{file_id}.{file_extension}"
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
        
   
        file_size = 0
        with open(file_path, "wb") as buffer:
            while content := await file.read(1024 * 1024):  
                file_size += len(content)
                buffer.write(content)
        
     
        file_type = magic.from_file(file_path, mime=True).split('/')[-1]
        if file_type == 'plain':
            file_type = file_extension
        
        db_file = crud.create_file(
            db=db,
            filename=unique_filename,
            original_filename=file.filename,
            file_size=file_size,
            file_type=file_type,
            file_path=file_path
        )
        
   
        process_file.delay(str(db_file.id), file_path, file_type)
        
        return db_file
        
    except Exception as e:
   
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")

@app.get("/files/{file_id}/progress", response_model=schemas.FileProgressResponse)
async def get_file_progress(
    file_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    db_file = crud.get_file(db, file_id)
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return {
        "file_id": db_file.id,
        "status": db_file.status.value,
        "progress": db_file.progress
    }

@app.websocket("/files/{file_id}/progress/ws")
async def websocket_progress(websocket: WebSocket, file_id: str):
    await manager.connect(websocket, file_id)
    try:
        await progress_tracker(uuid.UUID(file_id), websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket, file_id)
    except ValueError:
        await websocket.close(code=1008, reason="Invalid file ID")

@app.get("/files/{file_id}", response_model=schemas.FileContentResponse)
async def get_file_content(
    file_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    db_file = crud.get_file(db, file_id)
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    
    if db_file.status.value != 'ready':
        raise HTTPException(
            status_code=202,
            detail="File upload or processing in progress. Please try again later."
        )
    
    return {
        "id": db_file.id,
        "filename": db_file.filename,
        "original_filename": db_file.original_filename,
        "parsed_content": db_file.parsed_content,
        "created_at": db_file.created_at
    }

@app.get("/files", response_model=schemas.FileListResponse)
async def list_files(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    files = crud.get_files(db, skip=skip, limit=limit)
    total = crud.get_files_count(db)
    
    return {
        "files": files,
        "total": total
    }

@app.delete("/files/{file_id}", status_code=status.HTTP_200_OK)
async def delete_file(
    file_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    db_file = crud.get_file(db, file_id)
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    

    if db_file.file_path and os.path.exists(db_file.file_path):
        try:
            os.remove(db_file.file_path)
        except OSError:
            pass 
    

    crud.delete_file(db, file_id)
    
    return {"message": "File deleted successfully"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)