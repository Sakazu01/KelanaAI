"""The retriever's own logic. No AWS and no Postgres: both are faked."""

import unittest
from types import SimpleNamespace
from unittest import mock

from botocore.exceptions import ClientError

import tests.test_api  # noqa: F401 - points the app at SQLite before database is imported
from scripts.ingest import SIZE, chunk
from services import rag_service as rag

THROTTLED = ClientError({"Error": {"Code": "ThrottlingException"}}, "InvokeModel")


class Retrieval(unittest.TestCase):
    def test_throttled_embedding_falls_back_to_keywords(self):
        row = SimpleNamespace(page=1, content="Pungutan", file_name="02_Bali.pdf", similarity=0)
        with mock.patch.object(rag, "embed", side_effect=THROTTLED), mock.patch.object(rag, "engine") as engine:
            conn = engine.connect.return_value.__enter__.return_value
            conn.execute.return_value = [row]
            passages = rag.retrieve_passages("pungutan turis")
        self.assertIs(conn.execute.call_args.args[0], rag._KEYWORDS_ONLY)
        self.assertEqual(passages[0]["source"], "02_Bali.pdf")

    def test_keyword_query_keeps_long_words_and_numbers_only(self):
        self.assertEqual(rag.keyword_query("Visa di Bali 30 hari; DROP--"), "visa | bali | 30 | hari | drop")

    def test_chunks_stay_within_size_and_lose_nothing(self):
        words = [f"w{i}" for i in range(600)]
        parts = chunk(" ".join(words))
        self.assertTrue(all(len(p) <= SIZE for p in parts))
        self.assertEqual(set(" ".join(parts).split()) >= set(words), True)


if __name__ == "__main__":
    unittest.main()
