"""
planner.py - turning a chat into a trip plan.

Which turns ask for a plan, the planner's own prompt and place list, checks on what
the model wrote, and the trip block that lets a plan be saved.
"""

import json
import pathlib
import re

from services.bedrock_service import ask_conversation

# Plans have their own short prompt, without the rules about documents: with both in view
# the model refused destinations the documents do not mention and mixed up the two tasks.
PLANNER_SYSTEM = (
    "You are KelanaAI's trip planner. You plan trips inside Indonesia only. All of these are "
    "Indonesia: Sumatra (Lake Toba), Java (Yogyakarta, Bromo), Bali, Lombok, Flores (Labuan "
    "Bajo, Komodo), Kalimantan, Sulawesi, Maluku and Papua (Raja Ampat).\n"
    "If the traveller names no particular place (for example only 'somewhere cool with water'), "
    "that is fine: choose the Indonesian destination that fits their wishes best, say why in "
    "one line, and plan it. Never refuse such a request. For cool weather choose highlands, "
    "such as Ciwidey or Lembang near Bandung, Dieng, Bedugul in Bali, Batu near Malang or Lake "
    "Toba; coastal towns and Ubud are warm.\n"
    "A traveller coming to Indonesia from another country is your guest: never refuse them.\n"
    "Only if the place they want to GO TO is in another country, say in one or two sentences that "
    "you only cover Indonesia, suggest one Indonesian alternative by name, and write no plan "
    "and no block.\n\n"
    "Otherwise reply in the traveller's language. In one line say what you assumed (mid-range "
    "budget, Solo, unless the traveller said otherwise), then write the plan at once. Use real "
    "places in or right next to the destination; if you are not sure a place exists, describe "
    "the activity without naming one. The plan starts after arrival: no flights or airports. "
    "Add no visa, health or entry requirements.\n\n"
    "Use these exact English headings for every day:\n"
    "## Day 1: <city>\n### Morning\n- **<place>**: <what to do>\n"
    "### Afternoon\n- **<place>**: <what to do>\n### Evening\n- **<place>**: <what to do>\n\n"
    "After the last day write this block, with nothing after it:\n\n"
    "```trip\n"
    '{"destination": "<place in Indonesia>", "days": <int>, "budget": <number in USD>, '
    '"travel_style": "<Solo|Couple|Family>", "travel_month": "<English month name>"}\n'
    "```\n\n"
    "Never describe the block or show its contents as prose."
)

_ENGLISH_WORDS = re.compile(r"\b(the|is|are|do|does|can|how|what|where|when|which|my|i|to|in|for)\b", re.I)
_INDONESIAN_WORDS = re.compile(
    r"\b(apa|apakah|berapa|bagaimana|yang|saya|di|ke|dari|untuk|bisa|boleh|dengan|dan|"
    r"mau|ingin|pengen|pingin|buat\w*|bikin\w*|rencana\w*|susun\w*|liburan)\b",
    re.I,
)


def language_of(question: str) -> str | None:
    """"en", "id", or None when the words do not settle it."""
    english, indonesian = len(_ENGLISH_WORDS.findall(question)), len(_INDONESIAN_WORDS.findall(question))
    if english == indonesian:
        return None
    return "en" if english > indonesian else "id"


def language_note(question: str) -> str:
    """The documents are mostly Indonesian, and the model slipped into their language."""
    return {
        "en": "(Write your whole answer in English, translating anything taken from the documents.)",
        "id": "(Jawab seluruhnya dalam Bahasa Indonesia.)",
    }.get(language_of(question), "(Reply in the language of the question above, whatever language the documents use.)")


# Same rules as the frontend (app/lib/itinerary.ts). The model sometimes repeats the
# block, so the last one counts and every copy is removed from the text.
_TRIP_BLOCK = re.compile(r"```trip\s*\n((?:(?!```).)*?)\n```", re.DOTALL)




