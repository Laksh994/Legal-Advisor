
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import os
from typing import Optional

load_dotenv()

class Settings(BaseSettings):
    
    PROJECT_NAME: str = "Chatbot API"
    API_V1_STR: str = "/api/v1"

    
    DEFAULT_EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_LLM_MODEL_NAME: str = os.getenv("GEMINI_LLM_MODEL_NAME", "gemini-2.5-flash-lite")
    GEMINI_TEMPERATURE: float = float(os.getenv("GEMINI_TEMPERATURE", "0.7"))
    
    
    OLLAMA_MODEL_NAME: str = os.getenv("OLLAMA_MODEL_NAME", "llama2")
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_TEMPERATURE: float = float(os.getenv("OLLAMA_TEMPERATURE", "0.7"))

    
    DATA_DIR: str = os.getenv("DATA_DIR", "./data")
    VECTOR_STORE_PATH: str = os.getenv("VECTOR_STORE_PATH", "./vector_store_data/faiss_index")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    FAISS_METADATA_FILE: str = "faiss_metadata.json"

    
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 150

    
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./leagal_advisor.db")
    
    
    EMAIL_SENDER: str = os.getenv("EMAIL_SENDER", "")
    EMAIL_PASSWORD: str = os.getenv("EMAIL_PASSWORD", "")
    SMTP_SERVER: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
    
    
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

    
    DEFAULT_LLM_PROVIDER: str = "gemini"  

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()


ACTIVE_EMBEDDING_MODEL_NAME = settings.DEFAULT_EMBEDDING_MODEL_NAME
print(f"[Config] UPLOAD_DIR: {settings.UPLOAD_DIR}")
print(f"[Config] VECTOR_STORE_PATH: {settings.VECTOR_STORE_PATH}")
print(f"[Config] Active embedding model: {ACTIVE_EMBEDDING_MODEL_NAME}")
print(f"[Config] Primary LLM: Gemini ({settings.GEMINI_LLM_MODEL_NAME})")
print(f"[Config] Fallback LLM: Ollama ({settings.OLLAMA_MODEL_NAME}) at {settings.OLLAMA_HOST}")