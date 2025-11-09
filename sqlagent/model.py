"""
Model wrapper for LLM integration
"""

import os
import time
from functools import wraps

try:
    import google.generativeai as genai
except ImportError:
    genai = None
    print("Warning: google-generativeai not installed")


def retry_with_exponential_backoff(max_retries=3, base_delay=1):
    """
    Decorator for retry logic with exponential backoff
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Base delay in seconds (doubles each retry)
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        # Last attempt failed, raise the error
                        raise RuntimeError(f"Failed after {max_retries} attempts: {e}")
                    
                    # Calculate exponential backoff delay
                    delay = base_delay * (2 ** attempt)
                    print(f"⚠️  API call failed (attempt {attempt + 1}/{max_retries}): {str(e)[:100]}")
                    print(f"   Retrying in {delay}s...")
                    time.sleep(delay)
            return None
        return wrapper
    return decorator


class GeminiModel:
    """Wrapper for Google Gemini API"""
    
    def __init__(self, api_key: str = None, model_name: str = "gemini-2.5-flash"):
        """
        Initialize Gemini model
        
        Args:
            api_key: Gemini API key (or set GEMINI_API_KEY env var)
            model_name: Model name to use (default: gemini-2.5-flash)
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("API key required. Set GEMINI_API_KEY or pass api_key parameter")
        
        if not genai:
            raise ImportError("Please install: pip install google-generativeai")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(model_name)
    
    @retry_with_exponential_backoff(max_retries=3, base_delay=1)
    def generate(self, prompt: str) -> str:
        """
        Generate response from the model with retry logic
        
        Args:
            prompt: Input prompt
            
        Returns:
            Generated text response
        """
        response = self.model.generate_content(prompt)
        return response.text
