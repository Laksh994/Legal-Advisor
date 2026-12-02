
import asyncio
import logging
from typing import List, Dict, Optional
import google.generativeai as genai
import ollama

from app.core.config import settings

logger = logging.getLogger(__name__)


class GeminiClient:
    """
    Gemini API client for text generation (Primary LLM).
    Uses Gemini 2.5 Flash Lite model by default.
    """
    
    def __init__(self):
        if not settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY not configured. GeminiClient will not be functional.")
            self.api_key = None
            self.model_name = None
            return
        
        try:
            self.api_key = settings.GEMINI_API_KEY
            self.model_name = settings.GEMINI_LLM_MODEL_NAME
            self.temperature = settings.GEMINI_TEMPERATURE
            
            
            genai.configure(api_key=self.api_key)
            logger.info(f"GeminiClient initialized with model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to initialize GeminiClient: {e}")
            self.api_key = None
            self.model_name = None

    def is_available(self) -> bool:
        """Check if Gemini client is properly configured."""
        return self.api_key is not None and self.model_name is not None

    async def generate_text(self, prompt: str, history: Optional[List[Dict[str, str]]] = None) -> str:
        """
        Generate text using Gemini API.
        
        Args:
            prompt: The user prompt
            history: Chat history for context
        
        Returns:
            Generated text response from Gemini
        """
        if not self.is_available():
            return None
        
        try:
            loop = asyncio.get_event_loop()
            
            
            history_str = ""
            if history:
                for item in history:
                    role = item.get("role", "user")
                    content = item.get("content", "")
                    if role == "assistant":
                        history_str += f"Assistant: {content}\n"
                    else:
                        history_str += f"User: {content}\n"

            combined_prompt = (history_str + "\n" + prompt) if history_str else prompt

            
            model = genai.GenerativeModel(
                model_name=self.model_name,
                generation_config={
                    "temperature": self.temperature,
                    "max_output_tokens": 2048,
                }
            )

            response = await loop.run_in_executor(
                None,
                lambda: model.generate_content(
                    combined_prompt,
                    safety_settings=[
                        {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
                        {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                        {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                        {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                    ]
                )
            )
            
            return response.text
            
        except Exception as e:
            logger.error(f"Error generating text with Gemini: {e}")
            return None


class OllamaClient:
    """
    Ollama client for text generation (Fallback LLM).
    Used when Gemini is unavailable or fails.
    """
    
    def __init__(self):
        if not settings.OLLAMA_MODEL_NAME:
            logger.warning("Ollama model name not configured. OllamaClient will not be functional.")
            self.model_name = None
            self.client = None
            return
        
        self.model_name = settings.OLLAMA_MODEL_NAME
        self.ollama_host = settings.OLLAMA_HOST
        self.temperature = settings.OLLAMA_TEMPERATURE
        logger.info(f"OllamaClient initialized with model: {self.model_name} at {self.ollama_host}")
        
        try:
            
            self.client = ollama.Client(host=self.ollama_host)
            
            
            self.client.list()
            logger.info(f"✅ Successfully connected to Ollama server at {self.ollama_host}")
        except Exception as e:
            logger.error(f"Could not connect to Ollama server at {self.ollama_host}: {e}")
            logger.error(f"Please ensure Ollama is running and model '{self.model_name}' is pulled")
            self.model_name = None
            self.client = None

    def is_available(self) -> bool:
        """Check if Ollama client is properly configured and connected."""
        return self.model_name is not None and self.client is not None

    async def generate_text(self, prompt: str, history: Optional[List[Dict[str, str]]] = None) -> str:
        """
        Generate text using Ollama.
        
        Args:
            prompt: The user prompt
            history: Chat history for context
        
        Returns:
            Generated text response from Ollama
        """
        if not self.is_available():
            return None
        
        
        messages = []
        if history:
            for item in history:
                messages.append({
                    "role": item.get("role", "user"),
                    "content": item.get("content", "")
                })
        messages.append({"role": "user", "content": prompt})
        
        try:
            loop = asyncio.get_event_loop()
            
            
            response_stream = await loop.run_in_executor(
                None,
                lambda: self.client.chat(
                    model=self.model_name,
                    messages=messages,
                    stream=True,
                    options={"temperature": self.temperature}
                )
            )
            
            full_response = ""
            for chunk in response_stream:
                if "message" in chunk and "content" in chunk["message"]:
                    full_response += chunk["message"]["content"]
            
            return full_response
            
        except Exception as e:
            logger.error(f"Error generating text with Ollama: {e}")
            return None


class LLMManager:
    """
    Manages dual LLM approach: Gemini (primary) with Ollama fallback.
    Automatically handles failover when primary LLM is unavailable.
    """
    
    def __init__(self):
        self.gemini_client = GeminiClient()
        self.ollama_client = OllamaClient()
        logger.info("LLMManager initialized with Gemini (primary) and Ollama (fallback)")

    async def generate_text(
        self, 
        prompt: str, 
        history: Optional[List[Dict[str, str]]] = None,
        force_ollama: bool = False
    ) -> tuple[str, str]:
        """
        Generate text with automatic failover from Gemini to Ollama.
        
        Args:
            prompt: The user prompt
            history: Chat history for context
            force_ollama: If True, skip Gemini and use Ollama directly
        
        Returns:
            Tuple of (response_text, llm_provider_used)
            Example: ("Hello, how can I help?", "gemini")
        """
        
        
        if not force_ollama and self.gemini_client.is_available():
            try:
                logger.info("Attempting to generate response using Gemini (primary LLM)...")
                response = await self.gemini_client.generate_text(prompt, history)
                
                if response is not None:
                    logger.info("✅ Successfully generated response using Gemini")
                    return response, "gemini"
                else:
                    logger.warning("Gemini returned None, falling back to Ollama")
            except Exception as e:
                logger.warning(f"Gemini generation failed: {e}, falling back to Ollama")
        
        
        if self.ollama_client.is_available():
            try:
                logger.info("Falling back to Ollama (fallback LLM)...")
                response = await self.ollama_client.generate_text(prompt, history)
                
                if response is not None:
                    logger.info("✅ Successfully generated response using Ollama (fallback)")
                    return response, "ollama"
                else:
                    logger.error("Ollama returned None")
            except Exception as e:
                logger.error(f"Ollama generation also failed: {e}")
        
        
        error_msg = "Both Gemini and Ollama LLMs are unavailable. Please check configuration and server status."
        logger.error(error_msg)
        return error_msg, "none"
