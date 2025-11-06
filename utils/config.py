"""
Configuration management for the campaign generator.
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Application configuration."""
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5")
    
    # MySQL Configuration
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "campaign_generator")
    
    # Campaign Configuration
    ASPECT_RATIOS = {
        "instagram_square": {"width": 1080, "height": 1080, "ratio": "1:1"},
        "instagram_stories": {"width": 1080, "height": 1920, "ratio": "9:16"},
        "facebook_landscape": {"width": 1920, "height": 1080, "ratio": "16:9"}
    }
    
    # Output Configuration
    OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output")
    ASSETS_DIR = os.getenv("ASSETS_DIR", "assets")
    
    # OpenAI Image Generation
    OPENAI_IMAGE_MODEL = os.getenv("OPENAI_IMAGE_MODEL", "dall-e-3")
    OPENAI_IMAGE_SIZE = os.getenv("OPENAI_IMAGE_SIZE", "1024x1024")
    OPENAI_IMAGE_QUALITY = os.getenv("OPENAI_IMAGE_QUALITY", "standard")

    # Localization / Compliance
    DEFAULT_TARGET_LANGUAGE = os.getenv("DEFAULT_TARGET_LANGUAGE", "English")
    SUPPORTED_LANGUAGES = [
        lang.strip() for lang in os.getenv("SUPPORTED_LANGUAGES", "English,French,Spanish").split(",") if lang.strip()
    ]
    BRAND_KEYWORDS = [kw.strip() for kw in os.getenv("BRAND_KEYWORDS", "").split(",") if kw.strip()]
    PROHIBITED_WORDS = [pw.strip() for pw in os.getenv("PROHIBITED_WORDS", "").split(",") if pw.strip()]
    
    @property
    def mysql_connection_string(self):
        """Generate MySQL connection string."""
        return {
            "host": self.MYSQL_HOST,
            "port": self.MYSQL_PORT,
            "user": self.MYSQL_USER,
            "password": self.MYSQL_PASSWORD,
            "database": self.MYSQL_DATABASE
        }

