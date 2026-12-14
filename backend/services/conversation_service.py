"""
conversation_service.py - conversation memory + grounded replies.

The application (not the model) owns conversation state. Each turn retrieves
documents, sends the recent history to Bedrock, and stores the question and the
answer together - only once there is an answer.
"""

import json
import logging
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
    "You are KelanaAI's travel assistant. You help travellers plan trips and "
    "answer travel questions. Reply in the traveller's language.\n\n"
    f"{GROUNDING_RULES}\n"
    "If the documents do not cover an official rule, give no yes/no answer and no guess "
    "about it at all.\n\n"
    "If the traveller only asks a question, answer just that question: no plan, no trip "
    "block, and never invent a budget, length, month or style they did not give. The rest "
    "applies only when they ask you to plan a trip.\n\n"
    "To plan a trip you need exactly five facts:destination, length in days (1-14), total "
    "budget in USD, travel style and travel month. Read the whole conversation for them; "
    "'solo' or 'sendiri' is Solo, 'pasangan' is Couple, 'keluarga' is Family. As soon as all "
    "five are known, write the full plan immediately - do not ask about hotels, interests or "
    "anything else, and do not ask again for a fact already given. Ask only for a fact that is "
    "truly missing. Never list the facts back; start the plan directly at '## Day 1'. Write "
    "the trip block once, only at the very end.\n\n"
    "Write the plan with these exact English headings, for every day:\n"
    "## Day 1: <city>\n### Morning\n- **<place>**: <what to do>\n"
    "### Afternoon\n- **<place>**: <what to do>\n### Evening\n- **<place>**: <what to do>\n\n"
    "Then the block, with nothing after it:\n\n"
    "```trip\n"
    '{"destination": "<city or country>", "days": <int>, "budget": <number>, '
    '"travel_style": "<Solo|Couple|Family>", "travel_month": "<English month name>"}\n'
    "```\n\n"
    "Never describe the block or show its contents as prose."
)

# Same rules as the frontend (app/lib/itinerary.ts). The model sometimes repeats the
# block, so the last one counts and every copy is removed from the text.
_TRIP_BLOCK = re.compile(r"```trip\s*\n((?:(?!```).)*?)\n```", re.DOTALL)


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


def send_message(db: Session, conversation: Conversation, content: str) -> Message:
    """Answer one question. Nothing is saved unless the model replies."""
    stored = list_messages(db, conversation.id)

    previous = next((m.content for m in reversed(stored) if m.role == "user"), None)
    passages = safe_retrieve(f"{previous}\n{content}" if previous else content)

    turns = _recent_turns(stored, content)
    turns[-1]["content"] = f"{format_documents(passages)}\n\n{turns[-1]['content']}"

    try:
        answer = ask_conversation(turns, context=CONVERSATION_SYSTEM)
    except Exception as exc:
        logger.error("Model call failed", exc_info=True)
        raise HTTPException(status_code=503, detail="The assistant is unavailable. Please try again.") from exc

    ai_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=answer,
        sources=distinct_sources(passages),
    )
    db.add(Message(conversation_id=conversation.id, role="user", content=content))
    db.flush()  # the question must get the lower id
    db.add(ai_message)
    if conversation.title is None:
        conversation.title = content[:TITLE_MAX_LEN]
    db.commit()
    db.refresh(ai_message)
    return ai_message
