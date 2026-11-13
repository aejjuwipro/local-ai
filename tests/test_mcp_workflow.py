import asyncio
from pathlib import Path
from types import SimpleNamespace

from ollama import Message

from app.workflows import mcp_tools


def test_mcp_tools_are_discovered_and_allowlisted(monkeypatch):
    project_root = Path(__file__).resolve().parents[1]
    settings = SimpleNamespace(
        mcp_server_path=project_root / "mcp-servers" / "restricted-dev" / "server.py",
        ollama_chat_model="test-model",
    )

    class FakeOllama:
        def __init__(self):
            self.turns = 0

        def chat(self, **kwargs):
            names = {tool["function"]["name"] for tool in kwargs["tools"]}
            assert names == mcp_tools.ALLOWED_MCP_TOOLS
            self.turns += 1
            if self.turns == 1:
                call = Message.ToolCall(
                    function=Message.ToolCall.Function(
                        name="search_source",
                        arguments={"text": "calculate"},
                    )
                )
                return SimpleNamespace(
                    message=Message(role="assistant", tool_calls=[call])
                )
            assert "demo/hello.py" in kwargs["messages"][-1].content
            return SimpleNamespace(
                message=Message(role="assistant", content="done", tool_calls=[])
            )

    fake_ollama = FakeOllama()
    monkeypatch.setattr(mcp_tools, "get_settings", lambda: settings)
    monkeypatch.setattr(mcp_tools, "get_ollama_client", lambda: fake_ollama)

    answer, tools_used = asyncio.run(mcp_tools.answer_with_mcp("question", "context"))

    assert answer == "done"
    assert tools_used == ["search_source"]
