# Campaign Generator - GenAI-Powered Creative Automation Pipeline

A Python-based creative automation pipeline that uses OpenAI's DALL-E and GPT models with MySQL to generate complete social media campaign assets including images and text overlays.

## Features

- **Multi-Product Campaigns**: Support for multiple products per campaign (minimum 2 products as required)
- **Multi-format Asset Generation**: Automatically generates images and content for three social media aspect ratios:
  - Instagram Square (1:1) - 1080x1080
  - Instagram Stories (9:16) - 1080x1920
  - Facebook Landscape (16:9) - 1920x1080

- **AI-Powered Content & Images**: 
  - Uses OpenAI GPT models to generate platform-optimized copy
  - Uses OpenAI DALL-E to generate campaign images when assets are missing
  - Automatically composites campaign message text overlay on images

- **Asset Management**: 
  - Accepts input assets from local `assets/` folder
  - Reuses existing assets when available
  - Generates new images using DALL-E when assets are missing

- **JSON/YAML Brief Support**: Accept campaign briefs from structured files with a `languages` root. Provide per-language overrides (copy, audience, products) or rely on automatic translation when only the English block is complete.

- **Localization & Cultural Resonance**: Tailors copy using region-specific trends, localizes assets into supported languages (English, French, Spanish by default), and stores per-language outputs.

- **Brand Compliance Checks**: Automatically validates copy against required brand keywords and prohibited terms, logging pass rates for review.

- **Organized Output**: Saves generated outputs to folder structure:
  ```
  output/
    campaign_{id}/
      product_{name}/
        aspect_ratio/
          base_image.png
          final_image.png (with text overlay)
  ```

- **Database Storage**: MySQL database stores campaigns, products, assets, generated content, and metrics

- **Metrics & Insights**: Tracks generated content volume, localization translation rates, and brand compliance pass rates for faster approvals

## Prerequisites

- Python 3.8+
- MySQL 5.7+ or MySQL 8.0+
- OpenAI API key (for both GPT and DALL-E image generation)

## Installation

1. **Clone or navigate to the project directory**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your credentials:
   - `OPENAI_API_KEY`: Your OpenAI API key
   - MySQL connection details (host, port, user, password, database)

4. **Initialize the database:**
   ```bash
   python main.py init
   ```

   This will create the necessary tables in your MySQL database.

## Testing OpenAI API

If you're experiencing issues with empty content, first test your OpenAI API connection:

```bash
python test_openai.py
```

This will:
- List available models in your account
- Test with OpenAI's official example pattern
- Test multiple models including gpt-4o, gpt-4-turbo, and gpt-5
- Show detailed diagnostics for each model

## Usage

### Create a Campaign from Brief File (Recommended)

Create a campaign from a JSON or YAML brief file:

```bash
# Create an example brief file
python main.py example-brief

# Edit example_brief.json with your campaign details

# Generate campaign from brief
python main.py create --brief example_brief.json
```

**Brief File Format (multi-language root):**
```json
{
  "languages": {
    "English": {
      "brand_name": "Nike",
      "campaign_name": "World Soccer Cup 2025",
      "target_audience": "Sports enthusiasts, ages 18-45",
      "target_region": "North America",
      "campaign_message": "Just Do It. Performance comes with a reward: Nike.",
      "products": [
        {
          "name": "Nike Air Max Running Shoes",
          "description": "Premium running shoes with advanced cushioning technology",
          "category": "Footwear"
        },
        {
          "name": "Nike Dri-FIT Training Shirt",
          "description": "Moisture-wicking performance training shirt",
          "category": "Apparel"
        }
      ],
      "brand_guidelines": "Use bold, energetic colours. Maintain 'Just Do It' brand voice.",
      "target_languages": ["English", "French", "Spanish"]
    },
    "Spanish": {
      "campaign_name": "Copa Mundial 2025",
      "campaign_message": "Solo hazlo. La recompensa del rendimiento llega con Nike.",
      "products": [
        {
          "name": "Zapatillas de Running Nike Air Max",
          "description": "Amortiguación avanzada con soporte para cambios rápidos de ritmo"
        },
        {
          "name": "Playera Nike Dri-FIT",
          "description": "Tela ligera que mantiene el sudor alejado para apoyar todo el partido"
        }
      ]
    }
  }
}
```

