from sqlalchemy.orm import Session
from app import models, schemas
import uuid
from typing import List, Optional
from app.models import FileStatus

def create_file(db: Session, filename: str, original_filename: str, file_size: int, file_type: str, file_path: str):
    db_file = models.File(
        filename=filename,
        original_filename=original_filename,
        file_size=file_size,
        file_type=file_type,
        status=FileStatus.UPLOADING,
        progress=0,
        file_path=file_path
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    return db_file

def get_file(db: Session, file_id: uuid.UUID):
    return db.query(models.File).filter(models.File.id == file_id).first()

def get_files(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.File).order_by(models.File.created_at.desc()).offset(skip).limit(limit).all()

def get_files_count(db: Session):
    return db.query(models.File).count()

def update_file_progress(db: Session, file_id: uuid.UUID, progress: int, status: FileStatus):
    db_file = get_file(db, file_id)
    if db_file:
        db_file.progress = progress
        db_file.status = status
        db.commit()
        db.refresh(db_file)
    return db_file

def update_file_content(db: Session, file_id: uuid.UUID, parsed_content: dict):
    db_file = get_file(db, file_id)
    if db_file:
        db_file.parsed_content = parsed_content
        db_file.status = FileStatus.READY
        db_file.progress = 100
        db.commit()
        db.refresh(db_file)
    return db_file

def mark_file_failed(db: Session, file_id: uuid.UUID):
    db_file = get_file(db, file_id)
    if db_file:
        db_file.status = FileStatus.FAILED
        db_file.progress = 0
        db.commit()
        db.refresh(db_file)
    return db_file

def delete_file(db: Session, file_id: uuid.UUID):
    db_file = get_file(db, file_id)
    if db_file:
        db.delete(db_file)
        db.commit()
    return db_file