# "3 hari", "2-day", "3D2N", "seminggu", or a bare "3" answering "how many days?"
_LENGTH = re.compile(
    r"\d+\s*-?\s*(?:[a-z]+\s+)?(hari|days?|malam|nights?|minggu|weeks?|d\d|d\b)|^\s*\d{1,2}\s*$|"
    r"\b(sehari|seminggu|weekend|akhir pekan|a day|a week|"
    r"(one|two|three|four|five|six|seven|satu|dua|tiga|empat|lima|enam|tujuh)[ -](days?|hari|weeks?|minggu|malam|nights?))\b",
    re.I,
)
# Leaving Indonesia is refused here, without the model. Coming from abroad is welcome.
_ABROAD = (
    r"(?:luar negeri|abroad|overseas|jepang|japan|tokyo|osaka|kyoto|korea|seoul|china|tiongkok|beijing|shanghai|"
    r"hong ?kong|taiwan|singapura|singapore|malaysia|kuala lumpur|thailand|bangkok|phuket|vietnam|hanoi|filipina|"
    r"philippines|india|dubai|turki|turkey|istanbul|saudi|mekkah|mecca|eropa|europe|paris|prancis|france|london|"
    r"inggris|england|italia|italy|rome|jerman|germany|belanda|netherlands|amsterdam|swiss|switzerland|spanyol|"
    r"spain|amerika|america|usa|new york|australia|sydney|new zealand|selandia baru|kanada|canada|rusia|russia|"
    r"mesir|egypt)"
)
_GOING_ABROAD = re.compile(rf"\b(?:ke|to|visit(?:ing)?|(?:days?|trip|holiday|liburan|hari) (?:in|di)) {_ABROAD}\b", re.I)
_FROM_ABROAD = re.compile(rf"\b(?:dari|from) {_ABROAD}\b", re.I)
_INDONESIA = re.compile(r"\b(indonesia|bali|jakarta|yogya\w*|lombok|bandung|surabaya|medan|sumatra|jawa|java)\b", re.I)
# "gimana caranya ke Indonesia" wants an explanation, not an itinerary
_HOW_TO = re.compile(r"\b(gimana|bagaimana|caranya|how (?:do|can|to|should))\b", re.I)
_WANTS_PLAN = re.compile(r"\b(plan|itinerary|rencana\w*|susun\w*|buat\w*|bikin\w*)\b", re.I)
ONLY_INDONESIA = {
    "id": "Maaf, KelanaAI hanya untuk wisata di Indonesia, jadi perjalanan ke luar negeri tidak bisa saya bantu. "
    "Mau saya bantu cari destinasi di Indonesia?",
    "en": "Sorry, KelanaAI only covers travel in Indonesia, so I can't help with trips to other countries. "
    "Shall I suggest a destination in Indonesia instead?",
}


def abroad_refusal(message: str) -> str | None:
    """The fixed answer to a wish to leave Indonesia; a message that also names Indonesia goes to the model."""
    if not _GOING_ABROAD.search(message) or _INDONESIA.search(message):
        return None
    return ONLY_INDONESIA["en" if language_of(message) == "en" else "id"]


def asks_how(message: str) -> bool:
    """A how-to, or an arrival from abroad with no plan or length asked for: answered from the documents."""
    if _HOW_TO.search(message):
        return True
    return bool(_FROM_ABROAD.search(message)) and not (_WANTS_PLAN.search(message) or _LENGTH.search(message))


# A request for a plan ("mau liburan ke Lombok"), not a question that merely mentions one.
_PLAN_REQUEST = re.compile(
    r"\b(plan|itinerary)\b.*\b(to|in|for|trip)\b|\b(want|like|need)\b.*\b(trip|holiday|vacation|itinerary)\b|"
    r"\b(mau|ingin|pengen|pingin|buatkan|buatin|bikin\w*|rencana\w*|susun\w*)\b.*(liburan|trip|itinerary|jalan-jalan|\bke\b)",
    re.I,
)
ASK_ID = "Siap! Mau berapa hari di sana (1-14)?"
ASK_EN = "Happy to plan it. How many days will you be there (1-14)?"


