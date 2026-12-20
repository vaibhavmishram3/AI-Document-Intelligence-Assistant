
from io import BytesIO

from pypdf import PdfReader

MAX_PDF_SIZE = 10 * 1024 * 1024
MAX_PDF_PAGES = 500


def extract_text_from_pdf(file_content: bytes) -> dict:
    if not file_content or not file_content.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file.")

    try:
        pdf = PdfReader(BytesIO(file_content))
    except Exception as error:
        raise ValueError("Invalid or corrupted PDF file.") from error

    if pdf.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported.")

    try:
        pdf_pages = pdf.pages
        total_pages = len(pdf_pages)
    except Exception as error:
        raise ValueError("Invalid or corrupted PDF file.") from error

    if total_pages > MAX_PDF_PAGES:
        raise ValueError(
            f"PDF must not exceed {MAX_PDF_PAGES} pages."
        )

    pages = []
    extracted_parts = []

    try:
        for page_number, page in enumerate(pdf_pages, start=1):
            page_text = page.extract_text()

            if page_text and page_text.strip():
                cleaned_text = page_text.strip()
                pages.append({
                    "page": page_number,
                    "text": cleaned_text
                })
                extracted_parts.append(
                    f"[PAGE {page_number}]\n{cleaned_text}"
                )
    except Exception as error:
        raise ValueError("Could not read the PDF contents.") from error

    if not extracted_parts:
        raise ValueError("No readable text found in PDF.")

    extracted_text = "\n\n".join(extracted_parts)

    return {
        "pages": pages,
        "extracted_text": extracted_text,
        "total_pages": total_pages,
        "total_characters": len(extracted_text)
    }
