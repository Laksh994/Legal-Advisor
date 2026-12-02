from fastapi import APIRouter, HTTPException, Depends, status, File, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import uuid
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import Header
import logging
import json
import asyncio
import os
import tempfile

from app.models.chat_models import (
    ChatRequest, ChatResponse, Message,
    SignupRequest, SignupResponse,
    LoginRequest, LoginResponse,
    VerifyEmailRequest, VerifyEmailResponse,
    ResendVerificationRequest, ResendVerificationResponse,
    UserProfile, ChatHistoryResponse, ChatHistoryItem
)
from app.services.agent import AgentService
from app.services.auth_service import AuthService
from app.services.chat_history_service import ChatHistoryService
from app.services.document_service import DocumentService
from app.services.rag_pipeline import RAGPipeline
from app.models.database import get_db, User
from app.core.config import settings

from app.services.translation_service import TranslationService
from app.models.multilingual_models import (
    LanguageDetectionRequest, LanguageDetectionResponse,
    TranslationRequest, TranslationResponse,
    MultilingualChatRequest, MultilingualChatResponse,
    SupportedLanguagesResponse
)


logger = logging.getLogger(__name__)

router = APIRouter()


# Initialize RAGPipeline with error handling
rag_pipeline = None
try:
    rag_pipeline = RAGPipeline()
except Exception as e:
    logger.error(f"Failed to initialize RAGPipeline: {e}")
    rag_pipeline = None

agent_service_instance = AgentService(rag_pipeline=rag_pipeline)
document_service = DocumentService()


async def get_agent_service():
    return agent_service_instance



def create_access_token(data: dict, expires_delta: timedelta = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    logger.info(f"Token created for user_id: {data.get('sub')}, expires: {expire}")
    return encoded_jwt

def verify_token(token: str):
    """Verify JWT token and return user_id"""
    try:
        if not token:
            logger.warning("verify_token called with empty token")
            return None
        
        
        token = token.strip()
        
        logger.debug(f"Attempting to verify token with SECRET_KEY length: {len(settings.SECRET_KEY)}")
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        logger.debug(f"Token decoded successfully. Payload keys: {list(payload.keys())}")
        
        user_id_str = payload.get("sub")
        if user_id_str is None:
            logger.warning(f"Token payload missing 'sub' field. Payload: {payload}")
            return None
        
        
        try:
            user_id = int(user_id_str)
        except (ValueError, TypeError):
            logger.warning(f"Invalid user_id format in token: {user_id_str}")
            return None
        
        logger.info(f"Token verified successfully for user_id: {user_id}")
        return user_id
    except JWTError as e:
        logger.warning(f"JWT Error verifying token: {type(e).__name__}: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error verifying token: {type(e).__name__}: {str(e)}", exc_info=True)
        return None

def get_current_user(db: Session = Depends(get_db), token: str = None) -> User:
    """Dependency to get current authenticated user"""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No token provided"
        )
    
    user_id = verify_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return user



@router.post("/auth/signup", response_model=SignupResponse)
async def signup(request: SignupRequest, db: Session = Depends(get_db)):
    """
    Register a new user account.
    """
    result = AuthService.register_user(db, request.email, request.name, request.password)
    
    if result["success"]:
        
        AuthService.send_verification_email(request.email, result["token"], request.name)
    
    return SignupResponse(
        success=result["success"],
        message=result["message"],
        user_id=result["user_id"],
        token=result["token"]
    )

@router.post("/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticate user with email and password.
    Returns JWT access token if successful.
    """
    result = AuthService.login_user(db, request.email, request.password)
    
    if result["success"]:
        
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": str(result["user_id"])},  
            expires_delta=access_token_expires
        )
        
        return LoginResponse(
            success=True,
            message=result["message"],
            user_id=result["user_id"],
            is_verified=result["is_verified"],
            email=result["email"],
            name=result["name"],
            access_token=access_token
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result["message"]
        )

@router.post("/auth/verify-email", response_model=VerifyEmailResponse)
async def verify_email(request: VerifyEmailRequest, db: Session = Depends(get_db)):
    """
    Verify user's email using token.
    """
    result = AuthService.verify_email(db, request.token)
    
    return VerifyEmailResponse(
        success=result["success"],
        message=result["message"],
        user_id=result["user_id"]
    )

@router.post("/auth/resend-verification", response_model=ResendVerificationResponse)
async def resend_verification(request: ResendVerificationRequest, db: Session = Depends(get_db)):
    """
    Resend verification email to user.
    """
    user = db.query(User).filter(User.email == request.email).first()
    
    if not user:
        return ResendVerificationResponse(
            success=False,
            message="User not found"
        )
    
    result = AuthService.resend_verification_token(db, user.id)
    
    return ResendVerificationResponse(
        success=result["success"],
        message=result["message"]
    )

@router.get("/auth/me", response_model=UserProfile)
async def get_current_user_profile(
    db: Session = Depends(get_db), 
    authorization: str = Header(None, alias="Authorization")
):
    """
    Get current user profile.
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No token provided"
        )
    
    
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    token = token.strip() if token else None
    
    user_id = verify_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return UserProfile(
        id=user.id,
        email=user.email,
        name=user.name,
        is_verified=user.is_verified,
        created_at=user.created_at.isoformat()
    )



