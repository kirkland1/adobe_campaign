"""
Brand compliance checks for generated campaign content.
"""
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class BrandComplianceChecker:
    """Performs simple brand compliance checks on generated copy."""

    def __init__(self, brand_keywords: List[str] = None, prohibited_words: List[str] = None):
        self.brand_keywords = [kw.strip().lower() for kw in (brand_keywords or []) if kw.strip()]
        self.prohibited_words = [pw.strip().lower() for pw in (prohibited_words or []) if pw.strip()]

    def check_copy(self, copy_text: str) -> Dict[str, Any]:
        """Run compliance checks on a piece of copy."""
        text_lower = (copy_text or "").lower()

        missing_keywords = [kw for kw in self.brand_keywords if kw and kw not in text_lower]
        prohibited_found = [pw for pw in self.prohibited_words if pw and pw in text_lower]

        compliance_pass = not missing_keywords and not prohibited_found

        result = {
            "passed": compliance_pass,
            "missing_keywords": missing_keywords,
            "prohibited_found": prohibited_found,
            "checked_keywords": self.brand_keywords,
            "checked_prohibited": self.prohibited_words
        }

        logger.debug("Compliance check result: %s", result)
        return result


