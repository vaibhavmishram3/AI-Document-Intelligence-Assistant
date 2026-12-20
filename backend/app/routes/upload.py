import logging

from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.rag_service import process_pdf_pages
from app.core.upload_validation import read_validated_pdf

router = APIRouter(prefix="/api", tags=["PDF Upload"])
logger = logging.getLogger(__name__)

@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    try:
        filename, _, result = await read_validated_pdf(file)

        vector_result = process_pdf_pages(
            result["pages"],
            filename
        )

        return {
            "success": True,
            "filename": filename,
            "total_pages": result["total_pages"],
            "total_characters": result["total_characters"],
            "total_chunks": vector_result["total_chunks"],
            "stored_chunks": vector_result["stored_chunks"],
            "preview": result["extracted_text"][:1000],
            "message": "PDF uploaded and processed successfully."
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.error(
            "PDF indexing failed (%s)",
            type(error).__name__
        )
        raise HTTPException(
            status_code=500,
            detail="PDF processing failed."
        ) from error

    finally:
        await file.close()
