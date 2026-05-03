"""LLM backend dispatcher for VendorLens.

This is the SOLE entry point business logic should use to talk to an
LLM. It dispatches to the configured backend based on the
VENDORLENS_LLM_BACKEND environment variable.

V1 supports: "claude" (Anthropic Claude API)
V2 will add: "ollama" (local on-prem inference)

The contract is intentionally minimal — single-turn prompt in,
text response out. More complex interaction patterns (streaming,
tool use, multi-turn) can be added later without breaking this
interface.
"""
import os

from src.analysis.claude_client import ask_claude


def ask_llm(
    prompt: str,
    *,
    system: str = None,
    max_tokens: int = 2048,
) -> str:
    """Send a single-turn prompt to the configured LLM backend.

    Args:
        prompt: The user-role message content.
        system: Optional system prompt for instruction.
        max_tokens: Cap on response length.

    Returns:
        The text response from the LLM, with any leading/trailing
        whitespace preserved (callers should strip if needed).

    Raises:
        RuntimeError: If the configured backend is not implemented or
        the backend's prerequisites (API key, model availability)
        are not met.
    """
    backend = os.getenv("VENDORLENS_LLM_BACKEND", "claude").lower()

    if backend == "claude":
        return ask_claude(prompt, system=system, max_tokens=max_tokens)
    elif backend == "ollama":
        # V2 implementation — not yet wired
        raise RuntimeError(
            "Ollama backend is planned for V2 but not yet implemented. "
            "Set VENDORLENS_LLM_BACKEND=claude in .env."
        )
    else:
        raise RuntimeError(
            f"Unknown LLM backend: {backend!r}. "
            f"Supported: 'claude' (V1), 'ollama' (V2)."
        )