@router.post("/chat/", response_model=ChatResponse)
async def chat_with_agent(
    request: ChatRequest, 
    agent_service: AgentService = Depends(get_agent_service),
    db: Session = Depends(get_db),
    authorization: str = Header(None, alias="Authorization")  
):
    """
    Receives a user query and potentially chat history.
    The agent decides how to respond, potentially using RAG.
    If user is authenticated, saves chat history to database.
    """
    user_id = None
    
    
    if authorization:
        
        token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
        token = token.strip() if token else None
        
        if token:
            user_id = verify_token(token)
            if user_id is None:
                logger.warning("Chat request: Invalid token provided")
                
            else:
                logger.info(f"Chat request: Authenticated user_id: {user_id}")
    
    
    previous_history = []
    if user_id:
        previous_history = ChatHistoryService.get_recent_context(db, user_id, num_messages=10)
    
    
    combined_history = []
    if previous_history:
        combined_history.extend([Message(role=msg.get("role"), content=msg.get("content")) for msg in previous_history])
    if request.chat_history:
        
        combined_history.extend(request.chat_history)
    
    
    agent_request = ChatRequest(
        query=request.query,
        chat_history=combined_history,
        document_ids=request.document_ids,
        llm_provider=request.llm_provider,
        user_id=user_id,
        session_id=request.session_id
    )
    
    
    response = await agent_service.handle_chat_query(agent_request)
    
    
    if user_id:
        try:
            session_id = request.session_id or str(uuid.uuid4())
            
            
            save_result = ChatHistoryService.save_chat_message(
                db, user_id, "user", request.query, session_id=session_id
            )
            if save_result["success"]:
                logger.info(f"Saved user message to chat history. Message ID: {save_result['message_id']}")
            else:
                logger.error(f"Failed to save user message: {save_result.get('error')}")
            
            
            save_result = ChatHistoryService.save_chat_message(
                db, user_id, "assistant", response.answer, 
                sources=response.sources, session_id=session_id
            )
            if save_result["success"]:
                logger.info(f"Saved assistant message to chat history. Message ID: {save_result['message_id']}")
            else:
                logger.error(f"Failed to save assistant message: {save_result.get('error')}")
        except Exception as e:
            logger.error(f"Error saving chat history: {e}", exc_info=True)
    
    return response

@router.get("/chat/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    db: Session = Depends(get_db),
    authorization: str = Header(None, alias="Authorization"),  
    session_id: str = None,
    limit: int = 50
):
    logger.info(f"Chat history request - Authorization header present: {authorization is not None}")
    
    if not authorization:
        logger.warning("Chat history request: No authorization header provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No token provided"
        )
    
    
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    token = token.strip() if token else None  
    logger.info(f"Chat history request - Token extracted (first 20 chars): {token[:20] if token else 'None'}...")
    logger.info(f"Chat history request - Token length: {len(token) if token else 0}")
    logger.info(f"Chat history request - SECRET_KEY (first 10 chars): {settings.SECRET_KEY[:10] if settings.SECRET_KEY else 'None'}...")
    
    user_id = verify_token(token)
    if user_id is None:
        logger.warning(f"Chat history request: Invalid token - user_id is None")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    logger.info(f"Chat history request - Valid token for user_id: {user_id}")
    
    messages = ChatHistoryService.get_user_chat_history(db, user_id, limit=limit, session_id=session_id)
    
    history_items = [
        ChatHistoryItem(
            id=msg["id"],
            role=msg["role"],
            content=msg["content"],
            created_at=msg["created_at"],
            sources=msg.get("sources", []),
            session_id=msg["session_id"]
        )
        for msg in messages
    ]
    
    return ChatHistoryResponse(
        messages=history_items,
        total_count=len(history_items)
    )

