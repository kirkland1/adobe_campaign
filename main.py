"""
Main entry point for the Campaign Generator application.
"""
import argparse
import logging
import sys
import os
import json
from services.campaign_generator import CampaignGenerator
from db.database import Database
from utils.brief_parser import BriefParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def init_database():
    """Initialize the database schema."""
    db = Database()
    if not db.connect():
        logger.error("Failed to connect to database. Please check your MySQL configuration.")
        return False
    
    if not db.initialize_schema():
        logger.error("Failed to initialize database schema.")
        db.disconnect()
        return False
    
    db.disconnect()
    logger.info("Database initialized successfully.")
    return True

def create_campaign_interactive():
    """Interactive campaign creation."""
    print("\n=== Campaign Generator ===")
    print("Create a new campaign\n")
    
    brand_name = input("Brand Name: ").strip()
    if not brand_name:
        print("Brand name is required.")
        return
    
    campaign_name = input("Campaign Name: ").strip()
    if not campaign_name:
        print("Campaign name is required.")
        return
    
    target_audience = input("Target Audience: ").strip()
    if not target_audience:
        print("Target audience is required.")
        return
    
    target_region = input("Target Region/Market (optional, press Enter to skip): ").strip()
    if not target_region:
        target_region = None

    generator = CampaignGenerator()
    supported_languages = generator.config.SUPPORTED_LANGUAGES or [generator.config.DEFAULT_TARGET_LANGUAGE]
    print(f"Supported languages: {', '.join(supported_languages)}")
    languages_input = input("Target languages (comma-separated, press Enter for all supported): ").strip()
    if languages_input:
        target_languages = [lang.strip() for lang in languages_input.split(',') if lang.strip()]
    else:
        target_languages = supported_languages
    target_languages = generator._normalize_languages(target_languages)

    local_trends = input("Local trends or cultural insights (optional): ").strip()
    if not local_trends:
        local_trends = None

    consumer_preferences = input("Consumer preferences/motivations (optional): ").strip()
    if not consumer_preferences:
        consumer_preferences = None

    brand_keywords_input = input("Brand keywords to include (comma-separated, optional): ").strip()
    brand_keywords = [kw.strip() for kw in brand_keywords_input.split(',') if kw.strip()] if brand_keywords_input else []

    prohibited_words_input = input("Prohibited words/phrases (comma-separated, optional): ").strip()
    prohibited_words = [pw.strip() for pw in prohibited_words_input.split(',') if pw.strip()] if prohibited_words_input else []
    
    print("\nCampaign Message (press Enter twice to finish):")
    lines = []
    while True:
        line = input()
        if line == "" and lines and lines[-1] == "":
            break
        lines.append(line)
    campaign_message = "\n".join(lines[:-1]).strip()
    
    if not campaign_message:
        print("Campaign message is required.")
        return
    
    brand_guidelines = input("Brand Guidelines (optional, press Enter to skip): ").strip()
    if not brand_guidelines:
        brand_guidelines = None
    
    # Collect products (at least 2 required)
    print("\nEnter products (at least 2 required):")
    products = []
    while len(products) < 2:
        print(f"\nProduct {len(products) + 1}:")
        product_name = input("  Product Name: ").strip()
        if not product_name:
            if len(products) >= 2:
                break
            print("Product name is required (need at least 2 products).")
            continue
        
        product_desc = input("  Product Description (optional): ").strip()
        product_cat = input("  Product Category (optional): ").strip()
        product_local_trends = input("  Product-specific local trends (optional): ").strip()
        product_consumer_preferences = input("  Product-specific consumer preferences (optional): ").strip()
        product_languages_input = input("  Product-specific target languages (comma-separated, optional): ").strip()
        product_brand_keywords = input("  Product-specific brand keywords (comma-separated, optional): ").strip()
        product_prohibited = input("  Product-specific prohibited words (comma-separated, optional): ").strip()
        product_languages = None
        if product_languages_input:
            product_languages = generator._normalize_languages(
                [lang.strip() for lang in product_languages_input.split(',') if lang.strip()]
            )
        
        products.append({
            "name": product_name,
            "description": product_desc if product_desc else "",
            "category": product_cat if product_cat else None,
            "local_trends": product_local_trends or None,
            "consumer_preferences": product_consumer_preferences or None,
            "target_languages": product_languages,
            "brand_keywords": [kw.strip() for kw in product_brand_keywords.split(',') if kw.strip()] if product_brand_keywords else None,
            "prohibited_words": [pw.strip() for pw in product_prohibited.split(',') if pw.strip()] if product_prohibited else None
        })
    
    # Ask if more products
    while True:
        more = input(f"\nAdd another product? (y/n, currently {len(products)}): ").strip().lower()
        if more not in ['y', 'yes']:
            break
        product_name = input("  Product Name: ").strip()
        if not product_name:
            print("  Skipping additional product (no name provided).")
            continue
        product_desc = input("  Product Description (optional): ").strip()
        product_cat = input("  Product Category (optional): ").strip()
        product_local_trends = input("  Product-specific local trends (optional): ").strip()
        product_consumer_preferences = input("  Product-specific consumer preferences (optional): ").strip()
        product_languages_input = input("  Product-specific target languages (comma-separated, optional): ").strip()
        product_brand_keywords = input("  Product-specific brand keywords (comma-separated, optional): ").strip()
        product_prohibited = input("  Product-specific prohibited words (comma-separated, optional): ").strip()
        product_languages = None
        if product_languages_input:
            product_languages = generator._normalize_languages(
                [lang.strip() for lang in product_languages_input.split(',') if lang.strip()]
            )
        products.append({
            "name": product_name,
            "description": product_desc if product_desc else "",
            "category": product_cat if product_cat else None,
            "local_trends": product_local_trends or None,
            "consumer_preferences": product_consumer_preferences or None,
            "target_languages": product_languages,
            "brand_keywords": [kw.strip() for kw in product_brand_keywords.split(',') if kw.strip()] if product_brand_keywords else None,
            "prohibited_words": [pw.strip() for pw in product_prohibited.split(',') if pw.strip()] if product_prohibited else None
        })
    
    print(f"\nGenerating campaign with {len(products)} products...")
    campaign_id = generator.create_campaign(
        brand_name=brand_name,
        campaign_name=campaign_name,
        target_audience=target_audience,
        target_region=target_region,
        campaign_message=campaign_message,
        products=products,
        brand_guidelines=brand_guidelines,
        target_languages=target_languages,
        local_trends=local_trends,
        consumer_preferences=consumer_preferences,
        brand_keywords=brand_keywords,
        prohibited_words=prohibited_words
    )
    
    if campaign_id:
        print(f"\n✓ Campaign created successfully! Campaign ID: {campaign_id}")
        print("\nGenerated content and images:")
        campaign = generator.get_campaign(campaign_id)
        if campaign:
            performance_rows = campaign.get('performance', [])
            for product in campaign.get('products', []):
                print(f"\n  Product: {product['product_name']}")
                product_contents = [c for c in campaign.get('generated_content', []) 
                                 if c.get('product_id') == product['id']]
                for content in product_contents:
                    ratio_info = generator.config.ASPECT_RATIOS.get(content['aspect_ratio'], {})
                    print(f"    - {content['aspect_ratio']} ({ratio_info.get('ratio', 'N/A')})")
                    metadata = {}
                    if content.get('metadata'):
                        try:
                            metadata = json.loads(content['metadata'])
                        except json.JSONDecodeError:
                            metadata = {}
                    if content.get('final_image_path'):
                        print(f"      [English] Final image: {content['final_image_path']}")
                    localized_outputs = metadata.get('localized_outputs') or []
                    for loc in localized_outputs:
                        language = loc.get('language')
                        final_image = loc.get('final_image')
                        if not language or not final_image:
                            continue
                        if final_image == content.get('final_image_path'):
                            continue
                        source = loc.get('source')
                        if not source:
                            source = "translated" if loc.get('translated') else "original"
                        print(f"      [{language}] Final image ({source}): {final_image}")
                    perf = next((p for p in performance_rows if p.get('product_id') == product['id'] and p.get('aspect_ratio') == content['aspect_ratio']), None)
                    if perf:
                        metric_data = {}
                        if perf.get('metric_data'):
                            try:
                                metric_data = json.loads(perf['metric_data'])
                            except json.JSONDecodeError:
                                metric_data = {}
                        roi_value = metric_data.get('roi')
                        print(f"      Impressions: {perf.get('impressions')} | Clicks: {perf.get('clicks')} | Conversions: {perf.get('conversions')}")
                        if roi_value is not None:
                            print(f"      Revenue: ${perf.get('revenue')} | Spend: ${perf.get('spend')} | ROI: {roi_value}%")
                        else:
                            print(f"      Revenue: ${perf.get('revenue')} | Spend: ${perf.get('spend')}")
            
            print(f"\nOutput folder: output/campaign_{campaign_id}/")
    else:
        print("\n✗ Failed to create campaign. Please check logs for details.")

