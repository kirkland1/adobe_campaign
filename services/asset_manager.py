"""
Asset management for campaign images.
"""
import os
import shutil
from typing import Optional, List, Dict
from pathlib import Path
import logging
from utils.config import Config

logger = logging.getLogger(__name__)

class AssetManager:
    """Manages campaign assets (input images and generated outputs)."""
    
    def __init__(self):
        self.config = Config()
        self.assets_dir = self.config.ASSETS_DIR
        self.output_dir = self.config.OUTPUT_DIR
        
        # Create directories if they don't exist
        os.makedirs(self.assets_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)
    
    def find_asset(self, product_name: str, aspect_ratio: Optional[str] = None) -> Optional[str]:
        """
        Find an existing asset for a product.
        
        Args:
            product_name: Name of the product
            aspect_ratio: Optional aspect ratio to match
            
        Returns:
            Path to asset file if found, None otherwise
        """
        # Normalize product name for file matching
        product_slug = self._slugify(product_name)
        
        # Search in assets directory
        if os.path.exists(self.assets_dir):
            for file in os.listdir(self.assets_dir):
                if product_slug.lower() in file.lower():
                    filepath = os.path.join(self.assets_dir, file)
                    if os.path.isfile(filepath) and self._is_image_file(filepath):
                        logger.info(f"Found existing asset: {filepath}")
                        return filepath
        
        logger.info(f"No existing asset found for product: {product_name}")
        return None
    
    def save_campaign_output(
        self,
        campaign_id: int,
        product_name: str,
        aspect_ratio: str,
        image_path: str,
        final_image_path: Optional[str] = None,
        language: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Save campaign output to organized folder structure.
        
        Structure: output/campaign_{id}/product_{name}/aspect_ratio/
        
        Args:
            campaign_id: Campaign ID
            product_name: Product name
            aspect_ratio: Aspect ratio identifier
            image_path: Path to base image
            final_image_path: Path to final composited image (optional)
            
        Returns:
            Dictionary with organized paths
        """
        # Create organized folder structure
        product_slug = self._slugify(product_name)
        campaign_dir = os.path.join(self.output_dir, f"campaign_{campaign_id}")
        product_dir = os.path.join(campaign_dir, f"product_{product_slug}")
        aspect_dir = os.path.join(product_dir, aspect_ratio)
        
        os.makedirs(aspect_dir, exist_ok=True)
        
        # Copy base image (only copy once if it doesn't exist)
        base_filename = f"base_{aspect_ratio}.png"
        base_output_path = os.path.join(aspect_dir, base_filename)
        if not os.path.exists(base_output_path):
            shutil.copy2(image_path, base_output_path)
        
        result = {
            "base_image": base_output_path,
            "base_filename": base_filename,
            "product_dir": product_dir,
            "aspect_dir": aspect_dir
        }
        
        # Copy final image if provided
        if final_image_path and os.path.exists(final_image_path):
            if language and not self._language_is_english(language):
                lang_slug = self._slugify(language)
                lang_dir = os.path.join(aspect_dir, lang_slug)
                os.makedirs(lang_dir, exist_ok=True)
                final_filename = f"final_{aspect_ratio}_{lang_slug}.png"
                final_output_path = os.path.join(lang_dir, final_filename)
            else:
                final_filename = f"final_{aspect_ratio}.png"
                final_output_path = os.path.join(aspect_dir, final_filename)

            shutil.copy2(final_image_path, final_output_path)
            result["final_image"] = final_output_path
            result["final_filename"] = final_filename
            result["language"] = language or "English"
        
        logger.info(f"Saved campaign output to: {aspect_dir}")
        return result
    
    def list_available_assets(self) -> List[str]:
        """List all available assets in the assets directory."""
        assets = []
        if os.path.exists(self.assets_dir):
            for file in os.listdir(self.assets_dir):
                filepath = os.path.join(self.assets_dir, file)
                if os.path.isfile(filepath) and self._is_image_file(filepath):
                    assets.append(filepath)
        return assets
    
    def _slugify(self, text: str) -> str:
        """Convert text to a filesystem-friendly slug."""
        import re
        text = text.lower()
        text = re.sub(r'[^\w\s-]', '', text)
        text = re.sub(r'[-\s]+', '_', text)
        return text.strip('_')
    
    def _is_image_file(self, filepath: str) -> bool:
        """Check if file is an image."""
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
        return Path(filepath).suffix.lower() in image_extensions

    def _language_is_english(self, language: Optional[str]) -> bool:
        if not language:
            return True
        return language.strip().lower() in {"english", "en"}

