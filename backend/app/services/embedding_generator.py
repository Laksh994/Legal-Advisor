import numpy as np
from typing import List, Optional
from app.core.config import settings
import logging
import os

logger = logging.getLogger(__name__)

class EmbeddingGenerator:
    """
    Generates embeddings using Sentence Transformers.
    This is used exclusively for document and query embeddings in the RAG pipeline.
    """
    
    def __init__(self):
        self.embedding_model = None
        self._initialize_sentence_transformer()

    def _initialize_sentence_transformer(self):
        """Initialize Sentence Transformers model with multiple fallback approaches."""
        success = False
        
        
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading SentenceTransformer model: {settings.DEFAULT_EMBEDDING_MODEL_NAME}")
            self.embedding_model = SentenceTransformer(settings.DEFAULT_EMBEDDING_MODEL_NAME)
            logger.info(f"✅ Successfully loaded SentenceTransformer model: {settings.DEFAULT_EMBEDDING_MODEL_NAME}")
            success = True
        except ImportError as e:
            logger.warning(f"❌ Package 'sentence-transformers' not found: {e}")
        except Exception as e:
            logger.warning(f"❌ Failed to load SentenceTransformer model: {e}")
            import traceback
            logger.warning(f"Full traceback: {traceback.format_exc()}")
        
        
        if not success:
            try:
                logger.info("Attempting to fix TensorFlow/Keras compatibility...")
                os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
                from sentence_transformers import SentenceTransformer
                self.embedding_model = SentenceTransformer(settings.DEFAULT_EMBEDDING_MODEL_NAME)
                logger.info(f"✅ Successfully loaded SentenceTransformer with TF fix: {settings.DEFAULT_EMBEDDING_MODEL_NAME}")
                success = True
            except Exception as e:
                logger.warning(f"❌ TF fix approach failed: {e}")
        
        
        if not success:
            try:
                logger.info("Falling back to TF-IDF based embeddings...")
                from sklearn.feature_extraction.text import TfidfVectorizer
                
                class SimpleEmbeddingModel:
                    def __init__(self):
                        self.vectorizer = TfidfVectorizer(max_features=384, stop_words='english')
                        self.is_fitted = False
                    
                    def encode(self, texts, convert_to_numpy=True):
                        if not self.is_fitted:
                            self.vectorizer.fit(texts)
                            self.is_fitted = True
                        
                        embeddings = self.vectorizer.transform(texts).toarray()
                        if convert_to_numpy:
                            return embeddings.astype(np.float32)
                        return embeddings
                
                self.embedding_model = SimpleEmbeddingModel()
                logger.info("✅ Successfully loaded TF-IDF fallback embedding model")
                success = True
            except Exception as e:
                logger.error(f"❌ TF-IDF fallback also failed: {e}")
        
        
        if not self.embedding_model:
            logger.error("❌ CRITICAL: No embedding model could be loaded!")
            logger.error("This will cause all embedding operations to fail.")
            logger.error("Please try: pip install sentence-transformers")

    async def generate_embeddings(self, texts: List[str], task_type: str = "retrieval_document") -> Optional[np.ndarray]:
        """
        Generate embeddings for a list of texts using Sentence Transformers.
        
        Args:
            texts: List of text strings to embed
            task_type: Type of task ('retrieval_document' or 'retrieval_query') - for compatibility
        
        Returns:
            NumPy array of embeddings with shape (len(texts), embedding_dim)
        """
        if not self.embedding_model:
            logger.error("No embedding model is available.")
            return None

        
        non_empty_texts = [text.strip() for text in texts if text and text.strip()]
        if not non_empty_texts:
            logger.error("No valid texts provided for embedding generation.")
            return None

        logger.info(f"Generating {len(non_empty_texts)} embeddings using SentenceTransformer ({settings.DEFAULT_EMBEDDING_MODEL_NAME})")

        try:
            
            embeddings = self.embedding_model.encode(non_empty_texts, convert_to_numpy=True)
            return embeddings.astype(np.float32)
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}", exc_info=True)
            return None
