-- KelanaAI's own RAG: source documents and their embedded chunks.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id        SERIAL PRIMARY KEY,
    file_name TEXT NOT NULL UNIQUE,
    title     TEXT NOT NULL,
    region    TEXT NOT NULL,
    audience  TEXT NOT NULL,
    status    TEXT NOT NULL DEFAULT 'berlaku'
);

-- shortcut: no vector index, an exact scan is fine for a few thousand chunks; add HNSW past ~50k.
CREATE TABLE IF NOT EXISTS document_chunks (
    id              SERIAL PRIMARY KEY,
    document_id     INTEGER NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    page            INTEGER NOT NULL,
    content         TEXT NOT NULL,
    embedding       vector(1024) NOT NULL,
    embedding_model TEXT NOT NULL,
    tsv             tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED
);

CREATE INDEX IF NOT EXISTS document_chunks_tsv ON document_chunks USING gin (tsv);
