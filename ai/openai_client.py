"""
OpenAI API client for content generation.
"""
from openai import OpenAI
from typing import Dict, List, Optional
import logging
from utils.config import Config

logger = logging.getLogger(__name__)

class OpenAIClient:
    """OpenAI API client wrapper."""
    
    def __init__(self):
        self.config = Config()
        if not self.config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set in environment variables")
        
        self.client = OpenAI(api_key=self.config.OPENAI_API_KEY)
        self.model = self.config.OPENAI_MODEL
        
        # Warn if using potentially unsupported model
        if "gpt-5" in self.model.lower():
            logger.warning(f"Using model '{self.model}'. If you get empty responses, this model may not be available. Consider using 'gpt-4' or 'gpt-4o' instead.")
    
    def generate_campaign_copy(
        self,
        brand_name: str,
        campaign_name: str,
        target_audience: str,
        campaign_message: str,
        aspect_ratio: str,
        brand_guidelines: Optional[str] = None,
        target_region: Optional[str] = None,
        target_language: Optional[str] = None,
        local_trends: Optional[str] = None,
        consumer_preferences: Optional[str] = None,
        brand_keywords: Optional[List[str]] = None
    ) -> Dict[str, str]:
        """
        Generate campaign copy for a specific aspect ratio.
        
        Args:
            brand_name: Name of the brand
            campaign_name: Name of the campaign
            target_audience: Target audience description
            campaign_message: Main campaign message
            aspect_ratio: Aspect ratio identifier (e.g., 'instagram_square', 'instagram_stories', 'facebook_landscape')
            brand_guidelines: Optional brand guidelines
            
        Returns:
            Dictionary with 'copy_text' and 'description'
        """
        ratio_info = self.config.ASPECT_RATIOS.get(aspect_ratio, {})
        ratio_display = ratio_info.get("ratio", aspect_ratio)
        
        # Build prompt based on aspect ratio context
        context_prompts = {
            "instagram_square": "Instagram square post (1:1) - typically used for feed posts. Keep copy concise and engaging, suitable for visual-first content.",
            "instagram_stories": "Instagram Stories (9:16 vertical) - full-screen vertical format. Copy should be punchy and action-oriented, optimized for quick consumption.",
            "facebook_landscape": "Facebook landscape post (16:9) - horizontal format. Copy can be more detailed, suitable for longer-form engagement."
        }
        
        aspect_context = context_prompts.get(aspect_ratio, f"{ratio_display} format")
        
        target_language = (target_language or "English").strip()
        is_non_english = target_language.lower() not in {"english", "en"}
        language_instruction = (
            f"Write the entire COPY section and any example text strictly in {target_language}. Do not include English unless it is a required slogan or hashtag."
            if is_non_english else
            "Write the COPY section in English."
        )

        prompt = f"""You are a senior creative strategist and copywriter for global social media campaigns.

Brand: {brand_name}
Campaign: {campaign_name}
Target Audience: {target_audience}
Primary Campaign Message: {campaign_message}
Primary Format: {aspect_context}
Target Region/Market: {target_region or 'Global'}
Local Trends / Cultural Insights: {local_trends or 'None provided'}
Consumer Preferences / Motivations: {consumer_preferences or 'None provided'}
Desired Brand Keywords / Voice Elements: {', '.join(brand_keywords) if brand_keywords else 'None provided'}

{f"Brand Guidelines: {brand_guidelines}" if brand_guidelines else ""}

Instructions:
1. Craft copy that is culturally relevant and resonates with the specified region/market.
2. Incorporate any provided brand keywords and reflect the brand voice.
3. Address local consumer preferences or trends to increase relevance.
4. Ensure the copy remains on brand and globally consistent while localized.
5. Include a strong call-to-action tailored to the region.
6. {language_instruction}

Response Format:
COPY:
[your copy text here]

DESCRIPTION:
[brief explanation of localization choices, cultural references, and why this works for the region]
"""
        
        try:
            # Use max_completion_tokens for newer models (GPT-5), max_tokens for older models
            api_params = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            f"You are an expert social media copywriter who creates engaging, platform-optimized content."
                            f"{' Always respond entirely in ' + target_language + ' unless quoting required English slogans or hashtags.' if is_non_english else ''}"
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            }
            
            # GPT-5 and newer models use max_completion_tokens instead of max_tokens
            # GPT-5 only supports default temperature (1), so don't set it
            # IMPORTANT: GPT-5 does NOT accept max_tokens parameter at all (not even None)
            # NOTE: GPT-5 may need higher max_completion_tokens - it seems to require more tokens
            if "gpt-5" in self.model.lower():
                # GPT-5 ONLY uses max_completion_tokens, no max_tokens parameter should be included
                # GPT-5 appears to need higher limits - set to 4000 to ensure content generation
                api_params["max_completion_tokens"] = 4000
                # GPT-5 only supports default temperature (1), so don't include it
            elif "gpt-4o" in self.model.lower() or "gpt-4-turbo" in self.model.lower():
                # GPT-4o and GPT-4-turbo use max_completion_tokens
                api_params["max_completion_tokens"] = 1000
                api_params["temperature"] = 0.7
            else:
                # Older models (gpt-4, gpt-3.5) use max_tokens
                api_params["max_tokens"] = 1000
                api_params["temperature"] = 0.7
            
            logger.info(f"Calling OpenAI API for {aspect_ratio} with model {self.model}")
            response = self.client.chat.completions.create(**api_params)
            
            if not response or not response.choices or len(response.choices) == 0:
                error_msg = "Empty response from OpenAI API"
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            message = response.choices[0].message
            content = message.content
            
            # Check for empty content and provide detailed diagnostics
            if not content or (isinstance(content, str) and len(content.strip()) == 0):
                # Try to get more info from the response
                logger.error(f"Empty content in response. Full response diagnostics:")
                logger.error(f"  - Response ID: {getattr(response, 'id', 'N/A')}")
                logger.error(f"  - Model: {getattr(response, 'model', 'N/A')}")
                logger.error(f"  - Finish reason: {getattr(response.choices[0], 'finish_reason', 'N/A')}")
                logger.error(f"  - Message role: {getattr(message, 'role', 'N/A')}")
                logger.error(f"  - Content type: {type(content)}")
                logger.error(f"  - Content value: {repr(content)}")
                
                # Try to serialize the response to see what we got
                try:
                    import json
                    response_dict = response.model_dump() if hasattr(response, 'model_dump') else str(response)
                    logger.error(f"  - Full response (first 500 chars): {str(response_dict)[:500]}")
                except Exception as e:
                    logger.error(f"  - Could not serialize response: {e}")
                
                # Check if finish_reason indicates why content is empty
                finish_reason = getattr(response.choices[0], 'finish_reason', None)
                if finish_reason:
                    logger.error(f"  - Finish reason indicates: {finish_reason}")
                    if finish_reason == 'length':
                        # This is the key issue - GPT-5 hit the token limit before generating content
                        error_msg = "Response was truncated (max_completion_tokens too low). GPT-5 requires higher token limits."
                        logger.error(f"  GPT-5 hit the token limit before generating any content. This suggests max_completion_tokens needs to be increased.")
                        logger.error(f"  Current limit: {api_params.get('max_completion_tokens', 'not set')}")
                        logger.error(f"  Recommendation: Try increasing max_completion_tokens to at least 4000 or removing the limit.")
                    elif finish_reason == 'content_filter':
                        error_msg = "Content was filtered by OpenAI's safety system."
                    elif finish_reason == 'stop':
                        error_msg = "Response stopped but content is empty. This may indicate the model name is invalid or the model requires different parameters."
                        # Suggest alternative models
                        if "gpt-5" in self.model.lower():
                            logger.error(f"  NOTE: 'gpt-5' may not be a valid model name. Try 'gpt-4o' or 'gpt-4-turbo' instead.")
                            logger.error(f"  Set OPENAI_MODEL=gpt-4o in your .env file to use a different model.")
                    else:
                        error_msg = f"Empty content in OpenAI API response (finish_reason: {finish_reason})"
                else:
                    error_msg = "Empty content in OpenAI API response"
                    if "gpt-5" in self.model.lower():
                        logger.error(f"  NOTE: 'gpt-5' may not be a valid model name. Try 'gpt-4o' or 'gpt-4-turbo' instead.")
                        logger.error(f"  Set OPENAI_MODEL=gpt-4o in your .env file to use a different model.")
                
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            logger.info(f"Received content from OpenAI (length: {len(content)}): {content[:300]}...")
            
            # Parse the response
            copy_text = ""
            description = ""
            
            # Try to parse structured response - case insensitive search
            content_upper = content.upper()
            if "COPY:" in content_upper and "DESCRIPTION:" in content_upper:
                # Find the actual case in the content
                copy_idx = content.upper().find("COPY:")
                desc_idx = content.upper().find("DESCRIPTION:")
                
                copy_section = content[copy_idx + len("COPY:"):desc_idx].strip()
                description = content[desc_idx + len("DESCRIPTION:"):].strip()
                copy_text = copy_section
                logger.info(f"Parsed structured response: COPY section length={len(copy_text)}")
            elif "COPY:" in content_upper:
                # Only COPY section found
                copy_idx = content.upper().find("COPY:")
                copy_text = content[copy_idx + len("COPY:"):].strip()
                description = "Generated using OpenAI GPT model"
                logger.info(f"Found COPY section only: length={len(copy_text)}")
            else:
                # Fallback: use the whole response as copy
                copy_text = content.strip()
                description = "Generated using OpenAI GPT model"
                logger.info(f"Using full response as copy: length={len(copy_text)}")
            
            # Validate that we have actual content
            if not copy_text or len(copy_text.strip()) == 0:
                logger.error(f"Generated copy_text is empty for aspect_ratio {aspect_ratio}. Original content: {content[:200]}")
                # Use the full content as fallback
                copy_text = content.strip() if content else "No content generated"
                if len(copy_text.strip()) == 0:
                    copy_text = "Error: Content generation returned empty result"
            
            logger.info(f"Final parsed copy_text length: {len(copy_text)}, description length: {len(description)}")
            logger.info(f"Copy preview: {copy_text[:100]}...")
            
            return {
                "copy_text": copy_text,
                "description": description
            }
            
        except Exception as e:
            logger.error(f"Error generating content with OpenAI: {e}")
            raise
    
    def generate_multiple_aspects(
        self,
        brand_name: str,
        campaign_name: str,
        target_audience: str,
        campaign_message: str,
        brand_guidelines: Optional[str] = None,
        target_region: Optional[str] = None,
        target_language: Optional[str] = None,
        local_trends: Optional[str] = None,
        consumer_preferences: Optional[str] = None,
        brand_keywords: Optional[List[str]] = None
    ) -> Dict[str, Dict[str, str]]:
        """
        Generate content for all three required aspect ratios.
        
        Returns:
            Dictionary mapping aspect_ratio to generated content
        """
        results = {}
        
        for aspect_ratio in self.config.ASPECT_RATIOS.keys():
            try:
                content = self.generate_campaign_copy(
                    brand_name=brand_name,
                    campaign_name=campaign_name,
                    target_audience=target_audience,
                    campaign_message=campaign_message,
                    aspect_ratio=aspect_ratio,
                    brand_guidelines=brand_guidelines,
                    target_region=target_region,
                    target_language=target_language,
                    local_trends=local_trends,
                    consumer_preferences=consumer_preferences,
                    brand_keywords=brand_keywords
                )
                
                # Validate content before adding
                copy_text_val = content.get("copy_text", "")
                if not copy_text_val or len(copy_text_val.strip()) == 0:
                    logger.error(f"Generated content for {aspect_ratio} has empty copy_text!")
                    logger.error(f"Content dict: {content}")
                    content["copy_text"] = "Content generation returned empty result"
                
                results[aspect_ratio] = content
                logger.info(f"Successfully generated content for {aspect_ratio} (copy length: {len(content.get('copy_text', ''))})")
            except Exception as e:
                logger.error(f"Failed to generate content for {aspect_ratio}: {e}", exc_info=True)
                error_msg = f"Error generating content: {str(e)}"
                logger.error(f"Storing error message: {error_msg}")
                results[aspect_ratio] = {
                    "copy_text": error_msg,
                    "description": "Generation failed"
                }
                logger.info(f"Error content stored with length: {len(error_msg)}")
        
        return results

    def translate_text(self, text: str, target_language: str) -> str:
        """Translate text into the specified language using OpenAI."""
        if not text:
            return ""

        if not target_language or target_language.lower() in {"english", "en"}:
            return text

        logger.info("Translating text to %s", target_language)
        api_params = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a professional marketing translator who preserves brand voice while localizing content."
                },
                {
                    "role": "user",
                    "content": f"Translate the following marketing copy into {target_language}. Preserve brand voice, tone, and call-to-action effectiveness.\n\n{text}"
                }
            ],
            "temperature": 0
        }

        if "gpt-5" in self.model.lower():
            api_params["max_completion_tokens"] = 4000
        else:
            api_params["max_tokens"] = 1000

        response = self.client.chat.completions.create(**api_params)

        if not response or not response.choices:
            raise ValueError("Empty translation response from OpenAI")

        translated = response.choices[0].message.content.strip()
        logger.info("Translation complete (length: %s)", len(translated))
        return translated