If a language block (e.g. Spanish) omits required fields, the pipeline automatically translates the English generation back into that language; otherwise it generates native copy using the supplied overrides.

### Create a Campaign Interactively

Interactively create a new campaign:
```bash
python main.py create
```

This will prompt you for:
- Brand Name
- Campaign Name
- Target Audience
- Target Region/Market (optional)
- Campaign Message
- Products (at least 2 required)
  - Product Name
  - Product Description (optional)
  - Product Category (optional)
- Brand Guidelines (optional)

The system will:
1. Check for existing assets in `assets/` folder
2. Generate images using DALL-E if assets are missing
3. Generate text copy using GPT
4. Composite text overlay on images
5. Save outputs to organized folders

### View a Campaign

View a specific campaign and its generated content:
```bash
python main.py view --campaign-id 1
```

### List Campaigns

List all campaigns:
```bash
python main.py list
```

Filter by brand:
```bash
python main.py list --brand "Nike"
```

### Delete a Campaign

Delete a campaign and all its associated content and metrics:
```bash
python main.py delete --campaign-id 1
```

This will show the campaign details and ask for confirmation before deleting. To skip the confirmation prompt:
```bash
python main.py delete --campaign-id 1 --force
```

**Note:** Deletion is permanent and will remove:
- The campaign record
- All generated content for all aspect ratios
- All associated metrics

### View Metrics

View overall metrics summary:
```bash
python main.py metrics
```

## Project Structure

```
.
├── main.py                 # Main entry point and CLI
├── test_openai.py          # OpenAI API test script
├── requirements.txt        # Python dependencies
├── env.example             # Environment variables template
├── README.md               # This file
│
├── db/                     # Database layer
│   ├── __init__.py
│   └── database.py         # MySQL database operations
│
├── ai/                     # AI/OpenAI integration
│   ├── __init__.py
│   ├── openai_client.py    # OpenAI GPT API client (text generation)
│   └── image_generator.py  # OpenAI DALL-E API client (image generation)
│
├── services/               # Business logic services
│   ├── __init__.py
│   ├── campaign_generator.py  # Core campaign generation service
│   ├── asset_manager.py       # Asset management (input/output)
│   ├── brand_compliance.py    # Brand compliance checks
│   ├── image_compositor.py    # Image compositing (text overlay)
│   └── localization.py        # Localization and translation services
│
└── utils/                  # Utility modules
    ├── __init__.py
    ├── config.py           # Configuration management
    └── brief_parser.py     # JSON/YAML brief parser
```

## Database Schema

### campaigns
- `id`: Primary key  
- `brand_name`, `campaign_name`, `target_audience`, `target_region`  
- `campaign_message`, `brand_guidelines`  
- `created_at`, `updated_at`

### campaign_products
- `id`: Primary key  
- `campaign_id`: Foreign key to campaigns  
- `product_name`, `product_description`, `product_category`  
- `created_at`

### campaign_assets
- `id`: Primary key  
- `campaign_id`, `product_id`: Foreign keys  
- `asset_type`: Aspect ratio identifier  
- `asset_path`: Original asset path (existing or generated)  
- `asset_source`: `existing` or `generated`  
- `metadata`: JSON payload  
- `created_at`

### generated_content
- `id`: Primary key  
- `campaign_id`, `product_id`: Foreign keys  
- `aspect_ratio`, `copy_text`, `description`  
- `image_path`, `final_image_path`  
- `metadata`: JSON containing localized outputs (per-language text/image paths), compliance summaries, and performance info  
- `created_at`

### campaign_metrics
- `id`: Primary key  
- `campaign_id`: Foreign key  
- `metric_name`, `metric_value`  
- `metric_data`: JSON payload (e.g., compliance pass rate, translation rate)  
- `recorded_at`

### campaign_performance
- `id`: Primary key  
- `campaign_id`, `product_id`: Foreign keys  
- `aspect_ratio`  
- `impressions`, `clicks`, `conversions`, `revenue`, `spend`  
- `metric_data`: JSON containing CTR, conversion rate, ROI, localization/compliance flags  
- `recorded_at`

## Success Metrics & Insights

The pipeline records the following metrics automatically in `campaign_metrics` and `campaign_performance`:

