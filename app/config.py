from pydantic_settings import BaseSettings, SettingsConfigDict
import os

class Settings(BaseSettings):
 
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@db:5432/postgres"
    
 
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/0"
    

    UPLOAD_DIR: str = "./uploads"
    
  
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30


    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="allow"   
    )

settings = Settings()


os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
