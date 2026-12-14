"""
conversation_service.py - conversation memory + grounded replies.

The application (not the model) owns conversation state. Each turn retrieves
documents, sends the recent history to Bedrock, and stores the question and the
answer together - only once there is an answer.
"""

import json
import logging
import pathlib
import re

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models.conversation import Conversation, Message
from services.bedrock_service import ask_conversation
from services.grounding import (
    GROUNDING_RULES,
    distinct_sources,
    format_documents,
    safe_retrieve,
    source_details,
)

logger = logging.getLogger(__name__)

TITLE_MAX_LEN = 60
HISTORY_LIMIT = 10  # messages sent to the model, including the new one

CONVERSATION_SYSTEM = (
    "You are KelanaAI's travel assistant for Indonesia only. You help foreign and domestic "
    "travellers plan trips inside Indonesia and answer travel questions about it. If asked about "
    "travel outside Indonesia, say you only cover Indonesia and offer an Indonesian alternative. "
    "Reply in the traveller's language.\n\n"
    f"{GROUNDING_RULES}\n"
    "If the documents do not cover an official rule, give no yes/no answer and no guess "
    "about it at all.\n\n"
    "Answer just the question: no plan, no trip block, and never invent a budget, length, "
    "month or style the traveller did not give."
)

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
    "Only if the traveller names a place in another country, say in one or two sentences that "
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

# Same rules as the frontend (app/lib/itinerary.ts). The model sometimes repeats the
# block, so the last one counts and every copy is removed from the text.
_TRIP_BLOCK = re.compile(r"```trip\s*\n((?:(?!```).)*?)\n```", re.DOTALL)


TRAVELLER_NOTES = {
    "foreign": "\n\nThe traveller is a foreign tourist: mention visa and arrival rules when "
    "relevant, and give prices in USD.",
    "domestic": "\n\nThe traveller is Indonesian: never bring up visas or customs on arrival, "
    "and give prices in Rupiah. The trip block's budget stays in USD (Rp16.000 per USD).",
}


# "3 hari", "2-day", "3D2N", "seminggu", or a bare "3" answering "how many days?"
_LENGTH = re.compile(
    r"\d+\s*-?\s*(?:[a-z]+\s+)?(hari|days?|malam|nights?|minggu|weeks?|d\d|d\b)|^\s*\d{1,2}\s*$|"
    r"\b(sehari|seminggu|weekend|akhir pekan|a day|a week|"
    r"(one|two|three|four|five|six|seven|satu|dua|tiga|empat|lima|enam|tujuh)[ -](days?|hari|weeks?|minggu|malam|nights?))\b",
    re.I,
)
# A request for a plan ("mau liburan ke Lombok"), not a question that merely mentions one.
_PLAN_REQUEST = re.compile(
    r"\b(plan|itinerary)\b.*\b(to|in|for|trip)\b|\b(want|like|need)\b.*\b(trip|holiday|vacation|itinerary)\b|"
    r"\b(mau|ingin|pengen|buatkan|buatin|bikin\w*|rencana\w*|susun\w*)\b.*(liburan|trip|itinerary|jalan-jalan|\bke\b)",
    re.I,
)
ASK_ID = "Siap! Mau berapa hari di sana (1-14)?"
ASK_EN = "Happy to plan it. How many days will you be there (1-14)?"
_INDONESIAN = re.compile(r"\b(mau|ingin|pengen|buat\w*|bikin\w*|rencana\w*|susun\w*|liburan|ke)\b", re.I)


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
    if _QUESTION.search(latest):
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
    if _QUESTION.search(latest) or not _PLAN_REQUEST.search(latest) or any(_LENGTH.search(m) for m in user_messages):
        return None
    if _INDONESIAN.search(latest):
        return ASK_ID
    return ASK_EN


def spell_out_length(previous_reply: str | None, content: str) -> str:
    """A bare "3" after our question made the model ask again, so it is sent as a sentence."""
    number = content.strip()
    if not number.isdigit() or previous_reply not in (ASK_ID, ASK_EN):
        return content
    if previous_reply == ASK_ID:
        return f"Saya mau {number} hari. Buatkan rencananya sekarang."
    return f"{number} days. Write the plan now."


_ENGLISH_WORDS = re.compile(r"\b(the|is|are|do|does|can|how|what|where|when|which|my|i|to|in|for)\b", re.I)
_INDONESIAN_WORDS = re.compile(r"\b(apa|apakah|berapa|bagaimana|yang|saya|di|ke|dari|untuk|bisa|boleh|dengan|dan)\b", re.I)
# The model sometimes pastes the passages it was given into its reply.
_COPIED_DOCUMENTS = re.compile(r"<dokumen>.*?</dokumen>|</?dokumen>", re.S)


def language_note(question: str) -> str:
    """The documents are mostly Indonesian, and the model slipped into their language."""
    english, indonesian = len(_ENGLISH_WORDS.findall(question)), len(_INDONESIAN_WORDS.findall(question))
    if english > indonesian:
        return "(Write your whole answer in English, translating anything taken from the documents.)"
    if indonesian > english:
        return "(Jawab seluruhnya dalam Bahasa Indonesia.)"
    return "(Reply in the language of the question above, whatever language the documents use.)"


