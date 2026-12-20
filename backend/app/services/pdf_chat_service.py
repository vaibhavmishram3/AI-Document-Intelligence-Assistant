
from app.core.config import GEMINI_MODEL
from app.services.gemini_client import get_gemini_client


def ask_pdf_question(document_text: str, question: str) -> str:

    if not document_text.strip():
        raise ValueError("PDF document is empty.")

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    prompt = f"""
    You are an intelligent PDF document assistant.

    Answer the user's question using ONLY the
    information available in the provided documents.

    Instructions:
    1. Give accurate and clear answers.
    2. Use simple English.
    3. Use bullet points when appropriate.
    4. Do not invent information.
    5. If the answer is not available in the PDFs,
       clearly say that the information is not found
       in the provided documents.
    6. Use the document name and page label to distinguish sources.

    DOCUMENTS:
    {document_text[:30000]}

    USER QUESTION:
    {question}

    ANSWER:
    """

    response = get_gemini_client().models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    return response.text
