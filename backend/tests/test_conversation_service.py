"""Tests for conversation_service pure helpers - no DB, no Bedrock, no KB."""

import unittest

from services import conversation_service as cs
from services import planner
from services.grounding import distinct_sources, pdf_path, source_details


class DistinctSources(unittest.TestCase):
    def test_dedupes_preserving_order(self):
        passages = [{"source": "b"}, {"source": "a"}, {"source": "b"}, {"source": "a"}]
        self.assertEqual(distinct_sources(passages), ["b", "a"])

    def test_empty(self):
        self.assertEqual(distinct_sources([]), [])

    def test_skips_missing_or_falsy_source(self):
        passages = [{"score": 1}, {"source": None}, {"source": ""}, {"source": "x"}]
        self.assertEqual(distinct_sources(passages), ["x"])


class Citations(unittest.TestCase):
    def test_a_pdf_is_cited_at_the_page_that_holds_the_answer(self):
        passages = [{"source": "14_Bali.pdf", "page": 1, "text": "ketentuan umum"},
                    {"source": "14_Bali.pdf", "page": 4, "text": "pungutan sebesar Rp150.000,00"}]
        self.assertEqual(distinct_sources(passages, "Pungutannya Rp150.000."), ["14_Bali.pdf#4"])

    def test_details_split_the_page_off(self):
        detail = source_details(["14_Bali.pdf#4", "72_Nasional.md"])
        self.assertEqual([(d["file"], d["page"]) for d in detail], [("14_Bali.pdf", 4), ("72_Nasional.md", None)])

    def test_only_listed_pdfs_can_be_opened(self):
        self.assertIsNotNone(pdf_path("14_Bali.pdf"))
        for name in ("sources.json", "../../.env", "72_Nasional.md", "nope.pdf"):
            self.assertIsNone(pdf_path(name), name)


