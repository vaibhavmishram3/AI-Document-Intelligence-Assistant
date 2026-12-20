
from app.core.config import GEMINI_MODEL
from app.services.gemini_client import get_gemini_client


def generate_summary(document_text: str) -> str:

    if not document_text.strip():
        raise ValueError("Document text is empty.")

    prompt = f"""
    You are an expert document analysis assistant.

    Analyze the following document and generate a
    clear and structured summary.

    Include:
    1. Document Overview
    2. Main Topics
    3. Important Points
    4. Key Findings
    5. Final Conclusion

    Use simple English and bullet points.

    Document:
    {document_text[:30000]}
    """

    response = get_gemini_client().models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    return response.text
