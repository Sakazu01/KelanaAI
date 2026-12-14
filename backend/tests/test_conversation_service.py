"""Tests for conversation_service pure helpers - no DB, no Bedrock, no KB."""

import unittest

from services import conversation_service as cs
from services.grounding import distinct_sources


class DistinctSources(unittest.TestCase):
    def test_dedupes_preserving_order(self):
        passages = [{"source": "b"}, {"source": "a"}, {"source": "b"}, {"source": "a"}]
        self.assertEqual(distinct_sources(passages), ["b", "a"])

    def test_empty(self):
        self.assertEqual(distinct_sources([]), [])

    def test_skips_missing_or_falsy_source(self):
        passages = [{"score": 1}, {"source": None}, {"source": ""}, {"source": "x"}]
        self.assertEqual(distinct_sources(passages), ["x"])


class SystemPrompt(unittest.TestCase):
    def test_contract_markers_present(self):
        prompt = cs.system_prompt(["Plan 2 days in Bali"])
        for marker in ("```trip", "destination", "days", "budget", "travel_style", "travel_month", "<dokumen>"):
            self.assertIn(marker, prompt)

    def test_planning_rules_only_once_a_trip_is_mentioned(self):
        self.assertNotIn("```trip", cs.system_prompt(["How long can I stay visa free?"]))
        self.assertIn("```trip", cs.system_prompt(["rencana ke Bromo", "3"]))


class TripBlock(unittest.TestCase):
    BLOCK = '```trip\n{"destination": "Kyoto", "days": 2}\n```'

    def test_repeated_block_uses_the_last_and_strips_all(self):
        # real Nova Lite output repeats the block above and below the plan
        fields, text = cs.parse_trip_block(f"{self.BLOCK}\n\n## Day 1\n\n{self.BLOCK}")
        self.assertEqual(fields, {"destination": "Kyoto", "days": 2})
        self.assertEqual(text, "## Day 1")

    def test_block_must_end_the_message(self):
        content = f"{self.BLOCK}\n\nmore text"
        self.assertEqual(cs.parse_trip_block(content), (None, content))


if __name__ == "__main__":
    unittest.main()
