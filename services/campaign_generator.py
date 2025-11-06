"""
Main campaign generator service.
"""
from typing import Dict, Optional, List, Any, Tuple
import logging
import hashlib
from db.database import Database
from ai.openai_client import OpenAIClient
from ai.image_generator import ImageGenerator
from services.asset_manager import AssetManager
from services.image_compositor import ImageCompositor
from services.brand_compliance import BrandComplianceChecker
from services.localization import LocalizationService
from utils.config import Config
import json

logger = logging.getLogger(__name__)

class CampaignGenerator:
    """Main service for generating campaigns."""
    
    def __init__(self):
        self.config = Config()
        self.db = Database()
        self.openai_client = OpenAIClient()
        self.image_generator = ImageGenerator()
        self.asset_manager = AssetManager()
        self.image_compositor = ImageCompositor()
        self.localization_service = LocalizationService()

        self.supported_languages_map = {
            lang.lower(): lang for lang in self.config.SUPPORTED_LANGUAGES
        }
    
    def create_campaign_from_brief(
        self,
        brief_data: Dict[str, Any]
    ) -> Optional[int]:
        """
        Create a campaign from a parsed brief (JSON/YAML).
        
        Args:
            brief_data: Dictionary with campaign brief data including products
            
        Returns:
            Campaign ID if successful, None otherwise
        """
        products = brief_data.get('products', [])
        if len(products) < 2:
            logger.error("Campaign brief must include at least 2 products")
            return None
        
        target_languages = brief_data.get('target_languages') or [self.config.DEFAULT_TARGET_LANGUAGE]
        local_trends = brief_data.get('local_trends')
        consumer_preferences = brief_data.get('consumer_preferences')
        brand_keywords = brief_data.get('brand_keywords', [])
        prohibited_words = brief_data.get('prohibited_words', [])
        language_variants = brief_data.get('language_variants', {})

        return self.create_campaign(
            brand_name=brief_data['brand_name'],
            campaign_name=brief_data['campaign_name'],
            target_audience=brief_data['target_audience'],
            target_region=brief_data.get('target_region'),
            campaign_message=brief_data['campaign_message'],
            products=products,
            brand_guidelines=brief_data.get('brand_guidelines'),
            target_languages=target_languages,
            local_trends=local_trends,
            consumer_preferences=consumer_preferences,
            brand_keywords=brand_keywords,
            prohibited_words=prohibited_words,
            language_variants=language_variants
        )
    
    def create_campaign(
        self,
        brand_name: str,
        campaign_name: str,
        target_audience: str,
        campaign_message: str,
        products: List[Dict[str, str]],
        target_region: Optional[str] = None,
        brand_guidelines: Optional[str] = None,
        target_languages: Optional[List[str]] = None,
        local_trends: Optional[str] = None,
        consumer_preferences: Optional[str] = None,
        brand_keywords: Optional[List[str]] = None,
        prohibited_words: Optional[List[str]] = None,
        language_variants: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Optional[int]:
        """
        Create a new campaign with products and generate content/images for all aspect ratios.
        
        Args:
            brand_name: Brand name
            campaign_name: Campaign name
            target_audience: Target audience description
            campaign_message: Campaign message
            products: List of product dictionaries with 'name', 'description', 'category'
            target_region: Target region/market (optional)
            brand_guidelines: Brand guidelines (optional)
            target_languages: Languages to localize into (defaults to config-supported set)
            local_trends: Cultural or market insights to incorporate
            consumer_preferences: Local consumer preferences or motivations
            brand_keywords: Required brand keywords/phrases
            prohibited_words: Words/phrases to avoid for compliance
            language_variants: Language-specific overrides supplied in the brief
            
        Returns:
            Campaign ID if successful, None otherwise
        """
        if not products or len(products) < 2:
            logger.error("Campaign must include at least 2 products")
            return None
        
        language_variants = {
            lang: (variant or {})
            for lang, variant in (language_variants or {}).items()
        }
        brand_keywords = brand_keywords or self.config.BRAND_KEYWORDS
        prohibited_words = prohibited_words or self.config.PROHIBITED_WORDS
        brand_keywords = [kw.strip() for kw in (brand_keywords or []) if kw and kw.strip()]
        prohibited_words = [pw.strip() for pw in (prohibited_words or []) if pw and pw.strip()]

        campaign_languages = self._normalize_languages(
            target_languages or list(language_variants.keys()) or [self.config.DEFAULT_TARGET_LANGUAGE]
        )
        for language in language_variants.keys():
            if language not in campaign_languages:
                campaign_languages.append(language)
        campaign_languages = self._normalize_languages(campaign_languages)
        default_language = campaign_languages[0] if campaign_languages else self.config.DEFAULT_TARGET_LANGUAGE

        local_trends = (local_trends or '').strip()
        consumer_preferences = (consumer_preferences or '').strip()
        compliance_results: List[Dict[str, Any]] = []
        localization_results: List[Dict[str, Any]] = []
        performance_results: List[Dict[str, Any]] = []

        if not self.db.connect():
            logger.error("Failed to connect to database")
            return None
        
        try:
            # Insert campaign
            insert_query = """
                INSERT INTO campaigns 
                (brand_name, campaign_name, target_audience, target_region, campaign_message, brand_guidelines)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            
            if not self.db.execute_update(
                insert_query,
                (brand_name, campaign_name, target_audience, target_region, campaign_message, brand_guidelines)
            ):
                logger.error("Failed to insert campaign")
                return None
            
            # Get the inserted campaign ID
            campaign_query = """
                SELECT id FROM campaigns 
                WHERE brand_name = %s AND campaign_name = %s 
                ORDER BY created_at DESC LIMIT 1
            """
            campaign_result = self.db.execute_query(
                campaign_query,
                (brand_name, campaign_name)
            )
            
            if not campaign_result:
                logger.error("Failed to retrieve campaign ID")
                return None
            
            campaign_id = campaign_result[0]['id']
            logger.info(f"Created campaign with ID: {campaign_id}")
            
            # Insert products
            product_records: List[Tuple[int, str, int]] = []
            for index, product in enumerate(products):
                product_query = """
                    INSERT INTO campaign_products 
                    (campaign_id, product_name, product_description, product_category)
                    VALUES (%s, %s, %s, %s)
                """
                if self.db.execute_update(
                    product_query,
                    (campaign_id, product['name'], product.get('description'), product.get('category'))
                ):
                    # Get product ID
                    prod_result = self.db.execute_query(
                        "SELECT id FROM campaign_products WHERE campaign_id = %s AND product_name = %s ORDER BY id DESC LIMIT 1",
                        (campaign_id, product['name'])
                    )
                    if prod_result:
                        product_records.append((index, product['name'], prod_result[0]['id']))
                else:
                    logger.error(f"Failed to insert product: {product['name']}")
            
            # Generate content and images for each product
            for product_index, product_name, product_id in product_records:
                product = products[product_index] if product_index < len(products) else None
                if not product:
                    continue
                
                logger.info(f"Processing product: {product_name} (ID: {product_id})")
                product_region = product.get('target_region') or target_region
                product_local_trends = (product.get('local_trends') or local_trends)
                product_consumer_preferences = (product.get('consumer_preferences') or consumer_preferences)
                raw_product_languages = product.get('target_languages')
                if raw_product_languages:
                    combined_languages = []
                    combined_languages.extend(raw_product_languages if isinstance(raw_product_languages, list) else [raw_product_languages])
                    combined_languages.extend(campaign_languages)
                else:
                    combined_languages = list(campaign_languages)
                product_languages = self._normalize_languages(combined_languages)
                has_additional_languages = any(not self._language_is_english(lang) for lang in product_languages)
                primary_language = product_languages[0]

                product_brand_keywords = product.get('brand_keywords') or brand_keywords
                if isinstance(product_brand_keywords, str):
                    product_brand_keywords = [kw.strip() for kw in product_brand_keywords.split(',') if kw.strip()]
                else:
                    product_brand_keywords = [str(kw).strip() for kw in (product_brand_keywords or []) if str(kw).strip()]

                product_prohibited_words = product.get('prohibited_words') or prohibited_words
                if isinstance(product_prohibited_words, str):
                    product_prohibited_words = [pw.strip() for pw in product_prohibited_words.split(',') if pw.strip()]
                else:
                    product_prohibited_words = [str(pw).strip() for pw in (product_prohibited_words or []) if str(pw).strip()]

                compliance_checker = BrandComplianceChecker(product_brand_keywords, product_prohibited_words)
                
                # Generate content for all aspect ratios
                generated_content = self.openai_client.generate_multiple_aspects(
                    brand_name=brand_name,
                    campaign_name=campaign_name,
                    target_audience=target_audience,
                    campaign_message=campaign_message,
                    brand_guidelines=brand_guidelines,
                    target_region=product_region,
                    target_language=primary_language,
                    local_trends=product_local_trends,
                    consumer_preferences=product_consumer_preferences,
                    brand_keywords=product_brand_keywords
                )
                
                # Process each aspect ratio
                for aspect_ratio, content in generated_content.items():
                    # Check for existing asset
                    existing_asset = self.asset_manager.find_asset(product_name, aspect_ratio)

                    if existing_asset:
                        logger.info(f"Using existing asset for {product_name}: {existing_asset}")
                        image_path = existing_asset
                        asset_source = "existing"
                    else:
                        # Generate new image
                        logger.info(f"Generating new image for {product_name}, {aspect_ratio}")
                        image_path = self.image_generator.generate_campaign_image(
                            product_name=product_name,
                            product_description=product.get('description', ''),
                            campaign_message=campaign_message,
                            brand_name=brand_name,
                            aspect_ratio=aspect_ratio,
                            brand_guidelines=brand_guidelines
                        )
                        asset_source = "generated"

                        if not image_path:
                            logger.error(f"Failed to generate image for {product_name}, {aspect_ratio}")
                            continue

                    # Store asset reference
                    asset_query = """
                        INSERT INTO campaign_assets 
                        (campaign_id, product_id, asset_type, asset_path, asset_source)
                        VALUES (%s, %s, %s, %s, %s)
                    """
                    self.db.execute_update(
                        asset_query,
                        (campaign_id, product_id, aspect_ratio, image_path, asset_source)
                    )

                    copy_text = content.get("copy_text", campaign_message)
                    compliance_original = compliance_checker.check_copy(copy_text)

                    localized_outputs: List[Dict[str, Any]] = []
                    language_output_maps: List[Dict[str, Any]] = []
                    compliance_summary: List[Dict[str, Any]] = []
                    english_output_paths: Optional[Dict[str, Any]] = None
                    english_text = copy_text

                    for language in product_languages:
                        variant = language_variants.get(language, {})
                        variant_products = variant.get("products") or []
                        variant_product = variant_products[product_index] if product_index < len(variant_products) else {}
                        variant_complete = bool(variant.get("is_complete"))

                        lang_brand_keywords = variant.get("brand_keywords") or product_brand_keywords
                        lang_prohibited_words = variant.get("prohibited_words") or product_prohibited_words
                        compliance_checker_lang = BrandComplianceChecker(lang_brand_keywords, lang_prohibited_words)

                        if self._language_is_english(language):
                            localized_text = copy_text
                            translation_record = {
                                "product": product_name,
                                "aspect_ratio": aspect_ratio,
                                "language": language,
                                "translated": False,
                                "translated_text": copy_text,
                                "source": "primary",
                                "error": None
                            }
                            compliance_lang = compliance_checker_lang.check_copy(localized_text)
                        elif variant_complete:
                            variant_brand_name = variant.get("brand_name") or brand_name
                            variant_campaign_name = variant.get("campaign_name") or campaign_name
                            variant_target_audience = variant.get("target_audience") or target_audience
                            variant_campaign_message = variant.get("campaign_message") or campaign_message
                            variant_brand_guidelines = variant.get("brand_guidelines") or brand_guidelines
                            variant_target_region = variant.get("target_region") or product_region
                            variant_local_trends = variant_product.get("local_trends") or variant.get("local_trends") or product_local_trends
                            variant_consumer_preferences = variant_product.get("consumer_preferences") or variant.get("consumer_preferences") or product_consumer_preferences

                            try:
                                variant_content = self.openai_client.generate_campaign_copy(
                                    brand_name=variant_brand_name,
                                    campaign_name=variant_campaign_name,
                                    target_audience=variant_target_audience,
                                    campaign_message=variant_campaign_message,
                                    aspect_ratio=aspect_ratio,
                                    brand_guidelines=variant_brand_guidelines,
                                    target_region=variant_target_region,
                                    target_language=language,
                                    local_trends=variant_local_trends,
                                    consumer_preferences=variant_consumer_preferences,
                                    brand_keywords=lang_brand_keywords
                                )
                                localized_text = variant_content.get("copy_text") or ""
                                if not localized_text.strip():
                                    raise ValueError("Variant content returned empty copy_text")
                                translation_record = {
                                    "product": product_name,
                                    "aspect_ratio": aspect_ratio,
                                    "language": language,
                                    "translated": False,
                                    "translated_text": localized_text,
                                    "source": "language_variant",
                                    "error": None
                                }
                            except Exception as exc:
                                logger.warning(
                                    "Falling back to translation for %s (%s, %s): %s",
                                    language, product_name, aspect_ratio, exc
                                )
                                translation_fallback = self.localization_service.translate_copy(copy_text, language)
                                translation_fallback.update({
                                    "product": product_name,
                                    "aspect_ratio": aspect_ratio,
                                    "language": language,
                                    "source": "translation"
                                })
                                translation_record = translation_fallback
                                localized_text = translation_record.get("translated_text") or copy_text
                            compliance_lang = compliance_checker_lang.check_copy(localized_text)
                        else:
                            translation_fallback = self.localization_service.translate_copy(copy_text, language)
                            translation_fallback.update({
                                "product": product_name,
                                "aspect_ratio": aspect_ratio,
                                "language": language,
                                "source": "translation"
                            })
                            translation_record = translation_fallback
                            localized_text = translation_record.get("translated_text") or copy_text
                            compliance_lang = compliance_checker_lang.check_copy(localized_text)

                        localization_results.append(translation_record)

                        if compliance_lang:
                            compliance_results.append({
                                "product": product_name,
                                "aspect_ratio": aspect_ratio,
                                "language": language,
                                "result": compliance_lang
                            })

                        compliance_summary.append({
                            "language": language,
                            "passed": compliance_lang.get("passed") if compliance_lang else None,
                            "missing_keywords": compliance_lang.get("missing_keywords") if compliance_lang else [],
                            "prohibited_found": compliance_lang.get("prohibited_found") if compliance_lang else [],
                            "source": translation_record.get("source")
                        })

                        final_image_path_lang = self.image_compositor.overlay_text_on_image(
                            image_path=image_path,
                            text=localized_text,
                            aspect_ratio=aspect_ratio
                        )

                        output_paths_lang = self.asset_manager.save_campaign_output(
                            campaign_id=campaign_id,
                            product_name=product_name,
                            aspect_ratio=aspect_ratio,
                            image_path=image_path,
                            final_image_path=final_image_path_lang,
                            language=language
                        )

                        language_output_map = dict(output_paths_lang)
                        language_output_map["language"] = language
                        language_output_maps.append(language_output_map)

                        localized_outputs.append({
                            "language": language,
                            "text": localized_text,
                            "translated": translation_record.get("translated", False),
                            "source": translation_record.get("source"),
                            "final_image": output_paths_lang.get("final_image"),
                            "base_image": output_paths_lang.get("base_image"),
                            "error": translation_record.get("error")
                        })

                        if self._language_is_english(language) and english_output_paths is None:
                            english_output_paths = output_paths_lang
                            english_text = localized_text

                    if not english_output_paths and language_output_maps:
                        english_output_paths = language_output_maps[0]

                    final_image_store_path = None
                    base_image_store_path = image_path
                    if isinstance(english_output_paths, dict):
                        final_image_store_path = english_output_paths.get("final_image")
                        base_image_store_path = english_output_paths.get("base_image") or image_path
                    elif isinstance(english_output_paths, str):
                        final_image_store_path = english_output_paths

                    performance = self._simulate_performance_metrics(
                        product_name=product_name,
                        aspect_ratio=aspect_ratio,
                        copy_text=copy_text,
                        localized_text=english_text,
                        compliance=compliance_original,
                        localization={
                            "translated": has_additional_languages,
                            "translated_text": english_text if has_additional_languages else copy_text
                        },
                        target_region=product_region
                    )

                    ratio_info = self.config.ASPECT_RATIOS.get(aspect_ratio, {})
                    metadata = json.dumps({
                        "width": ratio_info.get("width"),
                        "height": ratio_info.get("height"),
                        "ratio": ratio_info.get("ratio"),
                        "base_image": base_image_store_path,
                        "final_image": final_image_store_path,
                        "localized_outputs": localized_outputs,
                        "compliance_summary": compliance_summary,
                        "performance": performance
                    }, ensure_ascii=False)

                    content_query = """
                        INSERT INTO generated_content 
                        (campaign_id, product_id, aspect_ratio, copy_text, description, image_path, final_image_path, metadata)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    self.db.execute_update(
                        content_query,
                        (
                            campaign_id,
                            product_id,
                            aspect_ratio,
                            copy_text,
                            content.get("description", ""),
                            image_path,
                            final_image_store_path,
                            metadata
                        )
                    )

                    logger.info(f"✓ Generated content and image for {product_name} - {aspect_ratio}")

                    performance_results.append({
                        "product_id": product_id,
                        "product_name": product_name,
                        "aspect_ratio": aspect_ratio,
                        **performance
                    })
                    self._insert_performance_row(
                        campaign_id=campaign_id,
                        product_id=product_id,
                        aspect_ratio=aspect_ratio,
                        performance=performance
                    )
            
            total_pieces = len(product_records) * len(self.config.ASPECT_RATIOS)
            self._record_metrics(campaign_id, total_pieces)
            self._record_compliance_metrics(campaign_id, compliance_results)
            self._record_localization_metrics(campaign_id, localization_results, default_language)
            self._record_performance_metrics(campaign_id, performance_results)
            
            logger.info(f"Successfully generated campaign {campaign_id} with {len(product_records)} products")
            return campaign_id
            
        except Exception as e:
            logger.error(f"Error creating campaign: {e}", exc_info=True)
            return None
        finally:
            self.db.disconnect()
    
    def _insert_metric(self, campaign_id: int, metric_name: str, metric_value: float, metric_data: Optional[Dict[str, Any]] = None):
        metrics_query = """
            INSERT INTO campaign_metrics 
            (campaign_id, metric_name, metric_value, metric_data)
            VALUES (%s, %s, %s, %s)
        """
        self.db.execute_update(
            metrics_query,
            (
                campaign_id,
                metric_name,
                float(metric_value),
                json.dumps(metric_data or {})
            )
        )

    def _record_metrics(self, campaign_id: int, content_count: int):
        """Record campaign generation metrics."""
        self._insert_metric(
            campaign_id,
            "content_pieces_generated",
            float(content_count),
            {"aspect_ratios": list(self.config.ASPECT_RATIOS.keys())}
        )

    def _record_compliance_metrics(self, campaign_id: int, compliance_results: List[Dict[str, Any]]):
        valid_results = [result for result in compliance_results if result.get("result")]
        if not valid_results:
            return

        total = len(valid_results)
        passes = sum(1 for result in valid_results if result["result"].get("passed"))
        pass_rate = round((passes / total) * 100, 2)

        missing_keywords_all = set()
        prohibited_all = set()
        language_summary: Dict[str, Dict[str, Any]] = {}

        for result in valid_results:
            language = result.get("language") or "English"
            compliance_data = result["result"]

            summary = language_summary.setdefault(language, {
                "total": 0,
                "passes": 0,
                "missing_keywords": set(),
                "prohibited_found": set()
            })
            summary["total"] += 1
            if compliance_data.get("passed"):
                summary["passes"] += 1

            missing = compliance_data.get("missing_keywords") or []
            prohibited = compliance_data.get("prohibited_found") or []

            summary["missing_keywords"].update(missing)
            summary["prohibited_found"].update(prohibited)

            missing_keywords_all.update(missing)
            prohibited_all.update(prohibited)

        for language, summary in language_summary.items():
            total_checks = summary["total"]
            summary["pass_rate"] = round((summary["passes"] / total_checks) * 100, 2) if total_checks else 0
            summary["missing_keywords"] = sorted(summary["missing_keywords"])
            summary["prohibited_found"] = sorted(summary["prohibited_found"])

        self._insert_metric(
            campaign_id,
            "brand_compliance_pass_rate",
            pass_rate,
            {
                "total_checks": total,
                "passes": passes,
                "missing_keywords": sorted(missing_keywords_all),
                "prohibited_found": sorted(prohibited_all),
                "language_summary": language_summary
            }
        )

    def _record_localization_metrics(self, campaign_id: int, localization_results: List[Dict[str, Any]], default_language: Optional[str]):
        if not localization_results:
            return

        valid_results = [res for res in localization_results if res.get("language")]
        if not valid_results:
            return

        total = len(valid_results)
        translated_entries = [
            res for res in valid_results
            if self._language_is_english(res.get("language"))
            or res.get("source") == "language_variant"
            or (res.get("translated") and res.get("translated_text"))
        ]
        translation_rate = round((len(translated_entries) / total) * 100, 2) if total else 0

        language_summary: Dict[str, Dict[str, Any]] = {}
        errors: List[Dict[str, Any]] = []

        for res in valid_results:
            language = res.get("language") or default_language or "English"
            summary = language_summary.setdefault(language, {"total": 0, "translated": 0})
            summary["total"] += 1
            if (
                self._language_is_english(language)
                or res.get("source") == "language_variant"
                or (res.get("translated") and res.get("translated_text"))
            ):
                summary["translated"] += 1
            if res.get("error"):
                errors.append({"language": language, "error": res.get("error")})

        for language, summary in language_summary.items():
            total_entries = summary["total"]
            summary["translation_rate"] = round((summary["translated"] / total_entries) * 100, 2) if total_entries else 0

        self._insert_metric(
            campaign_id,
            "localization_translation_rate",
            translation_rate,
            {
                "total_entries": total,
                "translated_entries": len(translated_entries),
                "languages": sorted(language_summary.keys()),
                "default_language": default_language,
                "language_summary": language_summary,
                "errors": errors
            }
        )

    def _normalize_languages(self, languages: Optional[List[Any]]) -> List[str]:
        normalized: List[str] = []
        seen = set()

        for lang in languages or []:
            if lang is None:
                continue
            value = str(lang).strip()
            if not value:
                continue
            lower = value.lower()
            canonical = self.supported_languages_map.get(lower, value.title())
            if lower not in seen:
                normalized.append(canonical)
                seen.add(lower)

        if not normalized:
            normalized = [self.config.DEFAULT_TARGET_LANGUAGE]

        if not any(self._language_is_english(lang) for lang in normalized):
            normalized.insert(0, self.config.DEFAULT_TARGET_LANGUAGE)

        return normalized

    def _language_is_english(self, language: Optional[str]) -> bool:
        if not language:
            return False
        return language.strip().lower() in {"english", "en"}

    def _simulate_performance_metrics(
        self,
        product_name: str,
        aspect_ratio: str,
        copy_text: str,
        localized_text: str,
        compliance: Dict[str, Any],
        localization: Dict[str, Any],
        target_region: Optional[str]
    ) -> Dict[str, Any]:
        seed_input = f"{product_name}|{aspect_ratio}|{localized_text or copy_text}"
        seed_hash = hashlib.sha256(seed_input.encode("utf-8")).hexdigest()
        seed = (int(seed_hash[:8], 16) % 1000) / 1000.0  # deterministic 0-0.999
        ratio_factor = {
            "instagram_square": 1.0,
            "instagram_stories": 1.15,
            "facebook_landscape": 0.95
        }.get(aspect_ratio, 1.0)
        region_factor = 1.0 + (0.02 * len((target_region or "").split()))
        compliance_pass = compliance.get("passed", True)
        compliance_factor = 1.1 if compliance_pass else 0.9
        localized = bool(localization.get("translated") and localization.get("translated_text"))
        localization_factor = 1.05 if localized else 1.0
        engagement_factor = 0.85 + seed * 0.3

        multiplier = ratio_factor * region_factor * compliance_factor * localization_factor * engagement_factor

        base_impressions = 15000
        impressions = max(1000, int(base_impressions * multiplier))
        ctr = 0.012 + seed * 0.01
        clicks = max(1, int(impressions * ctr))
        conversion_rate = 0.08 + seed * 0.05
        conversions = max(1, int(clicks * conversion_rate))
        average_order_value = 95 + seed * 45
        revenue = round(conversions * average_order_value, 2)
        cpm = 7.5 + seed * 4
        spend = round((impressions / 1000) * cpm, 2)
        roi = round(((revenue - spend) / spend * 100) if spend else 0, 2)

        return {
            "impressions": impressions,
            "clicks": clicks,
            "conversions": conversions,
            "revenue": revenue,
            "spend": spend,
            "ctr": round(clicks / impressions, 4) if impressions else 0,
            "conversion_rate": round(conversions / clicks, 4) if clicks else 0,
            "roi": roi,
            "compliance_passed": compliance_pass,
            "localized": localized
        }

    def _insert_performance_row(self, campaign_id: int, product_id: int, aspect_ratio: str, performance: Dict[str, Any]):
        performance_query = """
            INSERT INTO campaign_performance
            (campaign_id, product_id, aspect_ratio, impressions, clicks, conversions, revenue, spend, metric_data)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        metric_data = json.dumps({
            "ctr": performance.get("ctr"),
            "conversion_rate": performance.get("conversion_rate"),
            "roi": performance.get("roi"),
            "compliance_passed": performance.get("compliance_passed"),
            "localized": performance.get("localized")
        })
        self.db.execute_update(
            performance_query,
            (
                campaign_id,
                product_id,
                aspect_ratio,
                performance.get("impressions", 0),
                performance.get("clicks", 0),
                performance.get("conversions", 0),
                performance.get("revenue", 0.0),
                performance.get("spend", 0.0),
                metric_data
            )
        )

    def _record_performance_metrics(self, campaign_id: int, performance_results: List[Dict[str, Any]]):
        if not performance_results:
            return
        total_impressions = sum(p.get("impressions", 0) for p in performance_results)
        total_clicks = sum(p.get("clicks", 0) for p in performance_results)
        total_conversions = sum(p.get("conversions", 0) for p in performance_results)
        total_revenue = round(sum(p.get("revenue", 0.0) for p in performance_results), 2)
        total_spend = round(sum(p.get("spend", 0.0) for p in performance_results), 2)
        roi = round(((total_revenue - total_spend) / total_spend * 100) if total_spend else 0, 2)

        aspect_summary: Dict[str, Dict[str, Any]] = {}
        for record in performance_results:
            aspect = record["aspect_ratio"]
            summary = aspect_summary.setdefault(aspect, {
                "impressions": 0,
                "clicks": 0,
                "conversions": 0,
                "revenue": 0.0,
                "spend": 0.0
            })
            summary["impressions"] += record.get("impressions", 0)
            summary["clicks"] += record.get("clicks", 0)
            summary["conversions"] += record.get("conversions", 0)
            summary["revenue"] += record.get("revenue", 0.0)
            summary["spend"] += record.get("spend", 0.0)

        self._insert_metric(
            campaign_id,
            "performance_total_impressions",
            float(total_impressions),
            {"aspect_summary": aspect_summary}
        )
        self._insert_metric(
            campaign_id,
            "performance_total_conversions",
            float(total_conversions),
            {
                "impressions": total_impressions,
                "clicks": total_clicks,
                "revenue": total_revenue,
                "spend": total_spend
            }
        )
        self._insert_metric(
            campaign_id,
            "performance_roi_percentage",
            roi,
            {
                "total_revenue": total_revenue,
                "total_spend": total_spend,
                "impressions": total_impressions,
                "conversions": total_conversions
            }
        )
    
    def get_campaign(self, campaign_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a campaign with all generated content."""
        if not self.db.connect():
            return None
        
        try:
            # Get campaign
            campaign_query = "SELECT * FROM campaigns WHERE id = %s"
            campaign_result = self.db.execute_query(campaign_query, (campaign_id,))
            
            if not campaign_result:
                return None
            
            campaign = campaign_result[0]
            
            # Get products
            products_query = "SELECT * FROM campaign_products WHERE campaign_id = %s"
            products_result = self.db.execute_query(products_query, (campaign_id,))
            campaign['products'] = products_result or []
            
            # Get generated content
            content_query = """
                SELECT * FROM generated_content 
                WHERE campaign_id = %s 
                ORDER BY product_id, aspect_ratio
            """
            content_result = self.db.execute_query(content_query, (campaign_id,))
            campaign['generated_content'] = content_result or []
            
            performance_query = """
                SELECT * FROM campaign_performance
                WHERE campaign_id = %s
                ORDER BY product_id, aspect_ratio
            """
            performance_result = self.db.execute_query(performance_query, (campaign_id,))
            campaign['performance'] = performance_result or []
            
            # Get metrics
            metrics_query = """
                SELECT * FROM campaign_metrics 
                WHERE campaign_id = %s
            """
            metrics_result = self.db.execute_query(metrics_query, (campaign_id,))
            campaign['metrics'] = metrics_result or []
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error retrieving campaign: {e}")
            return None
        finally:
            self.db.disconnect()
    
    def list_campaigns(self, brand_name: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List all campaigns, optionally filtered by brand."""
        if not self.db.connect():
            return []
        
        try:
            if brand_name:
                query = "SELECT * FROM campaigns WHERE brand_name = %s ORDER BY created_at DESC LIMIT %s"
                params = (brand_name, limit)
            else:
                query = "SELECT * FROM campaigns ORDER BY created_at DESC LIMIT %s"
                params = (limit,)
            
            results = self.db.execute_query(query, params)
            return results or []
            
        except Exception as e:
            logger.error(f"Error listing campaigns: {e}")
            return []
        finally:
            self.db.disconnect()
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get overall metrics summary."""
        if not self.db.connect():
            return {}
        
        try:
            # Total campaigns
            total_query = "SELECT COUNT(*) as total FROM campaigns"
            total_result = self.db.execute_query(total_query)
            total_campaigns = total_result[0]['total'] if total_result else 0
            
            # Total content pieces
            content_query = "SELECT COUNT(*) as total FROM generated_content"
            content_result = self.db.execute_query(content_query)
            total_content = content_result[0]['total'] if content_result else 0
            
            # Campaigns by brand
            brand_query = """
                SELECT brand_name, COUNT(*) as count 
                FROM campaigns 
                GROUP BY brand_name
            """
            brand_result = self.db.execute_query(brand_query)
            
            return {
                "total_campaigns": total_campaigns,
                "total_content_pieces": total_content,
                "campaigns_by_brand": brand_result or [],
                "average_content_per_campaign": total_content / total_campaigns if total_campaigns > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting metrics summary: {e}")
            return {}
        finally:
            self.db.disconnect()
    
    def delete_campaign(self, campaign_id: int) -> bool:
        """
        Delete a campaign and all its associated content and metrics.
        
        Args:
            campaign_id: ID of the campaign to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        if not self.db.connect():
            logger.error("Failed to connect to database")
            return False
        
        try:
            # First verify the campaign exists
            campaign_query = "SELECT id, brand_name, campaign_name FROM campaigns WHERE id = %s"
            campaign_result = self.db.execute_query(campaign_query, (campaign_id,))
            
            if not campaign_result:
                logger.warning(f"Campaign with ID {campaign_id} not found")
                return False
            
            campaign_info = campaign_result[0]
            
            # Delete the campaign (CASCADE will automatically delete related content and metrics)
            delete_query = "DELETE FROM campaigns WHERE id = %s"
            
            if not self.db.execute_update(delete_query, (campaign_id,)):
                logger.error(f"Failed to delete campaign {campaign_id}")
                return False
            
            logger.info(f"Deleted campaign {campaign_id}: {campaign_info['brand_name']} - {campaign_info['campaign_name']}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting campaign: {e}")
            return False
        finally:
            self.db.disconnect()
