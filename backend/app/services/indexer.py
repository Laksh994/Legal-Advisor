import os
import logging
from typing import List
from app.core.config import settings
from app.services.document_processor import DocumentProcessor
from app.services.embedding_generator import EmbeddingGenerator
from app.services.vector_store_manager import VectorStoreManager

logger = logging.getLogger(__name__)


async def build_faiss_index():
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)

    logger.info(f"Starting indexing of files in: {upload_dir}")

    processor = DocumentProcessor()
    embedder = EmbeddingGenerator()
    vs_manager = VectorStoreManager(index_path=settings.VECTOR_STORE_PATH)

    
    existing_docs = set()
    for meta in vs_manager.metadata_list:
        doc_id = meta.get("doc_id")
        if doc_id:
            existing_docs.add(doc_id)

    logger.info(f"Already indexed documents: {existing_docs}")

    files = sorted(os.listdir(upload_dir))
    if not files:
        logger.info("No files found in uploads directory to index.")
        return vs_manager

    for filename in files:
        file_path = os.path.join(upload_dir, filename)

        
        if not filename.lower().endswith(".pdf"):
            logger.info(f"Skipping non-PDF file: {filename}")
            continue

        
        if filename in existing_docs:
            logger.info(f"Skipping already indexed file: {filename}")
            continue

        try:
            logger.info(f"Processing file: {filename}")
            text = processor.extract_text_from_pdf(file_path)

            if not text or not text.strip():
                logger.warning(f"No text extracted from {filename}; skipping.")
                continue

            chunks = processor.chunk_text(
                text,
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP
            )

            if not chunks:
                logger.warning(f"No chunks produced for {filename}; skipping.")
                continue

            logger.info(f"Generated {len(chunks)} chunks for {filename}")

            embeddings = await embedder.generate_embeddings(
                chunks, task_type="retrieval_document"
            )

            if embeddings is None:
                logger.error(f"Failed to generate embeddings for {filename}; skipping.")
                continue

            
            metadata_entries = []
            for idx, chunk in enumerate(chunks):
                metadata_entries.append({
                    "doc_id": filename,
                    "chunk_text": chunk,
                    "chunk_index": idx,
                    "source_document": filename
                })

            
            vs_manager.add_embeddings(embeddings, metadata_entries)

            logger.info(
                f"Indexed {len(chunks)} chunks for {filename}. "
                f"Current index size: {vs_manager.get_index_size()}"
            )

        except Exception as e:
            logger.exception(f"Error processing file {filename}: {e}")

    logger.info(
        f"Indexing complete. Final index size: {vs_manager.get_index_size()}"
    )

    return vs_manager
