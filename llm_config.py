"""Central place for Groq model settings. Change models in .env, not in code."""
import os
import re

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# Main model for routing + answering
MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
# Model for table summaries during indexing (defaults to the main model)
SMALL_MODEL = os.getenv("GROQ_SMALL_MODEL", MODEL)
# Qwen "thinks" before answering. "hidden" asks Groq to drop that text.
# If Groq ever rejects this setting, set GROQ_REASONING_FORMAT= (empty) in .env.
REASONING_FORMAT = os.getenv("GROQ_REASONING_FORMAT", "hidden") or None
# Groq's free tier caps Qwen at 1000 output tokens per minute, so no single
# call may ask for more than that. Router calls only return a short JSON.
ANSWER_MAX_TOKENS = int(os.getenv("GROQ_ANSWER_MAX_TOKENS", "900"))
ROUTER_MAX_TOKENS = int(os.getenv("GROQ_ROUTER_MAX_TOKENS", "500"))


def make_llm(model: str | None = None, **kwargs) -> ChatGroq:
    if REASONING_FORMAT:
        kwargs.setdefault("reasoning_format", REASONING_FORMAT)
    return ChatGroq(model=model or MODEL, api_key=os.getenv("GROQ_API_KEY"), **kwargs)


_THINK = re.compile(r"<think>.*?(?:</think>|$)", re.DOTALL)


def clean(text) -> str:
    """Remove any <think>...</think> block so only the answer is kept."""
    return _THINK.sub("", text or "").strip()