class SystemPrompt(unittest.TestCase):
    def test_plans_and_questions_get_different_prompts(self):
        plan, question = planner.planner_prompt(["2 days in Bali"], 2), cs.CONVERSATION_SYSTEM
        for marker in ("```trip", "destination", "days", "budget", "travel_style", "travel_month", "exactly 2 days"):
            self.assertIn(marker, plan)
        self.assertIn("<dokumen>", question)
        self.assertNotIn("```trip", question)

    def test_which_turns_are_plans(self):
        planned = "## Day 1: Bali"
        for said, previous in (("Plan a 2-day trip to Bali", None), ("Can you plan a trip to Bromo?", None),
                               ("3 relaxing days in Bali", None), ("3", planner.ASK_EN), ("make day 2 slower", planned)):
            self.assertTrue(planner.is_plan_turn([said], previous), said)
        for said, previous in (("How long can I stay visa free?", planned), ("Apakah liburan ke Komodo perlu izin?", None),
                               ("visa on arrival 30 days", None)):
            self.assertFalse(planner.is_plan_turn([said], previous), said)

    def test_places_offered_to_the_planner(self):
        self.assertIn("Kawah Putih", planner.places_note(["3 hari yang adem dan berair"]))
        self.assertNotIn("Ubud", planner.places_note(["3 hari yang adem dan berair"]))
        toba = planner.places_note(["Plan a 2-day trip to Bali", "no, make it Lake Toba"])
        self.assertIn("Tomok", toba)
        self.assertNotIn("Ubud", toba)
        self.assertEqual(planner.places_note(["2 days in Surabaya"]), "")

    def test_a_place_is_recognised_under_its_other_names(self):
        self.assertEqual(planner.known_place("Ambarita (stone chairs)"), "huta siallagan")
        self.assertEqual(planner.known_place("Kampong Cai Ranca Upas"), "kampung cai ranca upas")
        self.assertIsNone(planner.known_place("Curug Cimarinjung"))

    def test_a_refusal_carries_no_plan(self):
        refused = "I only cover trips inside Indonesia. Try Bandung instead."
        self.assertEqual(planner.without_plan_after_refusal(refused + "\n\n## Day 1: Bandung"), refused)
        planned = "Ciwidey is cool.\n\n## Day 1: Ciwidey"
        self.assertEqual(planner.without_plan_after_refusal(planned), planned)

    def test_leaving_indonesia_is_refused_and_coming_in_is_not(self):
        for out in ("saya mau ke Jepang", "Plan a 3-day trip to Tokyo", "pingin liburan ke luar negeri"):
            self.assertIsNotNone(planner.abroad_refusal(out), out)
        for inbound in (
            "saya dari Jepang pingin ke Indonesia, gimana caranya?",
            "saya dari luar negeri mau ke Indonesia",
            "I am from Japan and want to visit Bali",
        ):
            self.assertIsNone(planner.abroad_refusal(inbound), inbound)
        self.assertFalse(planner.is_plan_turn(["saya dari Jepang pingin ke Indonesia"], None))
        self.assertIsNone(planner.length_question(["gimana caranya saya mau ke Indonesia"]))
        self.assertTrue(planner.is_plan_turn(["I am from Japan, plan 3 days in Bali"], None))

    def test_language_note(self):
        self.assertIn("English", planner.language_note("How long can I stay with the visa free facility?"))
        self.assertIn("Indonesia", planner.language_note("Berapa pungutan bagi wisatawan asing di Bali?"))

    def test_plan_length(self):
        self.assertEqual(planner.days_requested(["Plan a 2-day trip"]), 2)
        self.assertEqual(planner.days_requested(["mau ke Bromo", "3"]), 3)
        self.assertTrue(planner.plan_is_flawed("## Day 1: Bali", 2))
        self.assertFalse(planner.plan_is_flawed("## Day 1: a\n## Day 2: b", 2))
        self.assertFalse(planner.plan_is_flawed("Only Indonesia is covered.", 2))
        twice = "## Day 1: a\n- **Tomok**: x\n- **Tomok**: y"
        self.assertTrue(planner.plan_is_flawed(twice, 1))
        self.assertEqual(planner.without_repeats(twice, "- Free."), "## Day 1: a\n- **Tomok**: x\n- Free.")

    def test_asks_for_the_length_only_when_it_is_missing(self):
        for request in ("mau liburan ke Lombok", "Plan a trip to Raja Ampat", "I want a trip to Bali"):
            self.assertIn("1-14", planner.length_question([request]), request)
        for other in (["liburan 3 hari ke Bali"], ["Plan a 2-day trip to Bali"], ["rencana 3D2N ke Bromo"],
                      ["rencana ke Bromo", "3"], ["Apakah liburan ke Komodo perlu izin?"], ["How long can I stay visa free?"]):
            self.assertIsNone(planner.length_question(other), other)


    def test_a_bare_number_answers_the_length_question(self):
        self.assertEqual(planner.spell_out_length(planner.ASK_EN, " 3 "), "3 days. Write the plan now.")
        self.assertIn("3 hari", planner.spell_out_length(planner.ASK_ID, "3"))
        self.assertEqual(planner.spell_out_length("Rp500.000", "3"), "3")


class TripBlock(unittest.TestCase):
    BLOCK = '```trip\n{"destination": "Kyoto", "days": 2}\n```'

    def test_repeated_block_uses_the_last_and_strips_all(self):
        # real Nova Lite output repeats the block above and below the plan
        fields, text = planner.parse_trip_block(f"{self.BLOCK}\n\n## Day 1\n\n{self.BLOCK}")
        self.assertEqual(fields, {"destination": "Kyoto", "days": 2})
        self.assertEqual(text, "## Day 1")

    def test_block_must_end_the_message(self):
        content = f"{self.BLOCK}\n\nmore text"
        self.assertEqual(planner.parse_trip_block(content), (None, content))


if __name__ == "__main__":
    unittest.main()
