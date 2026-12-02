from pydantic import BaseModel, EmailStr
from typing import List, Optional
from app.core.config import settings

class Message(BaseModel):
    role: str 
    content: str

class ChatRequest(BaseModel):
    query: str
    chat_history: Optional[List[Message]] = None
    document_ids: Optional[List[str]] = None 
    llm_provider: Optional[str] = settings.DEFAULT_LLM_PROVIDER 
    user_id: Optional[int] = None
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    answer: str
    sources: Optional[List[str]] = None 

class DocumentUploadResponse(BaseModel):
    message: str
    document_id: str
    filename: str



class SignupRequest(BaseModel):
    email: EmailStr
    name: str
    password: str

class SignupResponse(BaseModel):
    success: bool
    message: str
    user_id: Optional[int] = None
    token: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    success: bool
    message: str
    user_id: Optional[int] = None
    is_verified: bool
    email: Optional[str] = None
    name: Optional[str] = None
    access_token: Optional[str] = None

class VerifyEmailRequest(BaseModel):
    token: str

class VerifyEmailResponse(BaseModel):
    success: bool
    message: str
    user_id: Optional[int] = None

class ResendVerificationRequest(BaseModel):
    email: EmailStr

class ResendVerificationResponse(BaseModel):
    success: bool
    message: str

class UserProfile(BaseModel):
    id: int
    email: str
    name: str
    is_verified: bool
    created_at: str

class ChatHistoryItem(BaseModel):
    id: int
    role: str
    content: str
    created_at: Optional[str] = None
    sources: Optional[List[str]] = None
    session_id: Optional[str] = None

class ChatHistoryResponse(BaseModel):
    messages: List[ChatHistoryItem]
    total_count: int
