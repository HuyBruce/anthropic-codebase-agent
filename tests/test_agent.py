from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codebase_agent.agent import CodebaseAgent
from codebase_agent.config import AgentConfig


class FakeClient:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.sent = []

    def create_message(self, *, system, messages, tools):
        self.sent.append(list(messages))
        return self.responses.pop(0)


def make_agent(tmp_path, *responses):
    agent = CodebaseAgent(
        AgentConfig(api_key="sk-ant-test", model="test", workspace=tmp_path, memory_db=tmp_path / "m.sqlite3")
    )
    agent.client = FakeClient(*responses)
    return agent


def test_thinking_blocks_go_back_unchanged(tmp_path):
    first = [
        {"type": "thinking", "thinking": "", "signature": "abc"},
        {"type": "tool_use", "id": "t1", "name": "list_files", "input": {}},
    ]
    agent = make_agent(
        tmp_path,
        {"content": first, "stop_reason": "tool_use"},
        {"content": [{"type": "text", "text": "Done."}], "stop_reason": "end_turn"},
    )
    assert agent.ask("What is here?") == "Done."
    assert agent.client.sent[1][1] == {"role": "assistant", "content": first}


def test_cut_off_answer_says_so_and_leaves_no_open_tool_call(tmp_path):
    cut = [{"type": "tool_use", "id": "t1", "name": "read_file", "input": {}}]
    agent = make_agent(tmp_path, {"content": cut, "stop_reason": "max_tokens"})
    assert "AGENT_MAX_TOKENS" in agent.ask("Read it")
    assert all(m["role"] == "user" for m in agent.messages)


def test_refusal_is_reported(tmp_path):
    agent = make_agent(tmp_path, {"content": [], "stop_reason": "refusal"})
    assert "declined" in agent.ask("Do it")
