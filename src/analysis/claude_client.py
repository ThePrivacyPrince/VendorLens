"""Anthropic Claude API client for VendorLens.

Implements the LLM provider interface against Anthropic's Messages API.
Other modules should NOT import from this file directly — instead
import from src.analysis.llm, which dispatches to the configured
backend (Claude in V1, Ollama in V2).

This separation lets VendorLens swap LLM providers via a config flag
without changes to business logic. Critical for fintech production
deployment, where some assessment workloads cannot egress to cloud
LLM providers.
"""
import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv


# Load .env from project root if present
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

DEFAULT_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5")


def _get_client() -> Anthropic:
    """Return an authenticated Anthropic client.

    Reads ANTHROPIC_API_KEY from environment. Raises a clear error
    if the key is missing rather than letting Anthropic raise a
    cryptic auth error later.
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Copy .env.example to .env "
            "and add your key from console.anthropic.com."
        )
    return Anthropic(api_key=api_key)


def ask_claude(
    prompt: str,
    *,
    system: str = None,
    max_tokens: int = 2048,
    model: str = DEFAULT_MODEL,
) -> str:
    """Send a single-turn prompt to Claude and return the text response.

    Simplest possible interface — input string, output string. Business
    logic should call ask_llm() in src/analysis/llm.py rather than this
    function directly, so the backend remains swappable.
    """
    client = _get_client()
    messages = [{"role": "user", "content": prompt}]
    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    if system:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)

    # Concatenate any text blocks in the response
    text_blocks = [
        block.text for block in response.content
        if hasattr(block, "text")
    ]
    return "\n".join(text_blocks)
