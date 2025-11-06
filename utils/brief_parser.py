"""
Parser for campaign briefs in JSON and YAML formats.
"""
import json
import yaml
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import logging

from utils.config import Config

logger = logging.getLogger(__name__)


class BriefParser:
    """Parses campaign briefs from JSON or YAML files."""

    @staticmethod
    def parse_brief(file_path: str) -> Dict[str, Any]:
        """
        Parse a campaign brief from JSON or YAML file.

        Supported formats:
        1. Legacy single-language structure (top-level fields)
        2. New multi-language structure:
           {
             "languages": {
               "English": { ... language-specific fields ... },
               "Spanish": { ... }
             }
           }

        Args:
            file_path: Path to brief file (JSON or YAML)

        Returns:
            Dictionary with normalized brief data and language variants.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Brief file not found: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.suffix.lower() in ['.yaml', '.yml']:
                data = yaml.safe_load(f)
            else:
                data = json.load(f)

        if not isinstance(data, dict):
            raise ValueError("Brief file must contain a JSON/YAML object at the root.")

        config = Config()
        supported_map = {lang.lower(): lang for lang in config.SUPPORTED_LANGUAGES}

        if 'languages' in data:
            language_variants, base_language = BriefParser._parse_language_root(
                data['languages'],
                supported_map,
                config
            )
        else:
            # Legacy structure, treat as single language brief
            normalized_entry = BriefParser._normalize_language_entry(
                data,
                config.DEFAULT_TARGET_LANGUAGE,
                supported_map,
                config
            )
            language_variants = {
                normalized_entry['language']: normalized_entry
            }
            base_language = normalized_entry['language']

        if base_language not in language_variants:
            raise ValueError("Could not determine a base language for the brief.")

        base_entry = language_variants[base_language]
        if not base_entry['is_complete']:
            raise ValueError(
                f"The {base_language} language entry is missing required fields for campaign generation."
            )

        # Ensure all variants align with base products
        base_products = base_entry['products']
        for language, entry in language_variants.items():
            if len(entry['products']) != len(base_products):
                logger.warning(
                    "Language '%s' has %d products but base language has %d. "
                    "Marking as incomplete for localization overrides.",
                    language,
                    len(entry['products']),
                    len(base_products)
                )
                entry['is_complete'] = False

        campaign_languages = BriefParser._collect_campaign_languages(
            language_variants,
            base_language,
            config
        )

        normalized_brief = {
            "brand_name": base_entry['brand_name'],
            "campaign_name": base_entry['campaign_name'],
            "target_audience": base_entry['target_audience'],
            "target_region": base_entry.get('target_region'),
            "campaign_message": base_entry['campaign_message'],
            "products": base_products,
            "brand_guidelines": base_entry.get('brand_guidelines'),
            "brand_keywords": base_entry.get('brand_keywords', []),
            "prohibited_words": base_entry.get('prohibited_words', []),
            "local_trends": base_entry.get('local_trends'),
            "consumer_preferences": base_entry.get('consumer_preferences'),
            "target_languages": campaign_languages,
            "language_variants": language_variants,
            "base_language": base_language,
        }

        logger.info(
            "Parsed brief '%s' with %d products across languages: %s",
            normalized_brief["campaign_name"],
            len(base_products),
            ", ".join(campaign_languages)
        )
        return normalized_brief

    @staticmethod
    def _parse_language_root(
        languages_node: Any,
        supported_map: Dict[str, str],
        config: Config
    ) -> Tuple[Dict[str, Dict[str, Any]], str]:
        if not isinstance(languages_node, dict) or not languages_node:
            raise ValueError("The 'languages' section must be a non-empty object.")

        language_variants: Dict[str, Dict[str, Any]] = {}
        for language_key, entry in languages_node.items():
            canonical_language = supported_map.get(language_key.lower(), language_key.title())
            normalized_entry = BriefParser._normalize_language_entry(
                entry,
                canonical_language,
                supported_map,
                config
            )
            language_variants[canonical_language] = normalized_entry

        # Determine base language preference: config default > English > first complete > first
        preferred_order = [
            config.DEFAULT_TARGET_LANGUAGE,
            "English"
        ]
        base_language = None
        for candidate in preferred_order:
            if candidate in language_variants and language_variants[candidate]['is_complete']:
                base_language = candidate
                break

        if base_language is None:
            for language, entry in language_variants.items():
                if entry['is_complete']:
                    base_language = language
                    break

        if base_language is None:
            base_language = next(iter(language_variants.keys()))

        return language_variants, base_language

    @staticmethod
    def _normalize_language_entry(
        entry: Any,
        language: str,
        supported_map: Dict[str, str],
        config: Config
    ) -> Dict[str, Any]:
        if not isinstance(entry, dict):
            raise ValueError(f"Language entry for '{language}' must be an object.")

        normalized = {
            "language": language,
            "brand_name": entry.get("brand_name"),
            "campaign_name": entry.get("campaign_name"),
            "target_audience": entry.get("target_audience"),
            "target_region": entry.get("target_region"),
            "campaign_message": entry.get("campaign_message"),
            "brand_guidelines": entry.get("brand_guidelines"),
            "local_trends": entry.get("local_trends"),
            "consumer_preferences": entry.get("consumer_preferences"),
            "brand_keywords": BriefParser._normalize_string_list(entry.get("brand_keywords")),
            "prohibited_words": BriefParser._normalize_string_list(entry.get("prohibited_words")),
            "products": BriefParser._normalize_products(entry.get("products")),
            "target_languages": BriefParser._normalize_target_languages(
                entry.get("target_languages"),
                supported_map,
                config
            )
        }

        normalized["is_complete"] = BriefParser._language_has_required_fields(normalized)
        return normalized

    @staticmethod
    def _normalize_products(products: Any) -> List[Dict[str, Any]]:
        normalized_products: List[Dict[str, Any]] = []
        if not isinstance(products, list):
            return normalized_products

        for product in products:
            if not isinstance(product, dict):
                continue
            name = str(product.get("name", "")).strip()
            description = str(product.get("description", "")).strip()
            normalized_products.append({
                "name": name,
                "description": description,
                "category": product.get("category"),
                "local_trends": product.get("local_trends"),
                "consumer_preferences": product.get("consumer_preferences"),
                "target_languages": BriefParser._normalize_string_list(product.get("target_languages"))
            })
        return normalized_products

    @staticmethod
    def _normalize_target_languages(
        languages: Any,
        supported_map: Dict[str, str],
        config: Config
    ) -> List[str]:
        normalized = BriefParser._normalize_string_list(languages)
        if not normalized:
            normalized = [config.DEFAULT_TARGET_LANGUAGE]
        else:
            normalized = [
                supported_map.get(lang.lower(), lang.title())
                for lang in normalized
            ]
        return normalized

    @staticmethod
    def _normalize_string_list(values: Any) -> List[str]:
        if not values:
            return []
        if isinstance(values, str):
            values = [segment.strip() for segment in values.split(',')]
        normalized: List[str] = []
        seen = set()
        for value in values:
            if value is None:
                continue
            item = str(value).strip()
            if not item:
                continue
            if item.lower() in seen:
                continue
            normalized.append(item)
            seen.add(item.lower())
        return normalized

    @staticmethod
    def _language_has_required_fields(entry: Dict[str, Any]) -> bool:
        required_fields = ["brand_name", "campaign_name", "campaign_message", "target_audience"]
        if any(not entry.get(field) for field in required_fields):
            return False

        products = entry.get("products") or []
        if len(products) < 2:
            return False

        for product in products:
            if not product.get("name") or not product.get("description"):
                return False
        return True

    @staticmethod
    def _collect_campaign_languages(
        language_variants: Dict[str, Dict[str, Any]],
        base_language: str,
        config: Config
    ) -> List[str]:
        languages = list(language_variants.keys())
        if base_language in languages:
            languages.remove(base_language)
        ordered = [base_language]
        ordered.extend(sorted(languages))
        if config.DEFAULT_TARGET_LANGUAGE not in ordered:
            ordered.insert(0, config.DEFAULT_TARGET_LANGUAGE)
            ordered = BriefParser._deduplicate_preserve_order(ordered)
        return ordered

    @staticmethod
    def _deduplicate_preserve_order(items: List[str]) -> List[str]:
        seen = set()
        result = []
        for item in items:
            key = item.lower()
            if key in seen:
                continue
            seen.add(key)
            result.append(item)
        return result

    @staticmethod
    def create_example_brief(output_path: str = "example_brief.json"):
        """Create an example brief file using the multi-language structure."""
        example = {
            "languages": {
                "English": {
                    "brand_name": "Nike",
                    "campaign_name": "World Soccer Cup 2025",
                    "target_audience": "Sports enthusiasts, ages 18-45",
                    "target_region": "North America",
                    "target_languages": ["English", "French", "Spanish"],
                    "local_trends": "Soccer fever ahead of the World Cup; focus on national pride and community viewing events",
                    "consumer_preferences": "Value performance gear that is stylish yet breathable; appreciates motivational messaging",
                    "campaign_message": "Just Do It. Performance comes with a reward, a refreshing reward: Nike.",
                    "products": [
                        {
                            "name": "Nike Air Max Running Shoes",
                            "description": "Premium running shoes with advanced cushioning technology",
                            "category": "Footwear",
                            "local_trends": "Highlight the new cleat-inspired outsole for turf play",
                            "target_languages": ["English", "Spanish"]
                        },
                        {
                            "name": "Nike Dri-FIT Training Shirt",
                            "description": "Moisture-wicking performance training shirt",
                            "category": "Apparel",
                            "local_trends": "Emphasise breathable mesh panels for stadium watch parties",
                            "target_languages": ["English", "French"]
                        }
                    ],
                    "brand_guidelines": "Use bold, energetic colours. Maintain 'Just Do It' brand voice.",
                    "brand_keywords": ["Just Do It", "Nike", "Performance"],
                    "prohibited_words": ["discount", "cheap", "free"]
                },
                "Spanish": {
                    "brand_name": "Nike",
                    "campaign_name": "Copa Mundial 2025",
                    "target_audience": "Aficionados al deporte, edades 18-45",
                    "target_region": "Latinoamérica",
                    "campaign_message": "Solo hazlo. La recompensa del rendimiento llega con Nike.",
                    "local_trends": "Celebraciones comunitarias del fútbol, viewing parties en plazas y bares",
                    "consumer_preferences": "Buscan estilo vibrante y tecnología que ayude a jugar y apoyar al equipo",
                    "brand_guidelines": "Mantén un tono motivador y cercano; resalta colores de equipo locales cuando sea posible.",
                    "products": [
                        {
                            "name": "Nike Air Max Zapatillas de Running",
                            "description": "Amortiguación avanzada con soporte para cambios rápidos de ritmo",
                            "category": "Calzado"
                        },
                        {
                            "name": "Playera Nike Dri-FIT",
                            "description": "Tela ligera que mantiene el sudor alejado para apoyar durante todo el partido",
                            "category": "Indumentaria"
                        }
                    ]
                },
                "French": {
                    "brand_name": "Nike",
                    "campaign_name": "Coupe du Monde 2025",
                    "target_audience": "Supporters de football, 18-45 ans",
                    "campaign_message": "Just Do It. Avec Nike, la victoire se vit à chaque instant.",
                    "brand_guidelines": "Ton audacieux mais élégant; intégrer des références aux supporters locaux.",
                    "products": [
                        {
                            "name": "Nike Air Max Chaussures de Running"
                        },
                        {
                            "name": "Tee-shirt Nike Dri-FIT"
                        }
                    ]
                }
            }
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(example, f, indent=2, ensure_ascii=False)

        logger.info(f"Created example brief: {output_path}")
        return output_path

