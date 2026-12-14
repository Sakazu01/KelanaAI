"""
ingest.py - read data/documents, chunk, embed and store. Safe to run again.

    python -m scripts.ingest            # every document listed in sources.json
    python -m scripts.ingest 70_Bali.md # only these
"""

import json
import pathlib
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from pypdf import PdfReader
from sqlalchemy import text

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from database import engine  # noqa: E402
from scripts.patiently import patiently  # noqa: E402
from services.rag_service import EMBEDDING_MODEL_ID, embed  # noqa: E402

DOCUMENTS = pathlib.Path(__file__).resolve().parents[1] / "data" / "documents"
SIZE, OVERLAP = 1000, 150


def chunk(page: str) -> list[str]:
    """~SIZE characters each, cut at a paragraph or sentence end where there is one."""
    page = re.sub(r"[ \t]+", " ", page.replace("\x00", "")).strip()
    chunks, start = [], 0
    while start < len(page):
        end = start + SIZE
        if end < len(page):
            for mark in ("\n\n", ". ", "\n", " "):
                cut = page.rfind(mark, start + SIZE // 2, end)
                if cut != -1:
                    end = cut + len(mark)
                    break
        chunks.append(page[start:end].strip())
        if end >= len(page):
            break
        start = end - OVERLAP
    return [c for c in chunks if len(c) > 50]  # page numbers and stray headers


def pages(path: pathlib.Path) -> list[str]:
    if path.suffix == ".md":
        return [path.read_text(encoding="utf-8")]
    return [p.extract_text() or "" for p in PdfReader(path).pages]


def ingest(path: pathlib.Path, meta: dict) -> int:
    parts = [(number, part) for number, page in enumerate(pages(path), 1) for part in chunk(page)]
    with ThreadPoolExecutor(4) as pool:  # one Titan call takes ~2 s; more workers only get throttled
        vectors = pool.map(lambda t: patiently(lambda: embed(t)), (f"{meta['title']}\n{part}" for _, part in parts))
        rows = [{"page": n, "content": part, "vec": vec} for (n, part), vec in zip(parts, vectors)]
    # One transaction: a failure keeps the previous version of the document.
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM documents WHERE file_name = :f"), {"f": path.name})
        document_id = conn.execute(
            text("INSERT INTO documents (file_name, title, region, audience) "
                 "VALUES (:f, :title, :region, :audience) RETURNING id"),
            {"f": path.name, **{k: meta[k] for k in ("title", "region", "audience")}},
        ).scalar_one()
        if rows:
            conn.execute(
                text("INSERT INTO document_chunks (document_id, page, content, embedding, embedding_model) "
                     "VALUES (:doc, :page, :content, CAST(:vec AS vector), :model)"),
                [{"doc": document_id, "model": EMBEDDING_MODEL_ID, **r} for r in rows],
            )
    return len(rows)


if __name__ == "__main__":
    assert [len(c) for c in chunk("kata " * 500)][0] <= SIZE and chunk("") == []
    sources = json.loads((DOCUMENTS / "sources.json").read_text(encoding="utf-8"))
    for name in sys.argv[1:] or sources:
        count = ingest(DOCUMENTS / name, sources[name])
        print(f"{name}: {count} potongan" + ("  <-- tidak ada teks (scan?)" if not count else ""), flush=True)
