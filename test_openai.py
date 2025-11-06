"""
Test script to verify OpenAI API connection using official OpenAI examples.
This will help diagnose why content is empty.
"""
import os
import sys
from dotenv import load_dotenv
from openai import OpenAI
import logging

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_openai_basic():
    """Basic OpenAI API test following official documentation."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not found in environment variables")
        return
    
    print(f"Using API key: {api_key[:10]}...{api_key[-4:]}")
    
    client = OpenAI(api_key=api_key)
    
    # Test with different models
    models_to_test = [
        "gpt-4o",
        "gpt-4-turbo",
        "gpt-4",
        "gpt-5",  # This might not exist
    ]
    
    for model in models_to_test:
        print(f"\n{'='*60}")
        print(f"Testing model: {model}")
        print(f"{'='*60}")
        
        try:
            # Simple test following OpenAI's official example
            # GPT-5 requires max_completion_tokens and does NOT accept max_tokens at all
            # GPT-4o and newer use max_completion_tokens
            # Older models use max_tokens
            api_params = {
                "model": model,
                "messages": [
                    {"role": "user", "content": "Say 'Hello, World!' and nothing else."}
                ]
            }
            
            if "gpt-5" in model.lower():
                # GPT-5 ONLY uses max_completion_tokens, no max_tokens parameter at all
                api_params["max_completion_tokens"] = 50
            elif "gpt-4o" in model.lower() or "gpt-4-turbo" in model.lower():
                # GPT-4o uses max_completion_tokens
                api_params["max_completion_tokens"] = 50
            else:
                # Older models use max_tokens
                api_params["max_tokens"] = 50
            
            response = client.chat.completions.create(**api_params)
            
            print(f"Response type: {type(response)}")
            print(f"Response ID: {getattr(response, 'id', 'N/A')}")
            print(f"Model used: {getattr(response, 'model', 'N/A')}")
            print(f"Choices count: {len(response.choices)}")
            
            if response.choices:
                choice = response.choices[0]
                print(f"Finish reason: {getattr(choice, 'finish_reason', 'N/A')}")
                
                message = choice.message
                print(f"Message role: {getattr(message, 'role', 'N/A')}")
                print(f"Message content type: {type(message.content)}")
                print(f"Message content: {repr(message.content)}")
                
                if message.content:
                    print(f"✓ SUCCESS: Content length = {len(message.content)}")
                    print(f"Content preview: {message.content[:100]}")
                else:
                    print(f"✗ FAILED: Content is empty or None")
                    print(f"Full message object: {message}")
                    print(f"Message attributes: {dir(message)}")
            else:
                print("✗ FAILED: No choices in response")
                
        except Exception as e:
            print(f"✗ ERROR: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()

def test_openai_official_example():
    """Test using OpenAI's official example from their documentation."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not found")
        return
    
    client = OpenAI(api_key=api_key)
    
    print("\n" + "="*60)
    print("Testing with OpenAI Official Example Pattern")
    print("="*60)
    
    try:
        # This is the most basic pattern from OpenAI docs
        completion = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Write a haiku about coding."}
            ]
        )
        
        print(f"Response received successfully!")
        print(f"Model: {completion.model}")
        print(f"ID: {completion.id}")
        
        if completion.choices and len(completion.choices) > 0:
            message = completion.choices[0].message
            print(f"Content: {message.content}")
            print(f"Role: {message.role}")
            print(f"Finish reason: {completion.choices[0].finish_reason}")
        else:
            print("No choices in response!")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

def list_available_models():
    """List available models in your OpenAI account."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not found")
        return
    
    client = OpenAI(api_key=api_key)
    
    print("\n" + "="*60)
    print("Listing Available Models")
    print("="*60)
    
    try:
        models = client.models.list()
        print(f"Found {len(models.data)} models:")
        
        # Filter for chat models
        chat_models = [m for m in models.data if 'gpt' in m.id.lower()]
        
        for model in sorted(chat_models, key=lambda x: x.id):
            print(f"  - {model.id} (created: {getattr(model, 'created', 'N/A')})")
            
        # Check specifically for gpt-5
        gpt5_models = [m for m in chat_models if 'gpt-5' in m.id.lower() or 'o3' in m.id.lower()]
        if gpt5_models:
            print(f"\nGPT-5 related models found:")
            for model in gpt5_models:
                print(f"  - {model.id}")
        else:
            print(f"\n⚠ No GPT-5 models found in your account")
            print(f"   Available GPT models: {', '.join([m.id for m in chat_models[:5]])}...")
            
    except Exception as e:
        print(f"Error listing models: {e}")
        print("Note: Model listing may require specific permissions")

if __name__ == "__main__":
    print("OpenAI API Test Script")
    print("="*60)
    
    # Test 1: List available models
    list_available_models()
    
    # Test 2: Official example
    test_openai_official_example()
    
    # Test 3: Test different models
    test_openai_basic()
    
    print("\n" + "="*60)
    print("Test Complete")
    print("="*60)