@router.delete("/chat/history/{message_id}")
async def delete_chat_message(
    message_id: int,
    db: Session = Depends(get_db),
    token: str = None
):
    """
    Delete a specific chat message.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No token provided"
        )
    
    user_id = verify_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    result = ChatHistoryService.delete_message(db, user_id, message_id)
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result["error"]
        )
    
    return {"success": True, "message": "Message deleted successfully"}

@router.delete("/chat/history")
async def clear_chat_history(
    db: Session = Depends(get_db),
    authorization: str = Header(None, alias="Authorization"), 
    session_id: str = None
):
    """
    Clear all or specific session chat history.
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No token provided"
        )
    
    
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    
    user_id = verify_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    result = ChatHistoryService.clear_user_history(db, user_id, session_id=session_id)
    
    return {
        "success": result["success"],
        "deleted_count": result["deleted_count"]
    }


@router.post("/document/upload")
async def upload_and_process_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    token: str = None
):
    """
    Upload a PDF document and automatically create embeddings and add to vector store.
    
    This endpoint:
    1. Receives a PDF file upload
    2. Saves it temporarily
    3. Extracts text and creates embeddings
    4. Adds to FAISS vector store
    5. Returns document_id for future queries
    
    Args:
        file: PDF file to upload
        token: JWT token (optional, for future user association)
        
    Returns:
        {
            "success": bool,
            "document_id": str,
            "message": str,
            "file_name": str
        }
    """
    logger.info(f"Document upload request received for file: {file.filename}")
    
    # Check if RAGPipeline is available
    if rag_pipeline is None:
        logger.error("RAGPipeline is not initialized")
        raise HTTPException(
            status_code=500,
            detail="Document processing service is not available. Please try again later."
        )
    
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        logger.warning(f"Invalid file type: {file.filename}")
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )
    
    # Validate file size (max 50MB)
    contents = await file.read()
    file_size_mb = len(contents) / (1024 * 1024)
    if file_size_mb > 50:
        logger.warning(f"File too large: {file_size_mb}MB")
        raise HTTPException(
            status_code=400,
            detail="File size must be less than 50MB"
        )
    
    temp_file_path = None
    try:
        # Create a temporary file
        temp_dir = tempfile.gettempdir()
        document_id = str(uuid.uuid4())
        temp_file_path = os.path.join(temp_dir, f"{document_id}.pdf")
        
        # Save uploaded file temporarily
        with open(temp_file_path, "wb") as temp_file:
            temp_file.write(contents)
        
        logger.info(f"Temporary file saved: {temp_file_path}")
        
        # Process and embed the document
        logger.info(f"Starting document processing and embedding for: {document_id}")
        success, message = await rag_pipeline.process_and_embed_document(
            temp_file_path,
            document_id
        )

        if not success:
            logger.error(f"Document processing failed: {message}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to process document: {message}"
            )

        logger.info(f"Document {document_id} processed successfully")

        # Generate initial analysis of the document
        logger.info(f"Generating initial analysis for document: {document_id}")
        analysis = await rag_pipeline.generate_document_analysis(document_id)

        return {
            "success": True,
            "document_id": document_id,
            "message": "✅ Document uploaded and processed successfully! Here's an analysis of your document:",
            "analysis": analysis,
            "file_name": file.filename
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading document: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error uploading document: {str(e)}"
        )
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
                logger.info(f"Temporary file cleaned up: {temp_file_path}")
            except Exception as e:
                logger.warning(f"Failed to clean up temporary file: {e}")





