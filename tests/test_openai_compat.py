import asyncio

from app.api import openai_compat


def test_model_list_exposes_one_model_per_project(monkeypatch):
    project = {"project_id": "a" * 32, "name": "Project Alpha"}

    class FakeRepository:
        def list_projects(self):
            return [project]

    monkeypatch.setattr(openai_compat, "_repository", lambda: FakeRepository())
    response = openai_compat.list_models()

    assert response["data"][0]["id"] == openai_compat.project_model_id(project)
    assert response["data"][0]["name"] == "Project Alpha"


def test_chat_completions_maps_openai_messages_to_one_project(monkeypatch):
    captured = {}
    project = {"project_id": "a" * 32, "name": "Alpha"}

    class FakeRepository:
        def get_project(self, project_id):
            return project if project_id == project["project_id"] else None

        def get_indexed_versions(self, _project_id):
            return [{"document_id": "doc-1", "version_id": "v1"}]

    class FakeGraph:
        async def ainvoke(self, state):
            captured.update(state)
            return {
                "answer": "grounded answer",
                "sources": [{"source": "brief.md", "document_id": "doc-1"}],
                "evidence": [{"evidence_id": "doc-1:v1:0"}],
                "evidence_status": "passed",
                "mcp_tools_used": [],
                "langchain_methods_used": ["OllamaEmbeddings.embed_query"],
            }

    fake_graph = FakeGraph()

    async def invoke(state):
        return await fake_graph.ainvoke(state)

    monkeypatch.setattr(openai_compat, "_repository", lambda: FakeRepository())
    monkeypatch.setattr(openai_compat, "invoke_project_rag", invoke)
    request = openai_compat.ChatCompletionRequest(
        model=openai_compat.project_model_id(project),
        messages=[
            {"role": "system", "content": "Be concise."},
            {"role": "user", "content": "First question"},
            {"role": "assistant", "content": "First answer"},
            {"role": "user", "content": "Follow up"},
        ],
    )

    response = asyncio.run(openai_compat.chat_completions(request))

    assert response["object"] == "chat.completion"
    assert response["choices"][0]["message"]["content"] == "grounded answer"
    assert "First answer" in captured["question"]
    assert captured["system_prompt"] == "Be concise."
    assert captured["project_id"] == project["project_id"]
    assert response["local_ai"]["sources"][0]["source"] == "brief.md"


def test_chat_completions_streams_completion_events(monkeypatch):
    project = {"project_id": "b" * 32, "name": "Beta"}

    class FakeRepository:
        def get_project(self, _project_id):
            return project

        def get_indexed_versions(self, _project_id):
            return [{"document_id": "doc-1", "version_id": "v1"}]

    class FakeGraph:
        async def ainvoke(self, state):
            return {
                "answer": "streamed as one completed chunk",
                "sources": [],
                "evidence": [],
                "evidence_status": "no_documents",
                "mcp_tools_used": [],
                "langchain_methods_used": [],
            }

    fake_graph = FakeGraph()

    async def invoke(state):
        return await fake_graph.ainvoke(state)

    monkeypatch.setattr(openai_compat, "_repository", lambda: FakeRepository())
    monkeypatch.setattr(openai_compat, "invoke_project_rag", invoke)
    request = openai_compat.ChatCompletionRequest(
        model=openai_compat.project_model_id(project),
        messages=[{"role": "user", "content": "Question"}],
        stream=True,
    )
    response = asyncio.run(openai_compat.chat_completions(request))

    async def collect():
        return "".join([chunk async for chunk in response.body_iterator])

    body = asyncio.run(collect())
    assert response.media_type == "text/event-stream"
    assert "streamed as one completed chunk" in body
    assert "data: [DONE]" in body
