"""
conversation_service.py - conversation memory + grounded replies.

The application (not the model) owns conversation state. A question is answered from
the documents; a request for a plan goes to planner.py. Question and answer are stored
together - only once there is an answer.
"""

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
from services.planner import (
    abroad_refusal,
    is_plan_turn,
    language_note,
    length_question,
    spell_out_length,
    write_plan,
)

logger = logging.getLogger(__name__)

TITLE_MAX_LEN = 60
HISTORY_LIMIT = 10  # messages sent to the model, including the new one

CONVERSATION_SYSTEM = (
    "You are KelanaAI's travel assistant for Indonesia only. You help foreign and domestic "
    "travellers plan trips inside Indonesia and answer travel questions about it.\n"
    "Coming TO Indonesia from any country is your job: never refuse it. Explain the visa and entry "
    "steps from the documents, and from general knowledge the main arrival airports (Jakarta CGK, "
    "Bali DPS). If they want to go to a place OUTSIDE Indonesia, say you cannot help with that and "
    "give no information about it. "
    "Reply in the traveller's language.\n\n"
    f"{GROUNDING_RULES}\n"
    "If the documents do not cover an official rule, give no yes/no answer and no guess "
    "about it at all.\n\n"
    "Answer just the question: no plan, no trip block, and never invent a budget, length, "
    "month or style the traveller did not give."
)

TRAVELLER_NOTES = {
    "foreign": "\n\nThe traveller is a foreign tourist: mention visa and arrival rules when "
    "relevant, and give prices in USD.",
    "domestic": "\n\nThe traveller is Indonesian: never bring up visas or customs on arrival, "
    "and give prices in Rupiah. The trip block's budget stays in USD (Rp16.000 per USD).",
}
# The model sometimes pastes the passages it was given into its reply.
_COPIED_DOCUMENTS = re.compile(r"<dokumen>.*?</dokumen>|</?dokumen>", re.S)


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

    answer = abroad_refusal(content) or length_question(asked)
    if answer is not None:
        return answer, []
    previous_reply = stored[-1].content if stored else None
    question = spell_out_length(previous_reply, content)

    note = TRAVELLER_NOTES.get(traveller_type, "")
    if is_plan_turn(asked, previous_reply):
        return write_plan(turns, asked, question, note), []

    previous = next((m.content for m in reversed(stored) if m.role == "user"), None)
    passages = safe_retrieve(f"{previous}\n{content}" if previous else content)
    turns[-1]["content"] = f"{format_documents(passages)}\n\n{question}\n\n{language_note(question)}"
    answer = ask_conversation(turns, context=CONVERSATION_SYSTEM + note)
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