@router.post("/document/preview")
async def preview_legal_document(payload: dict, db: Session = Depends(get_db), token: str = None):
    """
    Generate a preview of the legal document with intelligent analysis.
    
    Payload example:
    {
        "document_type": "complaint",
        "query": "I need a complaint against a landlord for failing to return security deposit",
        "metadata": {
            "name": "John Doe",
            "address": "123 Main St",
            "phone_number": "+1234567890",
            "additional_details": "..."
        }
    }
    
    Returns:
    - If information is insufficient: {"need_more_info": true, "message": "...", "missing": [...]}
    - If information is sufficient: {"success": true, "preview": "...", "document_type": "..."}
    """
    try:
        user_id = None
        if token:
            user_id = verify_token(token)
            if user_id is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

        document_type = payload.get("document_type")
        query = payload.get("query")
        metadata = payload.get("metadata", {}) or {}

        if not query or not document_type:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing 'query' or 'document_type'")

        
        missing = []
        if not metadata.get("name"):
            missing.append("name")
        if not metadata.get("address"):
            missing.append("address")
        if not metadata.get("phone_number"):
            missing.append("phone_number")

        if missing:
            return {
                "need_more_info": True,
                "missing": missing,
                "message": "Please provide the following required fields: " + ", ".join(missing)
            }

        
        logger.info(f"Generating preview for document_type: {document_type}")
        preview_text, feedback_message, missing_details = await document_service.generate_document_text(
            document_type=document_type,
            user_query=query,
            metadata=metadata,
            user_id=user_id,
            skip_analysis=False  
        )
        
        
        if preview_text is None and feedback_message:
            return {
                "need_more_info": True,
                "message": feedback_message,
                "missing_details": missing_details or []
            }
        
        
        logger.info(f"Preview generated successfully, length: {len(preview_text)}")
        return {
            "success": True,
            "preview": preview_text,
            "document_type": document_type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating preview: {str(e)}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
    
@router.post("/document/generate")
async def generate_legal_document(payload: dict, db: Session = Depends(get_db), token: str = None):
    """
    Generate a legal document (complaint, affidavit, agreement, etc.) as a PDF.

    Payload example:
    {
        "document_type": "complaint",
        "query": "I need a complaint against a landlord for failing to return security deposit",
        "metadata": {
            "name": "John Doe",
            "address": "123 Main St",
            "phone_number": "+1234567890",
            "additional_details": "Additional context..."
        }
    }
    """
    try:
        user_id = None
        if token:
            user_id = verify_token(token)
            if user_id is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

        document_type = payload.get("document_type")
        query = payload.get("query")
        metadata = payload.get("metadata", {}) or {}

        if not query or not document_type:
            logger.error("Missing query or document_type in request")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing 'query' or 'document_type'")

        
        missing = []
        if not metadata.get("name"):
            missing.append("name")
        if not metadata.get("address"):
            missing.append("address")
        if not metadata.get("phone_number"):
            missing.append("phone_number")

        if missing:
            logger.warning(f"Missing required fields: {missing}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required fields: {', '.join(missing)}"
            )

        
        logger.info(f"Starting PDF generation for document_type: {document_type}, user: {metadata.get('name')}")
        logger.debug(f"Query length: {len(query)}, Metadata keys: {list(metadata.keys())}")
        
        pdf_bytes = await document_service.generate_document_pdf(
            document_type=document_type,
            user_query=query,
            metadata=metadata,
            user_id=user_id
        )
        
        if not pdf_bytes or len(pdf_bytes) == 0:
            logger.error("PDF generation returned empty bytes")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="PDF generation failed - empty output"
            )
        
        logger.info(f"PDF generated successfully: {len(pdf_bytes)} bytes")

        from fastapi.responses import StreamingResponse
        from io import BytesIO

        buf = BytesIO(pdf_bytes)
        buf.seek(0)
        filename = f"{document_type}_{metadata.get('name', 'user').replace(' ', '_')}.pdf"
        
        return StreamingResponse(
            buf,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=\"{filename}\""}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error generating document: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate document: {str(e)}"
        )
    


@router.post("/multilingual/detect", response_model=LanguageDetectionResponse)
async def detect_language(request: LanguageDetectionRequest):
    """
    Detect the language of the provided text.
    
    Args:
        request: Contains text to analyze
        
    Returns:
        Language detection result with language code and name
    """
    try:
        result = TranslationService.detect_language(request.text)
        
        return LanguageDetectionResponse(
            success=result["success"],
            language_code=result["language_code"],
            language_name=result["language_name"],
            confidence=result["confidence"],
            error=result.get("error")
        )
    except Exception as e:
        logger.error(f"Error in language detection endpoint: {e}")
        return LanguageDetectionResponse(
            success=False,
            language_code="en",
            language_name="English",
            confidence=0.0,
            error=str(e)
        )


@router.post("/multilingual/translate", response_model=TranslationResponse)
async def translate_text(request: TranslationRequest):
    """
    Translate text from source language to target language.
    
    Args:
        request: Contains text and language specifications
        
    Returns:
        Translation result
    """
    try:
        result = TranslationService.translate_text(
            text=request.text,
            source_lang=request.source_language,
            target_lang=request.target_language
        )
        
        return TranslationResponse(
            success=result["success"],
            translated_text=result["translated_text"],
            source_language=result["source_language"],
            target_language=result["target_language"],
            error=result.get("error")
        )
    except Exception as e:
        logger.error(f"Error in translation endpoint: {e}")
        return TranslationResponse(
            success=False,
            translated_text=request.text,
            source_language=request.source_language,
            target_language=request.target_language,
            error=str(e)
        )


