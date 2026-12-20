
import logging
from html import escape
from uuid import UUID

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from app.services.rag_service import (
    delete_document_vectors,
    get_session_document_vector_ids,
    index_document,
)
from app.services.pdf_chat_service import ask_pdf_question
from app.services.rag_service import retrieve_relevant_chunks
from app.services.chat_history import (
    init_db,
    create_session,
    save_messages,
    get_all_sessions,
    get_session,
    get_session_messages,
    delete_session,
    create_document,
    delete_document,
    ensure_primary_document,
    get_document,
    get_session_documents,
    update_session_title,
)
from app.services.title_service import generate_chat_title
from app.services.document_storage import (
    delete_document_pdf,
    delete_session_pdfs,
    get_document_pdf_path,
    save_document_pdf,
)
from app.core.upload_validation import read_validated_pdf

router = APIRouter(prefix="/api", tags=["Chat History"])

# Initialize database
init_db()

logger = logging.getLogger(__name__)


def _ensure_session_documents(session_id):
    documents = get_session_documents(session_id)
    if any(document["is_primary"] for document in documents):
        return documents

    known_ids = {document["id"] for document in documents}
    legacy_primary_id = next(
        (
            document_id
            for document_id in get_session_document_vector_ids(session_id)
            if document_id not in known_ids
        ),
        None
    )
    ensure_primary_document(session_id, legacy_primary_id)

    return get_session_documents(session_id)


