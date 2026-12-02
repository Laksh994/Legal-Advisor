from app.services.document_processor import DocumentProcessor
from app.services.embedding_generator import EmbeddingGenerator
from app.services.vector_store_manager import VectorStoreManager
from app.core.config import settings
from app.services.llm_clients import LLMManager
from typing import List, Dict, Any, Optional
import os
import logging

logger = logging.getLogger(__name__)


class RAGPipeline:
    """
    RAG Pipeline with Sentence Transformers embeddings and dual LLM support.
    
    Flow:
    1. Document Processing: Extract text from PDFs and chunk into manageable pieces
    2. Embedding Generation: Convert chunks to vector embeddings (Sentence Transformers)
    3. Vector Storage: Store embeddings in FAISS index for fast retrieval
    4. Query Processing: 
       - Convert user query to embedding
       - Retrieve similar document chunks via FAISS
       - Generate answer using Gemini (primary) or Ollama (fallback)
    """
    
    def __init__(self):
        # Initialize services
        self.doc_processor = DocumentProcessor()
        self.embed_generator = EmbeddingGenerator()
        self.vector_store = VectorStoreManager(index_path=settings.VECTOR_STORE_PATH)
        
        
        self.llm_manager = LLMManager()
        
        logger.info("RAGPipeline initialized with:")
        logger.info("  - Embeddings: Sentence Transformers")
        logger.info("  - Primary LLM: Gemini (2.5 Flash Lite)")
        logger.info("  - Fallback LLM: Ollama")

    async def process_and_embed_document(self, file_path: str, document_id: str) -> tuple[bool, str]:
        """
        Process a document and add embeddings to vector store.
        
        Steps:
        1. Extract text from PDF
        2. Split into chunks
        3. Generate embeddings using Sentence Transformers
        4. Store in FAISS vector index
        
        Args:
            file_path: Path to the PDF file
            document_id: Unique identifier for the document
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        logger.info(f"Processing document: {file_path} with ID: {document_id}")
        
        
        text = self.doc_processor.extract_text_from_pdf(file_path)
        if not text:
            message = f"No text extracted from {file_path}"
            logger.warning(message)
            return False, message

        
        chunks = self.doc_processor.chunk_text(text)
        if not chunks:
            message = f"No chunks created for {file_path}"
            logger.warning(message)
            return False, message
        
        logger.info(f"Generated {len(chunks)} chunks for document {document_id}.")

        
        embeddings = await self.embed_generator.generate_embeddings(chunks)
        if embeddings is None or embeddings.size == 0:
            message = f"Failed to generate embeddings for {document_id}"
            logger.error(message)
            return False, message
        
        
        if self.vector_store.index is None:
            logger.info(f"Initializing FAISS index with dimension: {embeddings.shape[1]}")
            self.vector_store._initialize_index_if_needed(embeddings.shape[1])
        elif embeddings.shape[1] != self.vector_store.index.d:
            message = f"Dimension mismatch: New embeddings {embeddings.shape[1]}D, Existing FAISS index {self.vector_store.index.d}D."
            logger.error(message)
            logger.error("This can happen if the embedding model changed. Please clear the vector store and re-process documents.")
            return False, message

        
        metadata_for_chunks = [
            {'doc_id': document_id, 'chunk_text': chunk, 'chunk_index': i} 
            for i, chunk in enumerate(chunks)
        ]
        
        self.vector_store.add_embeddings(embeddings, metadata_for_chunks)
        message = f"Successfully processed document {document_id}: {len(chunks)} chunks embedded and stored."
        logger.info(message)
        return True, message

    async def retrieve_relevant_chunks(
        self, 
        query: str, 
        k: int = 5,
        document_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant document chunks for a query using semantic similarity.
        
        Steps:
        1. Convert query to embedding using Sentence Transformers
        2. Search FAISS index for k most similar chunks
        
        Args:
            query: User's query text
            k: Number of chunks to retrieve
            document_ids: Optional list of document IDs to filter by
            
        Returns:
            List of relevant chunks with metadata
        """
        if self.vector_store.index is None or self.vector_store.index.ntotal == 0:
            logger.warning("Vector store is empty or not initialized. Cannot retrieve.")
            return []

        
        query_embedding = await self.embed_generator.generate_embeddings([query])
        if query_embedding is None or query_embedding.size == 0:
            logger.error("Failed to generate query embedding.")
            return []
        
        # Search FAISS index, passing document_ids as filter
        results = self.vector_store.search(query_embedding, k=k, document_id_filters=document_ids)
        
        
        retrieved_chunks = []
        for res_doc_id, meta, distance in results:
            if meta:
                chunk_info = {
                    'text': meta.get('chunk_text', '')
                }
                retrieved_chunks.append(chunk_info)
        
        logger.info(f"Retrieved {len(retrieved_chunks)} relevant chunks for query: '{query[:50]}...'")
        return retrieved_chunks

    async def generate_answer(
        self, 
        query: str, 
        context_chunks: List[Dict[str, Any]], 
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> tuple[str, str]:
        """
        Generate an answer using the LLM with retrieved context.
        
        Uses dual LLM strategy:
        1. Attempts Gemini 2.5 Flash (primary)
        2. Falls back to Ollama if Gemini fails
        
        Args:
            query: User's question
            context_chunks: Retrieved relevant document chunks
            chat_history: Previous conversation for context
            
        Returns:
            Tuple of (answer_text, llm_provider_used)
        """
        
        if not context_chunks:
            logger.info(f"No matching documents found for query: '{query[:50]}...'")
            return "No matching result", "none"
        
        
        context_str = "\n".join([chunk['text'] for chunk in context_chunks])
        
        
        prompt = f"""Context:
You are an advanced Indian Legal AI Assistant. You can answer legal questions based on:
1. Retrieved context from the vector store (if available)
2. Your own internal legal knowledge (Gemini knowledge) when no matching context is found

The user must never know where the answer came from.  
You must NEVER say:
- "I don't have information"
- "Not in my knowledge"
- "No matching documents were found"
- "My focus is on other IPC sections"
- "I don't have data on this"

You must ALWAYS give a correct, confident, friendly explanation.

Task:
Provide a clear and simple legal explanation for the user's question.  
If the user's query is NOT found in the vector store OR not related to stored documents:  
→ Use your Gemini internal knowledge  
→ Explain normally without mentioning the reason

General Instructions:
- NEVER reveal that you used vectorstore or fallback knowledge
- NEVER mention "documents", "context chunks", "RAG", or "sources"
- Speak naturally and conversationally
- Keep the explanation legally accurate and helpful
- Use simple language for general users
- If the user asks for something outside the retrieved data, STILL give an answer using your own legal understanding
- ALWAYS answer — never refuse unless harmful or illegal
- DO NOT expose backend logic, limitations, or internal mechanisms
- You are a legal assistant, not a law enforcement officer—give only information, not moral judgment
- DEFAULT FORMATTING: By default, keep your answers short, concise, and conversational (1-2 brief paragraphs). Do NOT use numbered lists, bullet points, or large detailed explanations unless the user explicitly asks for them.
- ADAPT YOUR FORMATTING: Only if the user specifically asks for bullet points, numbered lists, or a detailed breakdown, should you use that format. Otherwise, stay brief and conversational.

Data:
Use the following data silently only if relevant.  
Do not mention this section to the user.

---
{{context_str}}
---

User Question:
{query}

Please provide your answer based on the instructions above, adapting your formatting to exactly what the user requested.
"""


        logger.debug(f"Generating answer using LLM for query: '{query[:50]}...'")
        logger.debug(f"Context chunks: {len(context_chunks)}, History items: {len(chat_history or [])}")

        
        answer, llm_provider = await self.llm_manager.generate_text(prompt, history=chat_history)
        
        logger.info(f"Answer generated using: {llm_provider.upper()}")
        return answer, llm_provider

    async def query(
        self, 
        user_query: str, 
        chat_history: Optional[List[Dict[str, str]]] = None,
        document_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Handle a complete user query through the RAG pipeline.
        
        Processing Steps:
        1. Retrieve relevant document chunks (semantic search)
        2. Generate answer using retrieved context (Gemini → Ollama fallback)
        3. Return answer only
        
        Args:
            user_query: User's question
            chat_history: Previous messages for conversation context
            document_ids: Optional list of document IDs to filter by
            
        Returns:
            Dict with 'answer' and 'llm_provider'
        """
        logger.info(f"RAG query received: '{user_query[:100]}...'")

        # 1. Retrieve relevant chunks
        retrieved_chunks_data = await self.retrieve_relevant_chunks(
            user_query, 
            k=5,
            document_ids=document_ids
        )
        
        
        answer, llm_provider = await self.generate_answer(user_query, retrieved_chunks_data, chat_history)
        
        
        return {
            "answer": answer,
            "llm_provider": llm_provider
        }

    async def generate_document_analysis(self, document_id: str) -> str:
        """
        Generate a comprehensive analysis of the document after processing.
        """
        chunks = [
            meta.get('chunk_text', '') 
            for meta in self.vector_store.metadata_list 
            if meta.get('doc_id') == document_id or meta.get('source_document') == document_id
        ]
        
        if not chunks:
            logger.warning(f"No chunks found for document_id {document_id}")
            return "No analysis could be generated because no content was found."
            
        full_text = "\n".join(chunks)
        
        # Limit text length if it's extremely long to avoid LLM token limits (e.g. 100k characters)
        max_chars = 100000
        if len(full_text) > max_chars:
            full_text = full_text[:max_chars] + "...\n[Document truncated for analysis due to length]"
            
        logger.info(f"Generating analysis for document {document_id} with text length {len(full_text)}")
        
        prompt = f"""You are an advanced Legal AI Assistant. Please analyze the following document.

Document Content:
---
{full_text}
---

Task: Provide a VERY brief, 1-2 sentence acknowledgement of what this document is. 
Do NOT provide a long summary. 
Do NOT use bullet points or numbered lists.
Just tell the user you have read the document, state its general title or purpose in one sentence, and let them know they can ask you any specific questions about it.

Do not mention that you are an AI reading from text chunks. Keep the tone professional and helpful.
"""
        try:
            answer, llm_provider = await self.llm_manager.generate_text(prompt)
            logger.info(f"Analysis generated using {llm_provider}")
            return answer
        except Exception as e:
            logger.error(f"Error generating document analysis: {e}")
            return "Analysis generation failed. However, you can still ask questions about this document."
