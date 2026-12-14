"""
rag_service.py - retrieval over KelanaAI's own documents (pgvector in Neon).

Hybrid search: the nearest chunks by meaning (Titan embeddings) and the best keyword
matches, merged by reciprocal rank. A chunk below MIN_SIMILARITY is dropped, so an
off-topic question gets no documents at all.

If Titan is unavailable (the account's quota is small), keyword matches alone are used.
"""

import json
import logging
import os
import re
from functools import lru_cache

from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from sqlalchemy import text

from database import engine
from services.bedrock_service import get_bedrock_client

EMBEDDING_MODEL_ID = os.getenv("EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v2:0")
NUM_RESULTS = 8  # 5 missed the passenger limits that sit next to the crew limits
MIN_SIMILARITY = 0.2
logger = logging.getLogger(__name__)

_SEARCH = text("""
WITH live AS (
    SELECT c.id, c.content, c.tsv, c.page, d.file_name, 1 - (c.embedding <=> CAST(:vec AS vector)) AS similarity
    FROM document_chunks c JOIN documents d ON d.id = c.document_id
    WHERE d.status = 'berlaku' AND c.embedding_model = :model
),
by_meaning AS (
    SELECT id, row_number() OVER (ORDER BY similarity DESC) AS rank
    FROM live ORDER BY similarity DESC LIMIT 20
),
by_words AS (
    SELECT id, row_number() OVER (ORDER BY ts_rank_cd(tsv, q, 1) DESC) AS rank
    FROM live, to_tsquery('simple', :words) AS q
    WHERE tsv @@ q ORDER BY rank LIMIT 20
)
SELECT live.content, live.file_name, live.page, live.similarity
FROM live
LEFT JOIN by_meaning m USING (id)
LEFT JOIN by_words w USING (id)
WHERE (m.id IS NOT NULL OR w.id IS NOT NULL) AND live.similarity >= :min_similarity
ORDER BY COALESCE(1.0 / (60 + m.rank), 0) + COALESCE(1.0 / (60 + w.rank), 0) DESC, live.similarity DESC
LIMIT :n
""")

_KEYWORDS_ONLY = text("""
SELECT c.content, d.file_name, c.page, 0 AS similarity
FROM document_chunks c JOIN documents d ON d.id = c.document_id, to_tsquery('simple', :words) AS q
WHERE d.status = 'berlaku' AND c.tsv @@ q
ORDER BY ts_rank_cd(c.tsv, q, 1) DESC
LIMIT :n
""")


@lru_cache(maxsize=1)
def _client():
    config = Config(connect_timeout=5, read_timeout=15, retries={"total_max_attempts": 3})
    return get_bedrock_client(config)


def embed(value: str) -> str:
    """Titan's vector for `value`, as the literal pgvector accepts."""
    response = _client().invoke_model(
        modelId=EMBEDDING_MODEL_ID,
        body=json.dumps({"inputText": value, "dimensions": 1024, "normalize": True}),
    )
    return json.dumps(json.loads(response["body"].read())["embedding"])


def keyword_query(question: str) -> str:
    """Any of the longer words or numbers; short ones ('di', 'the') match everything."""
    words = re.findall(r"[^\W_]+", question.lower())
    return " | ".join(dict.fromkeys(w for w in words if len(w) > 3 or w.isdigit()))


def retrieve_passages(question: str) -> list[dict]:
    """Top matching passages: [{'text': str, 'source': str, 'page': int, 'score': float}]."""
    params = {"words": keyword_query(question), "n": NUM_RESULTS}
    try:
        query = _SEARCH
        params |= {"vec": embed(question), "model": EMBEDDING_MODEL_ID, "min_similarity": MIN_SIMILARITY}
    except (BotoCoreError, ClientError):
        logger.warning("Titan unavailable; searching by keywords only", exc_info=True)
        query = _KEYWORDS_ONLY
    with engine.connect() as conn:
        rows = conn.execute(query, params)
        return [{"text": r.content, "source": r.file_name, "page": r.page, "score": float(r.similarity)} for r in rows]
