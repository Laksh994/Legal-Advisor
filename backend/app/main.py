from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import router as api_router
from app.core.config import settings
import logging
from app.services.indexer import build_faiss_index
from app.models.database import init_db


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="A RAG-powered API for interacting with documents."
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],  
    allow_headers=["*"],  
)


app.include_router(api_router, prefix=settings.API_V1_STR)

@app.on_event("startup")
async def startup_event():
    logger.info("Application startup...")
    
    try:
        init_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.exception(f"Failed to initialize database on startup: {e}")
    
    
    try:
        from app.services.vector_store_manager import VectorStoreManager
        vs_manager = VectorStoreManager(index_path=settings.VECTOR_STORE_PATH)
        if vs_manager.index is not None:
            logger.info(f"FAISS index loaded. Total vectors: {vs_manager.get_index_size()}")
        else:
            logger.info("No existing FAISS index found. Index will be created when first document is processed.")
        
        
        import asyncio
        asyncio.create_task(process_new_files_background())
    except Exception as e:
        logger.exception(f"Failed to load FAISS index on startup: {e}")

async def process_new_files_background():
    """Process new files in the background without blocking startup"""
    try:
        import os
        from app.services.vector_store_manager import VectorStoreManager
        
        # Check if there are new files to process
        upload_dir = settings.UPLOAD_DIR
        if not os.path.exists(upload_dir):
            return
        
        vs_manager = VectorStoreManager(index_path=settings.VECTOR_STORE_PATH)
        existing_docs = set()
        for meta in vs_manager.metadata_list:
            doc_id = meta.get("doc_id")
            if doc_id:
                existing_docs.add(doc_id)
        
        files = [f for f in os.listdir(upload_dir) if f.lower().endswith(".pdf")]
        new_files = [f for f in files if f not in existing_docs]
        
        if new_files:
            logger.info(f"Found {len(new_files)} new file(s) to index in background: {new_files}")
            vs = await build_faiss_index()
            logger.info(f"Background indexing complete. Total vectors: {vs.get_index_size()}")
        else:
            logger.info("No new files to index.")
    except Exception as e:
        logger.exception(f"Error in background file processing: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Application shutdown...")
    

@app.get("/", tags=["Root"])
async def read_root():
    return {"message": f"Welcome to {settings.PROJECT_NAME}. Visit {settings.API_V1_STR}/docs for documentation."}
