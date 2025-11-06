"""
OpenAI DALL-E image generation for campaign assets.
"""
from openai import OpenAI
from typing import Optional, Dict
import logging
import requests
from utils.config import Config
import os

logger = logging.getLogger(__name__)

class ImageGenerator:
    """OpenAI DALL-E image generation client."""
    
    def __init__(self):
        self.config = Config()
        if not self.config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set in environment variables")
        
        self.client = OpenAI(api_key=self.config.OPENAI_API_KEY)
        self.model = self.config.OPENAI_IMAGE_MODEL
    
    def generate_image(
        self,
        prompt: str,
        width: int = 1024,
        height: int = 1024,
        quality: str = "standard",
        style: Optional[str] = None
    ) -> Optional[str]:
        """
        Generate an image using DALL-E.
        
        Args:
            prompt: Image generation prompt
            width: Image width in pixels
            height: Image height in pixels
            quality: Image quality ('standard' or 'hd')
            style: Image style ('vivid' or 'natural')
            
        Returns:
            Path to saved image file, or None if generation failed
        """
        try:
            # DALL-E 3 has specific size requirements
            if self.model == "dall-e-3":
                # DALL-E 3 only supports: 1024x1024, 1792x1024, 1024x1792
                # Map our aspect ratios to closest DALL-E 3 size
                aspect_ratio = width / height if height > 0 else 1.0
                
                if aspect_ratio == 1.0:  # Square
                    size = "1024x1024"
                elif aspect_ratio > 1.0:  # Landscape (16:9, etc.)
                    size = "1792x1024"  # Closest to landscape
                else:  # Portrait (9:16, etc.)
                    size = "1024x1792"  # Closest to portrait
            else:
                # DALL-E 2 supports custom sizes
                size = f"{width}x{height}"
            
            logger.info(f"Generating image with DALL-E: {prompt[:100]}...")
            logger.info(f"Requested: {width}x{height}, Using: {size}, Quality: {quality}")
            
            # Generate image
            api_params = {
                "model": self.model,
                "prompt": prompt,
                "size": size,
                "n": 1
            }
            
            # DALL-E 3 specific parameters
            if self.model == "dall-e-3":
                api_params["quality"] = quality
                api_params["style"] = style if style else "vivid"
            
            response = self.client.images.generate(**api_params)
            
            image_url = response.data[0].url
            
            # Download and save the image
            img_response = requests.get(image_url)
            img_response.raise_for_status()
            
            # Create output directory if it doesn't exist
            output_dir = os.path.join(self.config.OUTPUT_DIR, "generated_images")
            os.makedirs(output_dir, exist_ok=True)
            
            # Save image
            import uuid
            filename = f"{uuid.uuid4().hex[:8]}.png"
            filepath = os.path.join(output_dir, filename)
            
            with open(filepath, 'wb') as f:
                f.write(img_response.content)
            
            logger.info(f"Image saved to: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating image: {e}")
            return None
    
    def generate_campaign_image(
        self,
        product_name: str,
        product_description: str,
        campaign_message: str,
        brand_name: str,
        aspect_ratio: str,
        brand_guidelines: Optional[str] = None
    ) -> Optional[str]:
        """
        Generate a campaign image optimized for a specific aspect ratio.
        
        Args:
            product_name: Name of the product
            product_description: Description of the product
            campaign_message: Campaign message to display
            brand_name: Brand name
            aspect_ratio: Aspect ratio identifier
            brand_guidelines: Optional brand guidelines
            
        Returns:
            Path to generated image file
        """
        ratio_info = self.config.ASPECT_RATIOS.get(aspect_ratio, {})
        width = ratio_info.get("width", 1024)
        height = ratio_info.get("height", 1024)
        
        # Build image generation prompt
        prompt = f"""Create a professional social media campaign image for {brand_name}.

Product: {product_name}
Product Description: {product_description}
Campaign Message: {campaign_message}

{f"Brand Guidelines: {brand_guidelines}" if brand_guidelines else ""}

The image should be:
- Visually appealing and professional
- Suitable for social media advertising
- Optimized for {aspect_ratio} format ({ratio_info.get('ratio', 'N/A')})
- Include space for text overlay (campaign message will be added separately)
- High quality and brand-appropriate

Style: Modern, clean, professional marketing image suitable for {brand_name} brand.
"""
        
        return self.generate_image(
            prompt=prompt,
            width=width,
            height=height,
            quality=self.config.OPENAI_IMAGE_QUALITY
        )

