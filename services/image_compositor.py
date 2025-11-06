"""
Image compositing service to overlay text on campaign images.
"""
from PIL import Image, ImageDraw, ImageFont
from typing import Optional, Tuple
import logging
import os
from utils.config import Config

logger = logging.getLogger(__name__)

class ImageCompositor:
    """Composits campaign images with text overlays."""
    
    def __init__(self):
        self.config = Config()
    
    def overlay_text_on_image(
        self,
        image_path: str,
        text: str,
        aspect_ratio: str,
        output_path: Optional[str] = None,
        font_size: Optional[int] = None,
        text_color: str = "white",
        text_position: str = "bottom"
    ) -> Optional[str]:
        """
        Overlay campaign message text on an image.
        
        Args:
            image_path: Path to base image
            text: Text to overlay
            aspect_ratio: Aspect ratio identifier
            output_path: Output file path (optional, auto-generated if None)
            font_size: Font size (optional, auto-calculated if None)
            text_color: Text color (default: white)
            text_position: Text position ('top', 'center', 'bottom')
            
        Returns:
            Path to composited image, or None if failed
        """
        try:
            # Open base image
            img = Image.open(image_path)
            img = img.convert('RGB')
            
            # Get image dimensions
            width, height = img.size
            ratio_info = self.config.ASPECT_RATIOS.get(aspect_ratio, {})
            target_width = ratio_info.get("width", width)
            target_height = ratio_info.get("height", height)
            
            # Resize if needed
            if width != target_width or height != target_height:
                img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
                width, height = target_width, target_height
            
            # Create drawing context
            draw = ImageDraw.Draw(img)
            
            # Calculate font size if not provided
            if font_size is None:
                font_size = max(24, min(width, height) // 20)
            
            # Try to load a font, fallback to default
            try:
                font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", font_size)
            except:
                try:
                    font = ImageFont.truetype("arial.ttf", font_size)
                except:
                    font = ImageFont.load_default()
            
            # Wrap text to fit image width
            wrapped_text = self._wrap_text(draw, text, font, width * 0.9)
            
            # Calculate text position
            text_bbox = draw.textbbox((0, 0), wrapped_text, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]
            
            if text_position == "top":
                x = (width - text_width) // 2
                y = height * 0.1
            elif text_position == "center":
                x = (width - text_width) // 2
                y = (height - text_height) // 2
            else:  # bottom
                x = (width - text_width) // 2
                y = height * 0.85 - text_height
            
            # Draw text with background for readability
            padding = 10
            bg_bbox = [
                x - padding,
                y - padding,
                x + text_width + padding,
                y + text_height + padding
            ]
            draw.rectangle(bg_bbox, fill=(0, 0, 0, 180))  # Semi-transparent black background
            
            # Draw text
            draw.text((x, y), wrapped_text, fill=text_color, font=font)
            
            # Save composited image
            if output_path is None:
                import uuid
                output_dir = os.path.join(self.config.OUTPUT_DIR, "composited")
                os.makedirs(output_dir, exist_ok=True)
                output_path = os.path.join(output_dir, f"{uuid.uuid4().hex[:8]}.png")
            
            img.save(output_path, 'PNG')
            logger.info(f"Composited image saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error compositing image: {e}")
            return None
    
    def _wrap_text(self, draw, text: str, font, max_width: int) -> str:
        """Wrap text to fit within max_width."""
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = draw.textbbox((0, 0), test_line, font=font)
            test_width = bbox[2] - bbox[0]
            
            if test_width <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return '\n'.join(lines)

