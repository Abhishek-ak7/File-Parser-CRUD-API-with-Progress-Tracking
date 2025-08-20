from celery import Celery
from app.config import settings
from app.crud import update_file_progress, update_file_content, mark_file_failed
from app.database import SessionLocal
from app.models import FileStatus
import pandas as pd
import os
from typing import Dict, Any
import time

celery_app = Celery(
    'file_parser',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

@celery_app.task
def process_file(file_id: str, file_path: str, file_type: str):
    db = SessionLocal()
    try:
  
        update_file_progress(db, file_id, 25, FileStatus.PROCESSING)
        

        parsed_content = {}
        
        if file_type in ['csv', 'txt']:
   
            time.sleep(2)  
            
            df = pd.read_csv(file_path)
            parsed_content = {
                "columns": list(df.columns),
                "data": df.head(100).to_dict(orient='records'),  
                "total_rows": len(df),
                "summary": {
                    "columns_count": len(df.columns),
                    "rows_count": len(df)
                }
            }
            
        elif file_type in ['xlsx', 'xls']:
            time.sleep(3)  
            
            df = pd.read_excel(file_path)
            parsed_content = {
                "columns": list(df.columns),
                "data": df.head(100).to_dict(orient='records'),  
                "total_rows": len(df),
                "summary": {
                    "columns_count": len(df.columns),
                    "rows_count": len(df)
                }
            }
            
        else:
            raise ValueError(f"Unsupported file format: {file_type}")
        
      
        update_file_progress(db, file_id, 75, FileStatus.PROCESSING)
        
    
        time.sleep(1)
      
        update_file_content(db, file_id, parsed_content)
        
        return {"status": "success", "file_id": file_id}
        
    except Exception as e:
        mark_file_failed(db, file_id)
        return {"status": "error", "error": str(e)}
    finally:
        db.close()