def view_campaign(campaign_id: int):
    """View a specific campaign."""
    generator = CampaignGenerator()
    campaign = generator.get_campaign(campaign_id)
    
    if not campaign:
        print(f"Campaign with ID {campaign_id} not found.")
        return
    
    print(f"\n=== Campaign: {campaign['campaign_name']} ===")
    print(f"Brand: {campaign['brand_name']}")
    print(f"Target Audience: {campaign['target_audience']}")
    if campaign.get('target_region'):
        print(f"Target Region: {campaign['target_region']}")
    print(f"Campaign Message: {campaign['campaign_message']}")
    print(f"Created: {campaign['created_at']}")
    
    print(f"\nProducts ({len(campaign.get('products', []))}):")
    for product in campaign.get('products', []):
        print(f"  - {product['product_name']}")
        if product.get('product_description'):
            print(f"    {product['product_description']}")
    
    print(f"\nGenerated Content and Images:")
    
    # Group by product
    performance_rows = campaign.get('performance', [])
    for product in campaign.get('products', []):
        print(f"\n--- Product: {product['product_name']} ---")
        product_contents = [c for c in campaign.get('generated_content', []) 
                           if c.get('product_id') == product['id']]
        
        for content in product_contents:
            ratio_info = generator.config.ASPECT_RATIOS.get(content['aspect_ratio'], {})
            print(f"\n  {content['aspect_ratio'].upper()} ({ratio_info.get('ratio', 'N/A')}):")
            if content.get('copy_text'):
                print(f"  Copy: {content['copy_text'][:100]}...")
            if content.get('image_path'):
                print(f"  Base Image: {content['image_path']}")
            metadata = {}
            if content.get('metadata'):
                try:
                    metadata = json.loads(content['metadata'])
                except json.JSONDecodeError:
                    metadata = {}
            if content.get('final_image_path'):
                print(f"  [English] Final Image: {content['final_image_path']}")
            localized_outputs = metadata.get('localized_outputs') or []
            for loc in localized_outputs:
                language = loc.get('language')
                final_image = loc.get('final_image')
                if not language or not final_image:
                    continue
                if final_image == content.get('final_image_path'):
                    continue
                source = loc.get('source')
                if not source:
                    source = "translated" if loc.get('translated') else "original"
                print(f"  [{language}] Final Image ({source}): {final_image}")
            perf = next((p for p in performance_rows if p.get('product_id') == product['id'] and p.get('aspect_ratio') == content['aspect_ratio']), None)
            if perf:
                metric_data = {}
                if perf.get('metric_data'):
                    try:
                        metric_data = json.loads(perf['metric_data'])
                    except json.JSONDecodeError:
                        metric_data = {}
                roi_value = metric_data.get('roi')
                print(f"  Impressions: {perf.get('impressions')} | Clicks: {perf.get('clicks')} | Conversions: {perf.get('conversions')}")
                if roi_value is not None:
                    print(f"  Revenue: ${perf.get('revenue')} | Spend: ${perf.get('spend')} | ROI: {roi_value}%")
                else:
                    print(f"  Revenue: ${perf.get('revenue')} | Spend: ${perf.get('spend')}")

