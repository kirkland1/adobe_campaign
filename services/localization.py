"""
Localization utilities for campaign content.
"""
from typing import Optional, Dict
import logging
from ai.openai_client import OpenAIClient

logger = logging.getLogger(__name__)


class LocalizationService:
    """Handles localization and translation of campaign copy."""

    def __init__(self):
        self.client = OpenAIClient()

    def translate_copy(self, text: str, target_language: Optional[str]) -> Dict[str, Optional[str]]:
        """Translate text into the target language using OpenAI."""
        target_language = (target_language or "").strip()
        if not target_language or target_language.lower() in {"english", "en"}:
            return {
                "translated": False,
                "language": "English",
                "translated_text": None
            }

        try:
            translated_text = self.client.translate_text(text, target_language)
            return {
                "translated": True,
                "language": target_language,
                "translated_text": translated_text
            }
        except Exception as exc:
            logger.error("Failed to translate copy to %s: %s", target_language, exc)
            return {
                "translated": False,
                "language": target_language,
                "translated_text": None,
                "error": str(exc)
            }


