from fastapi import HTTPException, UploadFile

from app.services.pdf_service import MAX_PDF_SIZE, extract_text_from_pdf


async def read_validated_pdf(file: UploadFile):
    raw_filename = file.filename or ""
    filename = raw_filename.replace("\\", "/").rsplit("/", 1)[-1].strip()

    if not filename or len(filename) > 255 or not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    uploaded_size = getattr(file, "size", None)
    if uploaded_size is not None and uploaded_size > MAX_PDF_SIZE:
        raise HTTPException(
            status_code=413,
            detail="PDF size must not exceed 10 MB."
        )

    content = await file.read(MAX_PDF_SIZE + 1)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")

    if len(content) > MAX_PDF_SIZE:
        raise HTTPException(
            status_code=413,
            detail="PDF size must not exceed 10 MB."
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file.")

    try:
        pdf_result = extract_text_from_pdf(content)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    return filename, content, pdf_result
