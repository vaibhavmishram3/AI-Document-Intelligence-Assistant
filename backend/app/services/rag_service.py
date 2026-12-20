
import os

import chromadb

from app.services.embedding_service import generate_embeddings
from app.services.gemini_client import get_gemini_client
from app.services.vector_store import store_chunks

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSION = 768

# Persistent ChromaDB storage
BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )
)

CHROMA_PATH = os.path.join(BASE_DIR, "data", "chroma_db")

chroma_client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

collection = chroma_client.get_or_create_collection(
    name="pdf_documents",
    metadata={"hnsw:space": "cosine"}
)


# Generate Gemini embedding
def generate_embedding(text, task_type):

    response = get_gemini_client().models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
        config={
            "task_type": task_type,
            "output_dimensionality": EMBEDDING_DIMENSION
        }
    )

    return response.embeddings[0].values


# Split document into chunks
def split_text_with_pages(text, chunk_size=1000, overlap=150, default_page=1):
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    chunks = []
    current_page = default_page

    if "[PAGE " not in text:
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append({
                    "text": chunk,
                    "page": current_page
                })
            start += chunk_size - overlap
        return chunks

    for page_content in text.split("[PAGE "):
        if not page_content.strip():
            continue

        page_number_text, separator, page_text = page_content.partition("]")

        if not separator:
            continue

        try:
            current_page = int(page_number_text.strip())
        except ValueError:
            continue

        start = 0

        while start < len(page_text):
            end = start + chunk_size
            chunk = page_text[start:end].strip()

            if chunk:
                chunks.append({
                    "text": chunk,
                    "page": current_page
                })

            start += chunk_size - overlap

    return chunks


def process_pdf_pages(pages, filename):
    chunks = []

    for page in pages:
        chunks.extend(
            split_text_with_pages(
                page["text"],
                default_page=page["page"]
            )
        )

    if not chunks:
        raise ValueError("No readable text chunks found.")

    embeddings = []

    for start in range(0, len(chunks), 20):
        batch = chunks[start:start + 20]
        embeddings.extend(
            generate_embeddings([chunk["text"] for chunk in batch])
        )

    stored_count = store_chunks(chunks, embeddings, filename)

    return {
        "total_chunks": len(chunks),
        "stored_chunks": stored_count
    }


# Store PDF chunks in ChromaDB

def index_document(session_id, document_text, document_id=None, filename=None):
    import uuid

    if document_id is None:
        document_id = str(uuid.uuid4())

    chunks = split_text_with_pages(document_text)

    if not chunks:
        raise ValueError("No readable text to index.")

    ids = []
    embeddings = []
    metadatas = []
    documents = []

    for index, chunk in enumerate(chunks):
        embedding = generate_embedding(
            chunk["text"],
            "RETRIEVAL_DOCUMENT"
        )

        ids.append(f"{document_id}_{index}")
        documents.append(chunk["text"])
        embeddings.append(embedding)

        metadata = {
            "session_id": session_id,
            "document_id": document_id,
            "chunk_index": index,
            "page": chunk["page"]
        }
        if filename:
            metadata["filename"] = filename
        metadatas.append(metadata)

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)



# Search relevant document chunks

def retrieve_relevant_chunks(session_id, question, top_k=5):
    query_embedding = generate_embedding(
        question,
        "RETRIEVAL_QUERY"
    )

    def query_chunks(document_id=None, result_count=top_k):
        where = {"session_id": session_id}
        if document_id:
            where = {
                "$and": [
                    {"session_id": session_id},
                    {"document_id": document_id}
                ]
            }

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=result_count,
            where=where
        )
        documents = results.get("documents", [[]])
        metadatas = results.get("metadatas", [[]])

        if not documents or not documents[0]:
            return []

        retrieved = []
        for doc, metadata in zip(documents[0], metadatas[0]):
            retrieved.append({
                "text": doc,
                "page": metadata.get("page", "Unknown"),
                "document_id": metadata.get("document_id"),
                "filename": metadata.get("filename")
            })
        return retrieved

    retrieved = query_chunks()
    retrieved_document_ids = {
        chunk["document_id"]
        for chunk in retrieved
        if chunk["document_id"]
    }

    for document_id in get_session_document_vector_ids(session_id):
        if document_id in retrieved_document_ids:
            continue

        document_chunks = query_chunks(document_id, result_count=1)
        if document_chunks:
            retrieved.extend(document_chunks)
            retrieved_document_ids.add(document_id)

    return retrieved


# Delete document vectors
def get_session_document_vector_ids(session_id):
    results = collection.get(
        where={"session_id": session_id},
        include=["metadatas"]
    )

    return sorted({
        metadata["document_id"]
        for metadata in results.get("metadatas", [])
        if metadata and metadata.get("document_id")
    })


def delete_document_vectors(session_id, document_id=None):
    where = {"session_id": session_id}
    if document_id:
        where = {
            "$and": [
                {"session_id": session_id},
                {"document_id": document_id}
            ]
        }

    collection.delete(where=where)
