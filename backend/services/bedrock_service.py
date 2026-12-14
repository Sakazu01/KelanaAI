import os

import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

AWS_REGION: str = os.getenv("AWS_REGION", "ap-southeast-2")
# Nova Pro: Nova Lite answered 20 of 27 cases in data/answer_cases.json, Pro 24 before any fix.
MODEL_ID: str = os.getenv("CHAT_MODEL_ID", "amazon.nova-pro-v1:0")

# One attempt with a bounded wait, so a stuck call becomes an error the user can retry.
_CLIENT_CONFIG = Config(connect_timeout=5, read_timeout=30, retries={"total_max_attempts": 1})
_MAX_OUTPUT_TOKENS = 5000  # also Nova Lite's ceiling, if it is chosen again; long plans must not be cut before the trip block


def get_bedrock_client(config: Config = _CLIENT_CONFIG):
    """
    Build and return a boto3 Bedrock Runtime client.

    boto3 authenticates with AWS_BEARER_TOKEN_BEDROCK when it is set, otherwise
    with the usual AWS access key.
    """
    return boto3.client(service_name="bedrock-runtime", region_name=AWS_REGION, config=config)


def ask_conversation(messages: list[dict], context: str | None = None) -> str:
    """
    One Converse call. `messages` is [{"role", "content": str}], oldest first;
    `context` is the system prompt.
    """
    response = get_bedrock_client().converse(
        modelId=MODEL_ID,
        messages=[{"role": m["role"], "content": [{"text": m["content"]}]} for m in messages],
        system=[{"text": context}] if context else [],
        inferenceConfig={"maxTokens": _MAX_OUTPUT_TOKENS},
    )
    return response["output"]["message"]["content"][0]["text"]
