
from google.genai import types

from app.services.gemini_client import get_gemini_client

EMBEDDING_MODEL = "gemini-embedding-001"


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    response = get_gemini_client().models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=768
        )
    )

    return [
        embedding.values
        for embedding in response.embeddings
    ]