def list_campaigns(brand_name: str = None):
    """List all campaigns."""
    generator = CampaignGenerator()
    campaigns = generator.list_campaigns(brand_name=brand_name)
    
    if not campaigns:
        print("No campaigns found.")
        return
    
    print(f"\n=== Campaigns {f'for {brand_name}' if brand_name else ''} ===")
    for campaign in campaigns:
        print(f"\nID: {campaign['id']}")
        print(f"  Brand: {campaign['brand_name']}")
        print(f"  Campaign: {campaign['campaign_name']}")
        print(f"  Created: {campaign['created_at']}")

def show_metrics():
    """Show metrics summary."""
    generator = CampaignGenerator()
    metrics = generator.get_metrics_summary()
    
    print("\n=== Metrics Summary ===")
    print(f"Total Campaigns: {metrics.get('total_campaigns', 0)}")
    print(f"Total Content Pieces: {metrics.get('total_content_pieces', 0)}")
    print(f"Average Content per Campaign: {metrics.get('average_content_per_campaign', 0):.2f}")
    
    if metrics.get('campaigns_by_brand'):
        print("\nCampaigns by Brand:")
        for brand in metrics['campaigns_by_brand']:
            print(f"  {brand['brand_name']}: {brand['count']}")

def delete_campaign(campaign_id: int, confirm: bool = False):
    """Delete a campaign."""
    generator = CampaignGenerator()
    
    # First, show the campaign details for confirmation
    campaign = generator.get_campaign(campaign_id)
    
    if not campaign:
        print(f"Campaign with ID {campaign_id} not found.")
        return
    
    print(f"\n=== Campaign to Delete ===")
    print(f"ID: {campaign['id']}")
    print(f"Brand: {campaign['brand_name']}")
    print(f"Campaign: {campaign['campaign_name']}")
    print(f"Created: {campaign['created_at']}")
    print(f"Content Pieces: {len(campaign.get('generated_content', []))}")
    
    if not confirm:
        response = input("\nAre you sure you want to delete this campaign? (yes/no): ").strip().lower()
        if response not in ['yes', 'y']:
            print("Deletion cancelled.")
            return
    
    if generator.delete_campaign(campaign_id):
        print(f"\n✓ Campaign {campaign_id} deleted successfully!")
        print("All associated content and metrics have been removed.")
    else:
        print(f"\n✗ Failed to delete campaign {campaign_id}. Please check logs for details.")