@router.get("/multilingual/languages", response_model=SupportedLanguagesResponse)
async def get_supported_languages():
    """
    Get list of all supported languages.
    
    Returns:
        Dictionary of language codes and names
    """
    try:
        languages = TranslationService.get_supported_languages()
        
        return SupportedLanguagesResponse(
            languages=languages,
            total_count=len(languages)
        )
    except Exception as e:
        logger.error(f"Error getting supported languages: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/multilingual/chat", response_model=MultilingualChatResponse)
async def multilingual_chat(
    request: MultilingualChatRequest,
    agent_service: AgentService = Depends(get_agent_service),
    db: Session = Depends(get_db),
    authorization: str = Header(None, alias="Authorization")
):
    """
    Handle multilingual chat requests.
    
    Process:
    1. Detect user's language (if not provided)
    2. Translate query to English
    3. Process with existing chat/RAG system
    4. Translate response back to user's language
    5. Save chat history in both languages
    
    Args:
        request: Multilingual chat request
        agent_service: Agent service for processing
        db: Database session
        authorization: JWT token for authentication
        
    Returns:
        Response in user's language with metadata
    """
    try:
        user_id = None
        
        
        if authorization:
            token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
            token = token.strip() if token else None
            
            if token:
                user_id = verify_token(token)
                if user_id:
                    logger.info(f"Multilingual chat: Authenticated user_id: {user_id}")
        
        
        detected_language = request.user_language
        if detected_language == 'auto' or not detected_language:
            detection_result = TranslationService.detect_language(request.query)
            if detection_result["success"]:
                detected_language = detection_result["language_code"]
                logger.info(f"Detected language: {detected_language}")
            else:
                detected_language = 'en' 
        
        
        english_query = request.query
        if detected_language != 'en':
            success, translated_query, _ = TranslationService.translate_to_english(
                request.query, 
                detected_language
            )
            if success:
                english_query = translated_query
                logger.info(f"Translated query to English: {english_query[:100]}...")
        
        
        previous_history = []
        if user_id:
            previous_history = ChatHistoryService.get_recent_context(db, user_id, num_messages=10)

        
        combined_history = []
        if previous_history:
            combined_history.extend([Message(role=msg.get("role"), content=msg.get("content")) for msg in previous_history])
        if request.chat_history:
            
            for item in request.chat_history:
                try:
                    if isinstance(item, Message):
                        combined_history.append(item)
                    elif isinstance(item, dict):
                        combined_history.append(Message(role=item.get("role"), content=item.get("content")))
                    else:
                        
                        combined_history.append(Message.parse_obj(item))
                except Exception:
                    logger.warning(f"Skipping malformed history item: {item}")

        logger.debug(f"Multilingual combined_history length: {len(combined_history)}")

        
        from app.models.chat_models import ChatRequest
        agent_request = ChatRequest(
            query=english_query,
            chat_history=combined_history,
            document_ids=request.document_ids or [],
            user_id=user_id,
            session_id=request.session_id
        )
        
        agent_response = await agent_service.handle_chat_query(agent_request)
        english_answer = agent_response.answer
        
        
        final_answer = english_answer
        if detected_language != 'en':
            success, translated_answer = TranslationService.translate_from_english(
                english_answer,
                detected_language
            )
            if success:
                final_answer = translated_answer
                logger.info(f"Translated answer to {detected_language}")
        
        
        if user_id:
            try:
                session_id = request.session_id or str(uuid.uuid4())
                
                
                ChatHistoryService.save_chat_message(
                    db, user_id, "user", request.query, session_id=session_id
                )
                
                
                ChatHistoryService.save_chat_message(
                    db, user_id, "assistant", final_answer,
                    sources=agent_response.sources, session_id=session_id
                )
                
                logger.info(f"Saved multilingual chat to history")
            except Exception as e:
                logger.error(f"Error saving multilingual chat history: {e}")
        
        
        return MultilingualChatResponse(
            success=True,
            answer=final_answer,
            detected_language=detected_language,
            english_query=english_query if detected_language != 'en' else None,
            english_answer=english_answer if detected_language != 'en' else None,
            sources=agent_response.sources or [],
            error=None
        )
        
    except Exception as e:
        logger.error(f"Error in multilingual chat: {e}", exc_info=True)
        return MultilingualChatResponse(
            success=False,
            answer="Sorry, I encountered an error processing your request.",
            detected_language=request.user_language or 'en',
            english_query=None,
            english_answer=None,
            sources=[],
            error=str(e)
        )