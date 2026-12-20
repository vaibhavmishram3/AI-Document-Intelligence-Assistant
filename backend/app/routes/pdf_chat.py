
import logging

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.services.pdf_chat_service import ask_pdf_question
from app.core.upload_validation import read_validated_pdf

router = APIRouter(prefix="/api", tags=["PDF Chat"])
logger = logging.getLogger(__name__)


@router.post("/chat-with-pdf")
async def chat_with_pdf(
    file: UploadFile = File(...),
    question: str = Form(..., min_length=1, max_length=4000)
):
    question = question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        filename, _, result = await read_validated_pdf(file)
        document_text = result["extracted_text"]

        answer = ask_pdf_question(
            document_text,
            question
        )

        return {
            "success": True,
            "filename": filename,
            "question": question,
            "answer": answer
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.error(
            "PDF chat request failed (%s)",
            type(error).__name__
        )
        raise HTTPException(
            status_code=502,
            detail="PDF question could not be answered."
        ) from error

    finally:
        await file.close()