def create_campaign_from_brief(brief_file: str):
    """Create campaign from JSON/YAML brief file."""
    try:
        brief_data = BriefParser.parse_brief(brief_file)
        print(f"\n✓ Parsed brief: {brief_data['campaign_name']}")
        print(f"  Products: {len(brief_data['products'])}")
        print(f"  Brand: {brief_data['brand_name']}")
        
        print("\nGenerating campaign...")
        generator = CampaignGenerator()
        campaign_id = generator.create_campaign_from_brief(brief_data)
        
        if campaign_id:
            print(f"\n✓ Campaign created successfully! Campaign ID: {campaign_id}")
            campaign = generator.get_campaign(campaign_id)
            if campaign:
                print(f"\nGenerated outputs:")
                print(f"  Output folder: output/campaign_{campaign_id}/")
                for product in campaign.get('products', []):
                    print(f"    Product: {product['product_name']}")
                    product_contents = [c for c in campaign.get('generated_content', []) 
                                     if c.get('product_id') == product['id']]
                    for content in product_contents:
                        if content.get('final_image_path'):
                            print(f"      {content['aspect_ratio']}: {content['final_image_path']}")
        else:
            print("\n✗ Failed to create campaign. Please check logs for details.")
    except Exception as e:
        print(f"\n✗ Error processing brief: {e}")
        logger.error(f"Error processing brief: {e}", exc_info=True)

def create_example_brief():
    """Create an example brief file."""
    parser = BriefParser()
    filename = parser.create_example_brief("example_brief.json")
    print(f"\n✓ Created example brief: {filename}")
    print("You can edit this file and use it with: python main.py create --brief example_brief.json")

