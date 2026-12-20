import shutil
from pathlib import Path
from uuid import UUID


PDF_STORAGE_DIR = Path(__file__).resolve().parents[2] / "data" / "pdfs"


def _session_directory(session_id):
    return PDF_STORAGE_DIR / str(UUID(session_id))


def _pdf_path(session_id, document_id):
    return _session_directory(session_id) / f"{UUID(document_id)}.pdf"


def save_document_pdf(session_id, document_id, content):
    pdf_path = _pdf_path(session_id, document_id)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.write_bytes(content)
    return pdf_path


def get_document_pdf_path(session_id, document_id):
    return _pdf_path(session_id, document_id)


def delete_document_pdf(session_id, document_id):
    pdf_path = _pdf_path(session_id, document_id)
    try:
        pdf_path.unlink()
    except FileNotFoundError:
        pass


def delete_session_pdfs(session_id):
    session_directory = _session_directory(session_id)
    if session_directory.exists():
        shutil.rmtree(session_directory)
