
import logging

from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.summarizer import generate_summary
from app.core.upload_validation import read_validated_pdf

router = APIRouter(prefix="/api", tags=["Summary"])
logger = logging.getLogger(__name__)


@router.post("/summarize")
async def summarize_pdf(file: UploadFile = File(...)):
    try:
        filename, _, result = await read_validated_pdf(file)
        text = result["extracted_text"]
        summary = generate_summary(text)

        return {
            "success": True,
            "filename": filename,
            "summary": summary
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.error(
            "PDF summary generation failed (%s)",
            type(error).__name__
        )
        raise HTTPException(
            status_code=502,
            detail="PDF summary generation failed."
        ) from error
    finally:
        await file.close()