@router.post("/sessions")
async def upload_pdf(file: UploadFile = File(...)):
    try:
        filename, file_content, result = await read_validated_pdf(file)
        document_text = result["extracted_text"]

        title = generate_chat_title(document_text, "document")
        session = create_session(
            filename,
            document_text,
            title=title,
            title_source="document"
        )
        try:
            save_document_pdf(
                session["id"],
                session["document_id"],
                file_content
            )
        except Exception:
            delete_session(session["id"])
            delete_session_pdfs(session["id"])
            raise

        chunk_count = index_document(
            session["id"],
            document_text,
            session["document_id"],
            filename=filename
        )

        return {
            "success": True,
            "message": "PDF uploaded successfully.",
            "session": session,
            "chunks_created": chunk_count
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.error(
            "PDF session upload failed (%s)",
            type(error).__name__
        )
        raise HTTPException(
            status_code=500,
            detail="PDF upload could not be processed."
        ) from error

    finally:
        await file.close()


@router.get("/sessions")
async def list_sessions():

    return {
        "success": True,
        "sessions": get_all_sessions()
    }


@router.get("/sessions/{session_id}/messages")
async def read_messages(session_id: UUID):
    session_id = str(session_id)

    session = get_session(session_id)

    if not session:
        raise HTTPException(404, "Chat session not found.")

    return {
        "success": True,
        "messages": get_session_messages(session_id)
    }


@router.get("/sessions/{session_id}/documents")
async def list_session_documents(session_id: UUID):
    session_id = str(session_id)

    if not get_session(session_id):
        raise HTTPException(404, "Chat session not found.")

    return {
        "success": True,
        "documents": _ensure_session_documents(session_id)
    }


@router.get("/sessions/{session_id}/documents/{document_id}/preview")
async def preview_session_document(session_id: UUID, document_id: UUID):
    session_id = str(session_id)
    document_id = str(document_id)

    if not get_session(session_id):
        raise HTTPException(404, "Chat session not found.")

    document = get_document(session_id, document_id)
    if not document:
        raise HTTPException(404, "PDF not found in this chat.")

    pdf_path = get_document_pdf_path(
        document["session_id"],
        document["id"]
    )
    if not pdf_path.is_file():
        filename = escape(document["filename"])
        document_text = escape(
            document.get("document_text")
            or "No readable text was extracted from this PDF."
        )
        return HTMLResponse(
            content=f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{filename} - text preview</title>
    <style>
      body {{ margin: 0; padding: 24px; background: #f3f4f6; color: #1f2937;
        font: 15px/1.65 system-ui, sans-serif; }}
      main {{ max-width: 900px; margin: 0 auto; padding: 24px;
        border: 1px solid #d1d5db; border-radius: 12px; background: white; }}
      h1 {{ margin: 0 0 12px; font-size: 20px; }}
      .notice {{ margin: 0 0 20px; padding: 12px; border-radius: 8px;
        background: #eff6ff; color: #1e40af; }}
      pre {{ margin: 0; white-space: pre-wrap; overflow-wrap: anywhere;
        font: inherit; }}
    </style>
  </head>
  <body>
    <main>
      <h1>{filename}</h1>
      <p class="notice">Original PDF preview is unavailable for this older upload.
        Showing the extracted text instead.</p>
      <pre>{document_text}</pre>
    </main>
  </body>
</html>"""
        )

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        headers={"Content-Disposition": "inline"}
    )


@router.delete("/sessions/{session_id}/documents/{document_id}")
async def remove_session_document(session_id: UUID, document_id: UUID):
    session_id = str(session_id)
    document_id = str(document_id)

    if not get_session(session_id):
        raise HTTPException(404, "Chat session not found.")

    document = get_document(session_id, document_id)
    if not document:
        raise HTTPException(404, "PDF not found in this chat.")

    try:
        delete_document_vectors(session_id, document_id)
        deleted_document = delete_document(session_id, document_id)

        if not deleted_document:
            raise HTTPException(404, "PDF not found in this chat.")

        delete_document_pdf(
            deleted_document["session_id"],
            deleted_document["id"]
        )

        return {
            "success": True,
            "deleted_document": {
                "id": deleted_document["id"],
                "filename": deleted_document["filename"]
            },
            "documents": get_session_documents(session_id)
        }
    except HTTPException:
        raise
    except Exception as error:
        logger.error(
            "PDF and vector deletion failed (%s)",
            type(error).__name__
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to delete the PDF and its stored vectors."
        ) from error


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: UUID,
    question: str = Form(..., min_length=1, max_length=4000)
):
    session_id = str(session_id)
    question = question.strip()

    if not question.strip():
        raise HTTPException(400, "Question cannot be empty.")

    session = get_session(session_id)

    if not session:
        raise HTTPException(404, "Chat session not found.")

    try:
        documents = _ensure_session_documents(session_id)
        document_names = {
            document["id"]: document["filename"]
            for document in documents
        }

        # Retrieve relevant PDF information
        relevant_chunks = retrieve_relevant_chunks(
            session_id,
            question,
            top_k=5
        )

        if not relevant_chunks:
            raise HTTPException(
                status_code=404,
                detail="No relevant information found in this document."
            )

        context = "\n\n".join(
            (
                f"[DOCUMENT: {chunk.get('filename') or document_names.get(chunk.get('document_id'), 'PDF')} "
                f"| PAGE {chunk['page']}]\n{chunk['text']}"
            )
            for chunk in relevant_chunks
        )

        answer = ask_pdf_question(
            context,
            question
        )

        source_pages = sorted(
    set(chunk["page"] for chunk in relevant_chunks),
    key=lambda page: int(page) if str(page).isdigit() else 0
)

        save_messages(
            session_id,
            question,
            answer
        )

        title_warning = None
        title = session["title"]
        if session.get("title_source") != "conversation":
            try:
                title = generate_chat_title(
                    f"Question: {question}\nAnswer: {answer}",
                    "conversation"
                )
                update_session_title(session_id, title, "conversation")
            except Exception as error:
                logger.error(
                    "Conversation title generation failed (%s)",
                    type(error).__name__
                )
                title_warning = (
                    "The answer was saved, but the chat title could not "
                    "be updated."
                )

        return {
            "success": True,
            "question": question,
            "answer": answer,
            "sources": source_pages,
            "title": title,
            "title_warning": title_warning
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.error(
            "Message processing failed for session %s (%s)",
            session_id,
            type(error).__name__
        )
        raise HTTPException(
            500,
            "Unable to process the message."
        ) from error


@router.delete("/sessions/{session_id}")
async def remove_session(session_id: UUID):
    session_id = str(session_id)

    session = get_session(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Chat session not found."
        )

    try:
        delete_document_vectors(session_id)

        deleted = delete_session(session_id)

        if not deleted:
            raise HTTPException(404, "Chat session not found.")

        delete_session_pdfs(session_id)

        return {
            "success": deleted,
            "message": "Chat and document vectors deleted successfully."
        }

    except Exception as error:
        logger.error(
            "Session deletion failed for session %s (%s)",
            session_id,
            type(error).__name__
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to delete the chat session."
        ) from error


@router.post("/sessions/{session_id}/documents")
async def upload_multiple_pdfs(
    session_id: UUID,
    files: list[UploadFile] = File(...)
):
    session_id = str(session_id)
    session = get_session(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail=(
                "Chat session not found. Create a session with "
                "POST /api/sessions and use the returned session.id."
            )
        )

    _ensure_session_documents(session_id)

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one PDF."
        )

    if len(files) > 5:
        for file in files:
            await file.close()
        raise HTTPException(
            status_code=400,
            detail="Maximum 5 PDFs allowed at once."
        )

    uploaded_documents = []

    try:
        for file in files:
            filename = "PDF"
            try:
                filename, content, result = await read_validated_pdf(file)
                document_text = result["extracted_text"]
                document = create_document(
                    session_id,
                    filename,
                    document_text
                )
                try:
                    save_document_pdf(
                        session_id,
                        document["id"],
                        content
                    )
                except Exception:
                    delete_document_pdf(session_id, document["id"])
                    delete_document(session_id, document["id"])
                    raise

                index_document(
                    session_id,
                    document_text,
                    document["id"],
                    filename=filename
                )

                uploaded_documents.append(document)

            except HTTPException:
                raise

            except Exception as error:
                logger.error(
                    "PDF document processing failed (%s)",
                    type(error).__name__
                )
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to process {filename}."
                ) from error
    finally:
        for file in files:
            await file.close()

    return {
        "message": "Documents uploaded successfully.",
        "documents": uploaded_documents
    }
