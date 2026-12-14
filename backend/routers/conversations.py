"""Chat: conversations and their messages."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from database import get_db
from rate_limit import AI_RATE_LIMIT, account_key, limiter
from schemas.requests import ConversationCreateRequest, MessageRequest
from services.auth_service import CurrentUser, get_current_user
from services.conversation_service import (
    create_conversation,
    delete_conversation,
    get_owned_conversation,
    list_conversations,
    list_messages,
    message_out,
    send_message,
)

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


@router.post("", status_code=201)
def create(
    payload: ConversationCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Start a conversation. Its title fills in from the first message."""
    return {"conversation_id": create_conversation(db, current_user.id, payload.title).id}


@router.get("")
def list_all(current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """This user's conversations, most recent first."""
    return list_conversations(db, current_user.id)


@router.delete("/{conversation_id}")
def delete(
    conversation_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a conversation and all of its messages."""
    delete_conversation(db, get_owned_conversation(conversation_id, current_user.id, db))
    return {"message": f"Conversation with id {conversation_id} has been deleted"}


@router.get("/{conversation_id}/messages")
def history(
    conversation_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_conversation(conversation_id, current_user.id, db)
    return [message_out(m) for m in list_messages(db, conversation_id)]


@router.post("/{conversation_id}/messages")
@limiter.limit(AI_RATE_LIMIT, key_func=account_key)
def send(
    request: Request,
    conversation_id: int,
    payload: MessageRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Answer one message; the question and reply are saved together."""
    conversation = get_owned_conversation(conversation_id, current_user.id, db)
    return message_out(send_message(db, conversation, payload.content, current_user.traveller_type))