# Real places per area: left to itself the model invented some and moved others across Java.
AREAS = json.loads((pathlib.Path(__file__).resolve().parents[1] / "data" / "places.json").read_text(encoding="utf-8"))
# "Huta Siallagan, Ambarita" is known by either name
KNOWN_PLACES = [
    [part.strip().lower() for part in re.sub(r"\s*\(.*?\)", "", p).split(",")] for a in AREAS for p in a["places"]
]
_PLACE_LINE = re.compile(r"^- \*\*(.+?)\*\*.*$", re.M)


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


def system_prompt(planning: bool, traveller_type: str | None = None, days: int | None = None) -> str:
    base = PLANNER_SYSTEM if planning else CONVERSATION_SYSTEM
    if planning and days:
        base += f"\n\nWrite exactly {days} days, from '## Day 1' to '## Day {days}', and put {days} in the block."
    return base + TRAVELLER_NOTES.get(traveller_type, "")


def plan_is_flawed(reply: str, days: int | None) -> bool:
    """A plan with day headings other than 1..days, or one place twice (a refusal is fine)."""
    headings = [int(n) for n in re.findall(r"^## Day (\d+)", reply, re.M)]
    named = [p for p in map(known_place, _PLACE_LINE.findall(reply)) if p]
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


def message_out(message: Message) -> dict:
    """A message as the API returns it, with readable source details."""
    return {
        "id": message.id,
        "conversation_id": message.conversation_id,
        "role": message.role,
        "content": message.content,
        "created_at": message.created_at,
        "sources": message.sources,
        "source_details": source_details(message.sources),
    }


def create_conversation(db: Session, user_id: int, title: str | None = None) -> Conversation:
    conversation = Conversation(user_id=user_id, title=title)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def list_conversations(db: Session, user_id: int) -> list[Conversation]:
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.created_at.desc())
        .all()
    )


def get_owned_conversation(conversation_id: int, user_id: int, db: Session) -> Conversation:
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if conversation is None:
        raise HTTPException(status_code=404, detail=f"Conversation with id {conversation_id} not found")
    if conversation.user_id != user_id:
        raise HTTPException(status_code=403, detail="You don't have access to this conversation")
    return conversation


def list_messages(db: Session, conversation_id: int) -> list[Message]:
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        # a question and its answer share one commit timestamp, so id breaks the tie
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )


def delete_conversation(db: Session, conversation: Conversation) -> None:
    """Remove a conversation and every message in it (no FK cascade defined)."""
    db.query(Message).filter(Message.conversation_id == conversation.id).delete()
    db.delete(conversation)
    db.commit()


def _recent_turns(stored: list[Message], question: str) -> list[dict]:
    """The last HISTORY_LIMIT turns, starting with the user and strictly alternating."""
    turns = [{"role": m.role, "content": m.content} for m in stored]
    turns.append({"role": "user", "content": question})
    merged: list[dict] = []
    for turn in turns[-HISTORY_LIMIT:]:
        if not merged and turn["role"] != "user":
            continue
        if merged and merged[-1]["role"] == turn["role"]:  # unanswered messages from before
            merged[-1]["content"] += "\n" + turn["content"]
        else:
            merged.append(turn)
    return merged


def compose_reply(
    stored: list, content: str, traveller_type: str | None = None
) -> tuple[str, list[dict]]:
    """(answer, passages used) for `content` after the `stored` messages. Saves nothing."""
    turns = _recent_turns(stored, content)
    asked = [t["content"] for t in turns if t["role"] == "user"]

    answer = length_question(asked)
    if answer is not None:
        return answer, []
    previous_reply = stored[-1].content if stored else None
    question = spell_out_length(previous_reply, content)

    if is_plan_turn(asked, previous_reply):
        days = days_requested(asked)
        # headings stay English: the screen reads the plan by them
        turns[-1]["content"] = f"{question}\n\n{language_note(question)} Keep the headings in English."
        system = system_prompt(True, traveller_type, days) + places_note(asked)
        answer = ask_conversation(turns, context=system)
        if plan_is_flawed(answer, days):
            answer = ask_conversation(turns, context=system)
        free = "- Waktu bebas: istirahat atau jelajahi sekitar."
        if "Indonesia" not in language_note(content):
            free = "- Free time: rest or explore nearby."
        answer = without_repeats(answer, free)
        if "## Day" not in answer:  # a refusal or a question has nothing to save as a trip
            answer = _TRIP_BLOCK.sub("", answer).strip()
        return answer, []

    previous = next((m.content for m in reversed(stored) if m.role == "user"), None)
    passages = safe_retrieve(f"{previous}\n{content}" if previous else content)
    turns[-1]["content"] = f"{format_documents(passages)}\n\n{question}\n\n{language_note(question)}"
    answer = ask_conversation(turns, context=system_prompt(False, traveller_type))
    return _COPIED_DOCUMENTS.sub("", answer).strip(), passages


def send_message(
    db: Session, conversation: Conversation, content: str, traveller_type: str | None = None
) -> Message:
    """Answer one question. Nothing is saved unless there is a reply."""
    try:
        answer, passages = compose_reply(list_messages(db, conversation.id), content, traveller_type)
    except Exception as exc:
        logger.error("Model call failed", exc_info=True)
        raise HTTPException(status_code=503, detail="The assistant is unavailable. Please try again.") from exc

    ai_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=answer,
        sources=distinct_sources(passages, answer),
    )
    db.add(Message(conversation_id=conversation.id, role="user", content=content))
    db.flush()  # the question must get the lower id
    db.add(ai_message)
    if conversation.title is None:
        conversation.title = content[:TITLE_MAX_LEN]
    db.commit()
    db.refresh(ai_message)
    return ai_message