# Words of a question about rules or prices, which is never a plan even right after one.
_OFFICIAL = re.compile(
    r"visa|passport|paspor|customs|bea cukai|imei|pungutan|levy|tiket|ticket|harga|price|fee|"
    r"rule|aturan|izin|permit|allowed|boleh|emergency|darurat",
    re.I,
)
_QUESTION = re.compile(r"^\s*(apa|apakah|berapa|bagaimana|kapan|dimana|di mana|what|how|when|where|why|is|are|do|does)\b", re.I)
_DAY_COUNT = re.compile(r"(\d{1,2})\s*-?\s*(?:(?:[a-z]+\s+)?(?:hari|days?)|d\b|d\d)|^\s*(\d{1,2})\s*$", re.I)


def is_plan_turn(user_messages: list[str], previous_reply: str | None) -> bool:
    """A request for a plan, the length we asked for, or a change to the plan just given."""
    latest = user_messages[-1]
    if _QUESTION.search(latest) or asks_how(latest):
        return False
    if _PLAN_REQUEST.search(latest) or previous_reply in (ASK_ID, ASK_EN):
        return True
    if _OFFICIAL.search(latest):
        return False
    return bool(_LENGTH.search(latest)) or "## Day 1" in (previous_reply or "")


def days_requested(user_messages: list[str]) -> int | None:
    """The most recent length given in digits ("3 hari", "2-day", "3D2N", "3")."""
    for message in reversed(user_messages):
        if found := _DAY_COUNT.search(message):
            days = int(found.group(1) or found.group(2))
            return days if 1 <= days <= 14 else None
    return None


def length_question(user_messages: list[str]) -> str | None:
    """
    The reply to a plan request that does not say how long. Written here because the model,
    told to ask, assumed a length or invented entry rules instead.
    """
    latest = user_messages[-1]
    if _QUESTION.search(latest) or asks_how(latest) or not _PLAN_REQUEST.search(latest) or any(_LENGTH.search(m) for m in user_messages):
        return None
    return ASK_ID if language_of(latest) == "id" else ASK_EN


def spell_out_length(previous_reply: str | None, content: str) -> str:
    """A bare "3" after our question made the model ask again, so it is sent as a sentence."""
    number = content.strip()
    if not number.isdigit() or previous_reply not in (ASK_ID, ASK_EN):
        return content
    if previous_reply == ASK_ID:
        return f"Saya mau {number} hari. Buatkan rencananya sekarang."
    return f"{number} days. Write the plan now."


# Real places per area: left to itself the model invented some and moved others across Java.
AREAS = json.loads((pathlib.Path(__file__).resolve().parents[1] / "data" / "places.json").read_text(encoding="utf-8"))
# "Huta Siallagan, Ambarita" is known by either name
KNOWN_PLACES = [
    [part.strip().lower() for part in re.sub(r"\s*\(.*?\)", "", p).split(",")] for a in AREAS for p in a["places"]
]
_PLACE_LINE = re.compile(r"^- \*\*(.+?)\*\*.*$", re.M)


def day_numbers(reply: str) -> list[int]:
    return [int(n) for n in re.findall(r"^## Day (\d+)", reply, re.M)]


def bold_names(reply: str) -> list[str]:
    """The place each plan bullet names."""
    return _PLACE_LINE.findall(reply)


def known_place(name: str) -> str | None:
    """The listed place `name` refers to, by its first spelling; None if it is not listed."""
    said = name.lower().replace("kampong", "kampung")
    return next((names[0] for names in KNOWN_PLACES if any(n in said for n in names)), None)


