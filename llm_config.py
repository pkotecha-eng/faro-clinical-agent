"""The one place model IDs and LLM clients are set up. Check retirement dates at
https://platform.claude.com/docs/en/about-claude/model-deprecations
"""

import os

from crewai import LLM
from crewai.llms.base_llm import BaseLLM
from crewai.llms.providers.anthropic.completion import AnthropicCompletion

SONNET_MODEL = "claude-sonnet-5-5"  # eligibility assessor, report writer
HAIKU_MODEL = "claude-haiku-5-5"  # trial and literature retrieval

# These models think by default, and thinking counts toward max_tokens.
# CrewAI's default of 4096 is too tight for thinking plus a full report.
MAX_TOKENS = 16000

# The only hosts the Anthropic API key and patient details may be sent to.
ALLOWED_LLM_HOSTS = frozenset({"api.anthropic.com"})


def require_allowed_host(llm: BaseLLM) -> None:
    """Raise unless this LLM will call an allowed host over HTTPS. Sends nothing."""
    if not isinstance(llm, AnthropicCompletion):
        raise RuntimeError(f"{llm.model!r} was routed to {type(llm).__name__}, not the Anthropic client")
    # CrewAI internal: the client is None when no API key was available.
    client = llm._client
    if client is None:
        raise RuntimeError("No Anthropic client was created. Is ANTHROPIC_API_KEY set?")
    url = client.base_url
    if url.scheme != "https" or url.host not in ALLOWED_LLM_HOSTS:
        raise RuntimeError(f"Refusing to use LLM host {url.scheme}://{url.host}. Check ANTHROPIC_BASE_URL.")


def build_llm(model: str) -> BaseLLM:
    # The "anthropic/" prefix is required: CrewAI 1.14.2 sends bare model names
    # it doesn't know to OpenAI, along with the API key.
    llm = LLM(
        model=f"anthropic/{model}",
        max_tokens=MAX_TOKENS,
        api_key=os.environ.get("ANTHROPIC_API_KEY"),
    )
    require_allowed_host(llm)
    return llm