- **Content Volume** – number of assets generated per campaign (products × aspect ratios)
- **Brand Compliance Pass Rate** – percentage of copy variations that meet keyword/prohibited-word rules
- **Localization Coverage** – translation rate and languages used across markets
- **Channel Performance** – impressions, clicks, conversions, revenue, spend, CTR, conversion rate, and ROI per product/aspect ratio
- **Roll-up Analytics** – total impressions/conversions and ROI stored alongside aspect-ratio breakdowns for reporting

## Error Handling

The application includes:
- Database connection error handling
- OpenAI API error handling with fallbacks
- Validation for required fields
- Logging for debugging

## Configuration

Key configuration options in `config.py`:
- `OPENAI_MODEL`: GPT model to use (default: "gpt-4")
- `ASPECT_RATIOS`: Customizable aspect ratios and dimensions
- `SUPPORTED_LANGUAGES`: Comma-separated list of supported localization languages (default: English,French,Spanish)
- `DEFAULT_TARGET_LANGUAGE`: Default language for localization (default: English)
- `BRAND_KEYWORDS`: Comma-separated list of required brand keywords
- `PROHIBITED_WORDS`: Comma-separated list of prohibited words

## Key Design Decisions

1. **Modular Architecture**: Separated concerns into `db/`, `ai/`, `services/`, and `utils/` for maintainability
2. **Asset Reuse**: Checks for existing assets before generating new ones to save costs
3. **Organized Output**: Folder structure organized by campaign → product → aspect ratio for easy navigation
4. **DALL-E 3 Integration**: Uses DALL-E 3 for high-quality image generation with appropriate size mapping
5. **Image Compositing**: Uses PIL/Pillow for text overlay to display campaign message on final images
6. **Flexible Input**: Supports both interactive CLI and structured JSON/YAML brief files

## Example Input and Output

### Input (Brief File)
```json
{
  "languages": {
    "English": {
      "brand_name": "Nike",
      "campaign_name": "World Soccer Cup 2025",
      "target_audience": "Sports enthusiasts, ages 18-45",
      "campaign_message": "Just Do It. Performance comes with a reward: Nike.",
      "products": [
        {"name": "Running Shoes", "description": "Premium running shoes"},
        {"name": "Training Shirt", "description": "Performance shirt"}
      ]
    },
    "Spanish": {
      "campaign_name": "Copa Mundial 2025",
      "campaign_message": "Solo hazlo. La recompensa del rendimiento llega con Nike.",
      "products": [
        {"name": "Zapatillas de Running Nike Air Max", "description": "Amortiguación avanzada"},
        {"name": "Playera Nike Dri-FIT", "description": "Tela ligera para apoyar todo el partido"}
      ]
    }
  }
}
```

If a language block supplies all required fields (campaign messaging, audience, and at least two products), copy is generated natively in that language. Otherwise the pipeline reuses the English generation and performs high-quality translation before composing language-specific creatives.

### Output Structure
```
output/
  campaign_1/
    product_running_shoes/
      instagram_square/
        base_image.png
        final_image.png
      instagram_stories/
        base_image.png
        final_image.png
      facebook_landscape/
        base_image.png
        final_image.png
    product_training_shirt/
      instagram_square/
        base_image.png
        final_image.png
      ...
```

## Assumptions and Limitations

1. **DALL-E 3 Size Constraints**: DALL-E 3 only supports specific sizes (1024x1024, 1792x1024, 1024x1792). Images are resized to exact aspect ratios during compositing.
2. **Image Quality**: Generated images are high quality but may need brand-specific adjustments for production use.
3. **Text Overlay**: Simple text overlay implementation; advanced typography and styling may require additional design tools.
4. **Asset Matching**: Asset matching is based on filename containing product name; exact matching may need refinement.
5. **Local Storage**: Uses local file system; cloud storage integration (AWS, Azure, Dropbox) is not implemented but can be added.

## Notes

- The project is designed to be completable in 6-8 hours as a POC
- No Adobe-specific tools are required
- Uses generic approaches suitable for any brand
- Supports any third-party GenAI API (currently OpenAI)
- Requires OpenAI API key with access to both GPT and DALL-E models

## License

This is a proof-of-concept project for demonstration purposes.

