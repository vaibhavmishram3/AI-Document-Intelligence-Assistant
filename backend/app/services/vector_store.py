
from pathlib import Path
import uuid

import chromadb

BASE_DIR = Path(__file__).resolve().parents[2]
CHROMA_PATH = BASE_DIR / "chroma_db"

client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name="document_assistant",
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(
    chunks: list[dict],
    embeddings: list[list[float]],
    filename: str
):
    if not chunks:
        raise ValueError("No text chunks to store.")

    ids = [str(uuid.uuid4()) for _ in chunks]

    collection.add(
        ids=ids,
        documents=[chunk["text"] for chunk in chunks],
        embeddings=embeddings,
        metadatas=[
            {
                "filename": filename,
                "page": chunk["page"]
            }
            for chunk in chunks
        ]
    )

    return len(ids)
