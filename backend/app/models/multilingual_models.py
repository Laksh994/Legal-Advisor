from pydantic import BaseModel, Field
from typing import Optional, List


class LanguageDetectionRequest(BaseModel):
    """Request model for language detection"""
    text: str = Field(..., description="Text to detect language")


class LanguageDetectionResponse(BaseModel):
    """Response model for language detection"""
    success: bool
    language_code: str
    language_name: str
    confidence: float
    error: Optional[str] = None


class TranslationRequest(BaseModel):
    """Request model for text translation"""
    text: str = Field(..., description="Text to translate")
    source_language: str = Field(default='auto', description="Source language code")
    target_language: str = Field(..., description="Target language code")


class TranslationResponse(BaseModel):
    """Response model for text translation"""
    success: bool
    translated_text: str
    source_language: str
    target_language: str
    error: Optional[str] = None


class MultilingualChatRequest(BaseModel):
    """Request model for multilingual chat"""
    query: str = Field(..., description="User query in any language")
    user_language: Optional[str] = Field(
        default='auto', 
        description="User's preferred language (auto-detect if not provided)"
    )
    chat_history: Optional[List[dict]] = Field(
        default=[], 
        description="Previous chat messages"
    )
    document_ids: Optional[List[str]] = Field(
        default=[], 
        description="Related document IDs for RAG"
    )
    session_id: Optional[str] = Field(
        default=None, 
        description="Chat session ID"
    )


class MultilingualChatResponse(BaseModel):
    """Response model for multilingual chat"""
    success: bool
    answer: str = Field(..., description="Response in user's language")
    detected_language: str = Field(..., description="Detected user language")
    english_query: Optional[str] = Field(None, description="Query translated to English")
    english_answer: Optional[str] = Field(None, description="Answer in English before translation")
    sources: Optional[List[dict]] = Field(default=[], description="Source documents used")
    error: Optional[str] = None


class SupportedLanguagesResponse(BaseModel):
    """Response model for supported languages list"""
    languages: dict = Field(..., description="Mapping of language codes to names")
    total_count: int = Field(..., description="Total number of supported languages")