def main():
    parser = argparse.ArgumentParser(description="Campaign Generator - GenAI-powered social media campaign creation")
    parser.add_argument(
        'command',
        choices=['init', 'create', 'view', 'list', 'delete', 'metrics', 'check-empty', 'example-brief'],
        help='Command to execute'
    )
    parser.add_argument('--campaign-id', type=int, help='Campaign ID for view/delete commands')
    parser.add_argument('--brand', type=str, help='Brand name filter for list command')
    parser.add_argument('--force', action='store_true', help='Skip confirmation prompt for delete command')
    parser.add_argument('--brief', type=str, help='Path to JSON/YAML brief file for create command')
    
    args = parser.parse_args()
    
    if args.command == 'init':
        if not init_database():
            sys.exit(1)
        print("Database initialized. You can now create campaigns.")
    
    elif args.command == 'create':
        if args.brief:
            create_campaign_from_brief(args.brief)
        else:
            create_campaign_interactive()
    
    elif args.command == 'example-brief':
        create_example_brief()
    
    elif args.command == 'view':
        if not args.campaign_id:
            print("Error: --campaign-id is required for view command")
            sys.exit(1)
        view_campaign(args.campaign_id)
    
    elif args.command == 'delete':
        if not args.campaign_id:
            print("Error: --campaign-id is required for delete command")
            sys.exit(1)
        delete_campaign(args.campaign_id, confirm=args.force)
    
    elif args.command == 'list':
        list_campaigns(brand_name=args.brand)
    
    elif args.command == 'metrics':
        show_metrics()
    
    elif args.command == 'check-empty':
        check_empty_content()

def check_empty_content():
    """Check for campaigns with empty copy_text."""
    from db.database import Database
    
    db = Database()
    if not db.connect():
        print("Failed to connect to database.")
        return
    
    try:
        # Find all generated_content with empty copy_text
        query = """
            SELECT gc.id, gc.campaign_id, gc.aspect_ratio, 
                   c.brand_name, c.campaign_name,
                   LENGTH(gc.copy_text) as copy_length,
                   gc.copy_text as copy_preview
            FROM generated_content gc
            JOIN campaigns c ON gc.campaign_id = c.id
            WHERE LENGTH(COALESCE(gc.copy_text, '')) = 0 OR gc.copy_text IS NULL
            ORDER BY gc.campaign_id, gc.aspect_ratio
        """
        
        results = db.execute_query(query)
        
        if not results:
            print("\n✓ No empty copy_text found. All campaigns have content!")
            return
        
        print(f"\n⚠ Found {len(results)} records with empty copy_text:\n")
        for row in results:
            print(f"Campaign ID: {row['campaign_id']} ({row['brand_name']} - {row['campaign_name']})")
            print(f"  Aspect Ratio: {row['aspect_ratio']}")
            print(f"  Content ID: {row['id']}")
            print(f"  Copy Length: {row['copy_length']}")
            print(f"  Preview: {row['copy_preview'][:100] if row['copy_preview'] else 'NULL'}...")
            print()
        
        # Also show summary by campaign
        summary_query = """
            SELECT c.id, c.brand_name, c.campaign_name,
                   COUNT(*) as empty_count,
                   GROUP_CONCAT(gc.aspect_ratio) as empty_aspects
            FROM campaigns c
            JOIN generated_content gc ON c.id = gc.campaign_id
            WHERE LENGTH(COALESCE(gc.copy_text, '')) = 0 OR gc.copy_text IS NULL
            GROUP BY c.id, c.brand_name, c.campaign_name
        """
        
        summary = db.execute_query(summary_query)
        if summary:
            print("\nSummary by Campaign:")
            for row in summary:
                print(f"  Campaign {row['id']}: {row['empty_count']} empty ({row['empty_aspects']})")
    
    except Exception as e:
        print(f"Error checking empty content: {e}")
    finally:
        db.disconnect()

if __name__ == "__main__":
    main()

