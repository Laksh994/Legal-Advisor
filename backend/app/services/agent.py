from app.services.rag_pipeline import RAGPipeline
from app.models.chat_models import ChatRequest, ChatResponse
import logging
import os

logger = logging.getLogger(__name__) 

class AgentService:
    def __init__(self, rag_pipeline=None):
        self.rag_pipeline = rag_pipeline if rag_pipeline else RAGPipeline()
        logger.info("AgentService initialized.")

    
    async def handle_chat_query(self, request: ChatRequest) -> ChatResponse:
        """
        Agent handles chat query through RAG pipeline.
        
        Process:
        1. Retrieve relevant documents using semantic search
        2. Generate answer with Gemini (primary) or Ollama (fallback)
        3. Return answer only
        """
        logger.info(f"Agent handling chat query: {request.query}")

        result = await self.rag_pipeline.query(
            user_query=request.query,
            chat_history=[msg.dict() for msg in (request.chat_history or [])],
            document_ids=request.document_ids
        )
        
        
        llm_used = result.get("llm_provider", "unknown")
        logger.info(f"Answer generated using {llm_used.upper()}")
        
        return ChatResponse(
            answer=result["answer"], 
            sources=[]
        )

