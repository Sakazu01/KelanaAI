"""
answer_check.py - are the answers right? Runs data/answer_cases.json through the
same code as the chat and checks each last reply.

    python -m scripts.answer_check            # all cases
    python -m scripts.answer_check Bali Komodo   # cases whose text mentions these

Each case: what the traveller says in turn, then regexes the last reply must or
must not contain; "days" means it must be a plan of that length with a trip block.
"""

import json
import pathlib
import re
import sys
from types import SimpleNamespace as Message

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from scripts.patiently import patiently  # noqa: E402
from services.conversation_service import compose_reply  # noqa: E402
from services.planner import AREAS, bold_names, day_numbers, known_place, parse_trip_block  # noqa: E402

CASES = pathlib.Path(__file__).resolve().parents[1] / "data" / "answer_cases.json"
# a bold label for a meal or a stroll is not an invented place
GENERIC = re.compile(r"lokal|local|restoran|restaurant|cafe|kafe|dinner|makan|market|pasar|hotel|bebas|free", re.I)
TOWNS = [w for a in AREAS for w in re.findall(r"[A-Za-z]{4,}(?: [A-Z][a-z]+)?", a["name"])]


def problems(case: dict, reply: str) -> list[str]:
    found = [f"missing {p}" for p in case.get("must", []) if not re.search(p, reply)]
    found += [f"has {p}" for p in case.get("must_not", []) if re.search(p, reply)]
    if days := case.get("days"):
        headings = day_numbers(reply)
        if headings != list(range(1, days + 1)):
            found.append(f"day headings {headings}, wanted {days}")
        block, _ = parse_trip_block(reply)
        if not block or block.get("days") != days:
            found.append(f"trip block {block}")
        named = bold_names(reply)
        if unknown := [n for n in named if not (known_place(n) or GENERIC.search(n) or any(n.startswith(t) for t in TOWNS))]:
            found.append(f"places not in data/places.json: {unknown}")
        places = [p for p in map(known_place, named) if p]
        if len(places) != len(set(places)):
            found.append("a place appears twice")
    return found


def main(words: list[str]) -> int:
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    cases = [c for c in cases if not words or any(w.lower() in " ".join(c["say"]).lower() for w in words)]
    failed = 0
    for case in cases:
        stored = []
        for said in case["say"]:
            reply, _ = patiently(lambda: compose_reply(stored, said))
            stored += [Message(role="user", content=said), Message(role="assistant", content=reply)]
        bad = problems(case, reply)
        failed += bool(bad)
        print("LULUS" if not bad else "GAGAL", "|", " -> ".join(case["say"]), flush=True)
        if bad:
            print("      ", "; ".join(bad))
            print("      ", reply.replace("\n", " ")[:300])
    print(f"{len(cases) - failed}/{len(cases)} lulus")
    return failed


if __name__ == "__main__":
    assert problems({"days": 1}, "## Day 1: x\n```trip\n{\"days\": 1}\n```") == []
    assert problems({"must": ["a"], "must_not": ["b"]}, "b") == ["missing a", "has b"]
    sys.exit(main(sys.argv[1:]) > 0)
