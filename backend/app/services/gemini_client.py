from functools import lru_cache

from google import genai

from app.core.config import GEMINI_API_KEY


class GeminiConfigurationError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def get_gemini_client():
    if not GEMINI_API_KEY:
        raise GeminiConfigurationError("Gemini API key is not configured.")

    return genai.Client(api_key=GEMINI_API_KEY)
