from pathlib import Path

import pytest
from crewai import LLM
from crewai.llms.providers.anthropic.completion import AnthropicCompletion

import agents
import llm_config

ROOT = Path(__file__).resolve().parents[1]


def test_agents_use_the_configured_models() -> None:
    trial_scout, literature, assessor, synthesizer = agents.create_agents()
    for agent, model in (
        (trial_scout, llm_config.HAIKU_MODEL),
        (literature, llm_config.HAIKU_MODEL),
        (assessor, llm_config.SONNET_MODEL),
        (synthesizer, llm_config.SONNET_MODEL),
    ):
        # The class matters: an unknown name can route to OpenAI with the Anthropic key.
        assert isinstance(agent.llm, AnthropicCompletion)
        assert agent.llm.model == model
        assert agent.llm.max_tokens == llm_config.MAX_TOKENS


def test_model_ids_are_only_set_in_llm_config() -> None:
    offenders = [
        path.name
        for path in [*ROOT.glob("*.py"), *ROOT.glob("eval/*.py")]
        if path.name != "llm_config.py" and "claude-" in path.read_text(encoding="utf-8")
    ]
    assert offenders == []


@pytest.mark.parametrize(
    "base_url",
    ["https://api.openai.com/v1", "http://api.anthropic.com", "https://api.anthropic.com.example.net"],
)
def test_other_hosts_are_refused(monkeypatch: pytest.MonkeyPatch, base_url: str) -> None:
    monkeypatch.setenv("ANTHROPIC_BASE_URL", base_url)
    with pytest.raises(RuntimeError, match="Refusing to use LLM host"):
        llm_config.build_llm(llm_config.SONNET_MODEL)


def test_non_anthropic_client_is_refused() -> None:
    misrouted = LLM(model=llm_config.SONNET_MODEL, api_key="test-dummy-key")  # no prefix
    with pytest.raises(RuntimeError, match="not the Anthropic client"):
        llm_config.require_allowed_host(misrouted)
