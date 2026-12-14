import os

import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

AWS_REGION: str = os.getenv("AWS_REGION", "ap-southeast-2")
MODEL_ID: str = os.getenv("MODEL_ID", "amazon.nova-lite-v1:0")

TRAVEL_PLANNER_PROMPT = (
    "You are an experienced travel planner.\n"
    "Plan a {days}-day itinerary for {destination}.\n"
    "Budget: USD {budget}\n"
    "Travel Style: {travel_style}.\n\n"
    "For EACH day, produce a structured daily plan with exactly these three sections:\n"
    "- Morning: 2-3 specific activities (named places, not generic descriptions).\n"
    "- Afternoon: recommendations for cultural sites (museums, temples, landmarks) and a local "
    "experience (a class, market, or tradition unique to the area).\n"
    "- Evening: a specific dinner spot recommendation and a nightlife/entertainment suggestion.\n\n"
    "Give the answer with markdown format."
)

# One attempt with a bounded wait, so a stuck call becomes an error the user can retry.
_CLIENT_CONFIG = Config(connect_timeout=5, read_timeout=30, retries={"total_max_attempts": 1})
_MAX_OUTPUT_TOKENS = 5000  # Nova Lite's ceiling; long plans must not be cut before the trip block


def get_bedrock_client():
    """
    Build and return a boto3 Bedrock Runtime client.

    boto3 authenticates with AWS_BEARER_TOKEN_BEDROCK when it is set, otherwise
    with the usual AWS access key.
    """
    return boto3.client(service_name="bedrock-runtime", region_name=AWS_REGION, config=_CLIENT_CONFIG)


def _converse(messages: list[dict], system: str | None = None) -> str:
    """One Converse call: [{"role", "content": str}] in, reply text out."""
    response = get_bedrock_client().converse(
        modelId=MODEL_ID,
        messages=[{"role": m["role"], "content": [{"text": m["content"]}]} for m in messages],
        system=[{"text": system}] if system else [],
        inferenceConfig={"maxTokens": _MAX_OUTPUT_TOKENS},
    )
    return response["output"]["message"]["content"][0]["text"]


def get_ai_recommendation(
    destination: str,
    days: int,
    budget: float,
    travel_style: str,
    documents: str = "",
    rules: str = "",
) -> str:
    """
    Plan an itinerary from the form's fields, grounded in `documents` (a
    <dokumen> block) under `rules`. Errors from Bedrock are propagated.
    """
    prompt = TRAVEL_PLANNER_PROMPT.format(
        days=days, destination=destination, budget=budget, travel_style=travel_style
    )
    if documents:
        prompt = f"{documents}\n\n{prompt}"
    return _converse([{"role": "user", "content": prompt}], system=rules or None)


def ask_base_model(question: str) -> str:
    """The model alone, no documents - the baseline for the RAG comparison."""
    return _converse([{"role": "user", "content": question}])


def ask_conversation(messages: list[dict], context: str | None = None) -> str:
    """
    Context-aware chat. `messages` is the recent history, oldest first; `context`
    is the system prompt.
    """
    return _converse(messages, system=context)


if __name__ == "__main__":
    prompt = TRAVEL_PLANNER_PROMPT.format(
        days=2, destination="Tokyo", budget=200.0, travel_style="Standard"
    )
    for section in ("Morning", "Afternoon", "Evening", "Tokyo", "cultural sites", "dinner", "nightlife"):
        assert section in prompt, f"prompt missing required section: {section}"
    print("bedrock_service prompt self-check passed")
