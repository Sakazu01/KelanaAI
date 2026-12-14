"""
rag_eval.py - does retrieval find the right document, and do answers improve?

    python -m scripts.rag_eval             # hit rate@5 only
    python -m scripts.rag_eval --answers   # plus answers with/without RAG, to judge by hand
"""

import datetime
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from scripts.patiently import patiently  # noqa: E402
from services.bedrock_service import ask_conversation  # noqa: E402
from services.conversation_service import system_prompt  # noqa: E402
from services.grounding import format_documents  # noqa: E402
from services.rag_service import retrieve_passages  # noqa: E402  - errors must surface here

ROOT = pathlib.Path(__file__).resolve().parents[2]
QUESTIONS = ROOT / "backend" / "data" / "eval_questions.json"
REPORT = ROOT / "docs" / "rag-eval.md"


def is_hit(expected: list[str], passages: list[dict]) -> bool:
    """Any one of the files that answer the question is enough."""
    return bool(set(expected) & {p["source"] for p in passages})


def main(with_answers: bool) -> None:
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    rows, answers, seen, unrelated = [], [], {}, []
    for q in questions:
        passages = patiently(lambda: retrieve_passages(q["question"]))
        for p in passages:
            seen[p["source"]] = seen.get(p["source"], 0) + 1
        hit = is_hit(q["source"], passages) if q["source"] else None
        rows.append((q, hit))
        top = max((p["score"] for p in passages), default=0.0)
        unrelated.append(f"- {q['question']}: {len(passages)} passages, top similarity {top:.2f}"
                         f" ({'out of documents' if not q['source'] else 'in documents'})")
        if with_answers:
            prompt = f"{format_documents(passages)}\n\n{q['question']}"
            rag = patiently(lambda: ask_conversation([{"role": "user", "content": prompt}], context=system_prompt([q["question"]])))
            alone = patiently(lambda: ask_conversation([{"role": "user", "content": q["question"]}]))
            answers.append(
                f"\n## {q['question']}\n\n**Expected:** {q['expected']}\n\n"
                f"### With documents\n\n{rag}\n\n### Model alone\n\n{alone}\n\n"
                "Verdict (with / alone): ___ / ___\n"
            )

    scored = [hit for _, hit in rows if hit is not None]
    lines = [
        "# RAG evaluation",
        f"\n_{datetime.date.today().isoformat()} · `backend/scripts/rag_eval.py` · {len(questions)} questions_",
        f"\n**Hit rate@5: {sum(scored)}/{len(scored)} ({sum(scored) / len(scored):.0%})** - the expected "
        "file was among the retrieved passages. This does not judge the answers.",
        "\n## Misses\n",
        *([f"- {q['question']} (expected {', '.join(q['source'])})" for q, hit in rows if hit is False] or ["- none"]),
        "\n## Files retrieved (number of passages)\n",
        *[f"- `{name}`: {count}" for name, count in sorted(seen.items(), key=lambda kv: -kv[1])],
        "\n## Similarity per question\n",
        *unrelated,
        *answers,
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[: len(lines) - len(answers)]))


if __name__ == "__main__":
    assert is_hit(["a"], [{"source": "a"}]) and not is_hit(["b"], [{"source": "a"}])
    main("--answers" in sys.argv)