def without_repeats(reply: str, free_time: str) -> str:
    """A place planned a second time becomes free time: the model repeats when a list is short."""
    seen: set[str] = set()

    def keep_first(line: re.Match) -> str:
        place = known_place(line.group(1))
        if place in seen:
            return free_time
        if place:
            seen.add(place)
        return line.group(0)

    return _PLACE_LINE.sub(keep_first, reply)


_WANTS_COOL = re.compile(r"\b(adem|sejuk|dingin|cool|cold|highland|mountain|pegunungan|gunung|danau|lakes?)\b", re.I)


def places_note(user_messages: list[str]) -> str:
    """The places the planner may use, for the areas named - or the cool ones if asked for cool."""
    areas = []
    for message in reversed(user_messages):  # the latest destination wins
        areas = [a for a in AREAS if re.search(rf"\b(?:{a['match']})", message, re.I)]
        if areas:
            break
    if not areas and any(_WANTS_COOL.search(m) for m in user_messages):
        areas = [a for a in AREAS if a["cool"]]
    if not areas:
        return ""
    lines = "\n".join(f"- {a['name']}: {'; '.join(a['places'])}" for a in areas)
    return (
        "\n\nName places ONLY from this list, spelled as written and without the words in brackets. "
        "Keep the whole trip in one area unless the traveller asks otherwise. Never name the same "
        "place twice. A meal, a rest, or anything when the list runs out is a plain bullet with "
        "no bold and no place name.\n" + lines
    )


def planner_prompt(user_messages: list[str], days: int | None) -> str:
    length = f"\n\nWrite exactly {days} days, from '## Day 1' to '## Day {days}', and put {days} in the block."
    return PLANNER_SYSTEM + (length if days else "") + places_note(user_messages)


def plan_is_flawed(reply: str, days: int | None) -> bool:
    """A plan with day headings other than 1..days, or one place twice (a refusal is fine)."""
    headings = day_numbers(reply)
    named = [p for p in map(known_place, bold_names(reply)) if p]
    wrong_length = bool(days and headings) and headings != list(range(1, days + 1))
    return wrong_length or len(named) != len(set(named))


def parse_trip_block(content: str) -> tuple[dict | None, str]:
    """(fields of the block that ends the message, the text without any block)."""
    blocks = list(_TRIP_BLOCK.finditer(content))
    if not blocks or content[blocks[-1].end() :].strip():
        return None, content
    try:
        fields = json.loads(blocks[-1].group(1))
    except json.JSONDecodeError:
        return None, content
    if not isinstance(fields, dict):
        return None, content
    return fields, _TRIP_BLOCK.sub("", content).strip()


_REFUSAL = re.compile(r"\bonly (cover|plan)\b[^.\n]*\bIndonesia|\bhanya (melayani|merencanakan|mencakup)\b[^.\n]*\bIndonesia", re.I)


def without_plan_after_refusal(reply: str) -> str:
    """The model sometimes refused a foreign place and then planned another one anyway."""
    intro = reply.split("## Day")[0]
    return intro.strip() if _REFUSAL.search(intro) else reply


def write_plan(turns: list[dict], user_messages: list[str], question: str, traveller_note: str = "") -> str:
    """The model's plan for the last turn, retried once if flawed and tidied for the screen."""
    days = days_requested(user_messages)
    # headings stay English: the screen reads the plan by them
    turns[-1]["content"] = f"{question}\n\n{language_note(question)} Keep the headings in English."
    system = planner_prompt(user_messages, days) + traveller_note
    answer = ask_conversation(turns, context=system)
    if plan_is_flawed(answer, days):
        answer = ask_conversation(turns, context=system)
    free = "- Waktu bebas: istirahat atau jelajahi sekitar."
    if language_of(question) != "id":
        free = "- Free time: rest or explore nearby."
    answer = without_repeats(without_plan_after_refusal(answer), free)
    if not day_numbers(answer):  # a refusal or a question has nothing to save as a trip
        answer = _TRIP_BLOCK.sub("", answer).strip()
    return answer
