from fastapi import WebSocket, WebSocketDisconnect
from app.crud import get_file
from app.database import SessionLocal
import json
import asyncio
from typing import Dict, List

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, file_id: str):
        await websocket.accept()
        if file_id not in self.active_connections:
            self.active_connections[file_id] = []
        self.active_connections[file_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, file_id: str):
        if file_id in self.active_connections:
            self.active_connections[file_id].remove(websocket)
            if not self.active_connections[file_id]:
                del self.active_connections[file_id]
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)
    
    async def broadcast(self, file_id: str, message: dict):
        if file_id in self.active_connections:
            for connection in self.active_connections[file_id]:
                await connection.send_json(message)

manager = ConnectionManager()

async def progress_tracker(file_id: str, websocket: WebSocket):
    db = SessionLocal()
    try:
        while True:
            file = get_file(db, file_id)
            if file:
                progress_data = {
                    "file_id": str(file.id),
                    "status": file.status.value,
                    "progress": file.progress
                }
                await manager.send_personal_message(progress_data, websocket)
            
   
            if file and file.status.value in ['ready', 'failed']:
                break
                
            await asyncio.sleep(1)  
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, file_id)
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        db.close()
        manager.disconnect(websocket, file_id)