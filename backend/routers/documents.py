"""The stored copies of the source PDFs, so a citation can open at its page."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from services.grounding import pdf_path

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.get("/{name}")
def open_document(name: str):
    """Public on purpose: these are published government documents, opened in a new tab."""
    path = pdf_path(name)
    if path is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return FileResponse(path, media_type="application/pdf", content_disposition_type="inline", filename=name)
