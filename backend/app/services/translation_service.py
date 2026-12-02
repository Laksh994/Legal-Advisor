import logging
from typing import Dict, Optional, Tuple
from langdetect import detect, DetectorFactory
from deep_translator import GoogleTranslator
import re
DetectorFactory.seed = 0
logger = logging.getLogger(__name__)
class TranslationService:
    """Handles language detection and translation"""
    
    
    SUPPORTED_LANGUAGES = {
        'en': 'English',
        'hi': 'Hindi',
        'ta': 'Tamil',
        'te': 'Telugu',
        'ml': 'Malayalam',
        'kn': 'Kannada',
        'bn': 'Bengali',
        'mr': 'Marathi',
        'gu': 'Gujarati',
        'pa': 'Punjabi',
        'ur': 'Urdu',
        'es': 'Spanish',
        'fr': 'French',
        'de': 'German',
        'zh-cn': 'Chinese (Simplified)',
        'ar': 'Arabic',
    }
    
    @staticmethod
    def is_english_text(text: str) -> bool:
        """
        Check if text is likely English by analyzing characters.
        Returns True if text contains primarily ASCII characters.
        """
        if not text:
            return False
        
        
        cleaned = re.sub(r'[^\w]', '', text)
        if not cleaned:
            return False
        
        
        ascii_count = sum(1 for c in cleaned if ord(c) < 128)
        total_count = len(cleaned)
        
        
        ascii_ratio = ascii_count / total_count if total_count > 0 else 0
        
        return ascii_ratio > 0.8
    
    @staticmethod
    def detect_language(text: str) -> Dict[str, any]:
        """
        Detect the language of input text.
        
        Args:
            text: Input text to detect language
            
        Returns:
            dict: {
                "success": bool,
                "language_code": str,
                "language_name": str,
                "confidence": float,
                "error": str or None
            }
        """
        try:
            if not text or not text.strip():
                return {
                    "success": False,
                    "language_code": None,
                    "language_name": None,
                    "confidence": 0.0,
                    "error": "Empty text provided"
                }
            
            
            if TranslationService.is_english_text(text):
                logger.info(f"Text detected as English (ASCII check)")
                return {
                    "success": True,
                    "language_code": "en",
                    "language_name": "English",
                    "confidence": 0.95,
                    "error": None
                }
            
            
            detected_lang = detect(text)
            
            
            
            if detected_lang in ['sw', 'so', 'cy', 'no', 'da'] and len(text.split()) <= 5:
                
                
                if TranslationService.is_english_text(text):
                    detected_lang = 'en'
                    logger.info(f"Overriding detection to English (was {detected_lang})")
            
            
            lang_name = TranslationService.SUPPORTED_LANGUAGES.get(
                detected_lang, 
                "Unknown"
            )
            
            logger.info(f"Detected language: {detected_lang} ({lang_name})")
            
            return {
                "success": True,
                "language_code": detected_lang,
                "language_name": lang_name,
                "confidence": 0.95,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error detecting language: {e}")
            
            return {
                "success": True,
                "language_code": "en",
                "language_name": "English",
                "confidence": 0.0,
                "error": str(e)
            }
    
    @staticmethod
    def translate_text(
        text: str, 
        source_lang: str = 'auto', 
        target_lang: str = 'en'
    ) -> Dict[str, any]:
        """
        Translate text from source language to target language.
        
        Args:
            text: Text to translate
            source_lang: Source language code (default: 'auto' for auto-detection)
            target_lang: Target language code (default: 'en')
            
        Returns:
            dict: {
                "success": bool,
                "translated_text": str,
                "source_language": str,
                "target_language": str,
                "error": str or None
            }
        """
        try:
            if not text or not text.strip():
                return {
                    "success": False,
                    "translated_text": "",
                    "source_language": source_lang,
                    "target_language": target_lang,
                    "error": "Empty text provided"
                }
            
            
            actual_source_lang = source_lang
            if source_lang == 'auto':
                detection = TranslationService.detect_language(text)
                if detection["success"]:
                    actual_source_lang = detection["language_code"]
            
            
            if actual_source_lang == target_lang:
                return {
                    "success": True,
                    "translated_text": text,
                    "source_language": actual_source_lang,
                    "target_language": target_lang,
                    "error": None
                }
            
            
            translator = GoogleTranslator(source=actual_source_lang, target=target_lang)
            translated = translator.translate(text)
            
            logger.info(f"Translated from {actual_source_lang} to {target_lang}")
            
            return {
                "success": True,
                "translated_text": translated,
                "source_language": actual_source_lang,
                "target_language": target_lang,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error translating text: {e}")
            return {
                "success": False,
                "translated_text": text,  
                "source_language": source_lang,
                "target_language": target_lang,
                "error": str(e)
            }
    
    @staticmethod
    def translate_to_english(text: str, source_lang: str = 'auto') -> Tuple[bool, str, str]:
        """
        Convenience method to translate text to English.
        
        Args:
            text: Text to translate
            source_lang: Source language code (default: 'auto')
            
        Returns:
            tuple: (success: bool, translated_text: str, detected_language: str)
        """
        
        detected_lang = source_lang
        if source_lang == 'auto':
            detection = TranslationService.detect_language(text)
            if detection["success"]:
                detected_lang = detection["language_code"]
        
        
        if detected_lang == 'en':
            return (True, text, 'en')
        
        
        result = TranslationService.translate_text(text, detected_lang, 'en')
        
        return (
            result["success"],
            result["translated_text"],
            detected_lang
        )
    
    @staticmethod
    def translate_from_english(text: str, target_lang: str) -> Tuple[bool, str]:
        """
        Convenience method to translate English text to target language.
        
        Args:
            text: English text to translate
            target_lang: Target language code
            
        Returns:
            tuple: (success: bool, translated_text: str)
        """
        
        if target_lang == 'en':
            return (True, text)
        
        result = TranslationService.translate_text(text, 'en', target_lang)
        return (result["success"], result["translated_text"])
    
    @staticmethod
    def get_supported_languages() -> Dict[str, str]:
        """
        Get list of supported languages.
        
        Returns:
            dict: Language code to language name mapping
        """
        return TranslationService.SUPPORTED_LANGUAGES.copy()
    
    @staticmethod
    def is_language_supported(language_code: str) -> bool:
        """
        Check if a language is supported.
        
        Args:
            language_code: Language code to check
            
        Returns:
            bool: True if supported, False otherwise
        """
        return language_code in TranslationService.SUPPORTED_LANGUAGES