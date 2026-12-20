
import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import GEMINI_MODEL
from app.services.gemini_client import (
    GeminiConfigurationError,
    get_gemini_client,
)

router = APIRouter(prefix="/api", tags=["AI Chat"])
logger = logging.getLogger(__name__)

class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(strict=True, min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def require_non_blank_message(cls, message: str) -> str:
        message = message.strip()
        if not message:
            raise ValueError("Message cannot be empty.")
        return message

@router.post("/chat")
def chat_with_ai(request: ChatRequest):
    try:
        response = get_gemini_client().models.generate_content(
            model=GEMINI_MODEL,
            contents=request.message
        )

        if not response.text:
            raise RuntimeError("AI service returned an empty response.")

        return {
            "success": True,
            "reply": response.text
        }

    except GeminiConfigurationError as error:
        logger.error("Gemini client is unavailable (%s)", type(error).__name__)
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured."
        ) from error
    except Exception as error:
        logger.error("Gemini chat request failed (%s)", type(error).__name__)
        raise HTTPException(
            status_code=502,
            detail="AI service request failed. Check API configuration."
        ) from error
