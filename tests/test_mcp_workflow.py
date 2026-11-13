import asyncio
from contextlib import asynccontextmanager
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

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_exc_info):
            return None

        async def initialize(self):
            return None

        async def list_tools(self):
            tools = [
                SimpleNamespace(
                    name=name,
                    description=f"read-only {name}",
                    inputSchema={"type": "object", "properties": {}},
                )
                for name in sorted(mcp_tools.ALLOWED_MCP_TOOLS)
            ]
            tools.append(
                SimpleNamespace(
                    name="unapproved_write",
                    description="must never be exposed",
                    inputSchema={"type": "object", "properties": {}},
                )
            )
            return SimpleNamespace(tools=tools)

        async def call_tool(self, name, arguments):
            assert name == "search_source"
            assert arguments == {"text": "calculate"}
            return SimpleNamespace(
                content=[SimpleNamespace(text="projects/demo/hello.py: demo/hello.py")],
                structuredContent=None,
                isError=False,
            )

    @asynccontextmanager
    async def fake_stdio_client(_parameters):
        yield object(), object()

    async def fake_to_thread(function, *args, **kwargs):
        return function(*args, **kwargs)

    monkeypatch.setattr(mcp_tools, "get_settings", lambda: settings)
    monkeypatch.setattr(mcp_tools, "get_ollama_client", lambda: fake_ollama)
    monkeypatch.setattr(mcp_tools, "stdio_client", fake_stdio_client)
    monkeypatch.setattr(mcp_tools, "ClientSession", lambda *_args, **_kwargs: FakeSession())
    monkeypatch.setattr(mcp_tools.asyncio, "to_thread", fake_to_thread)

    answer, tools_used = asyncio.run(mcp_tools.answer_with_mcp("question", "context"))

    assert answer == "done"
    assert tools_used == ["search_source"]
