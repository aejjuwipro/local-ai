import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

import pytest


HANDOFF_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "copilot-sdk-workflow.md"


def test_copilot_handoff_documents_capability_boundaries():
    handoff = HANDOFF_PATH.read_text(encoding="utf-8").lower()

    assert "local-ai-first" in handoff
    assert "apply_patch" in handoff
    assert "read-only" in handoff
    assert "no mcp server was used" in handoff


@pytest.mark.skipif(
    not os.environ.get("LOCAL_AI_API_KEY") or not os.environ.get("LOCAL_AI_KNOWLEDGE_PROJECT_ID"),
    reason="requires a running Local AI API, key, and project containing the transferred document",
)
def test_local_rag_retrieves_and_cites_copilot_handoff():
    api_base = os.environ.get("LOCAL_AI_API_URL", "http://127.0.0.1:8000").rstrip("/")
    project_id = os.environ["LOCAL_AI_KNOWLEDGE_PROJECT_ID"]
    question = (
        "When should a software task fall back to Copilot, and which edit or command "
        "capabilities are missing from the current Local AI MCP tools?"
    )
    request = Request(
        f"{api_base}/api/v1/projects/{project_id}/chat",
        data=json.dumps({"question": question}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {os.environ['LOCAL_AI_API_KEY']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urlopen(request, timeout=120) as response:
        result = json.load(response)

    assert result["evidence_status"] == "passed"
    assert any(
        source["source"].endswith("copilot-sdk-workflow.md")
        for source in result["sources"]
    )
    answer = result["answer"].lower()
    assert "copilot" in answer
    assert "read-only" in answer or "write" in answer or "edit" in answer


@pytest.mark.skipif(
    not os.environ.get("LOCAL_AI_API_KEY") or not os.environ.get("LOCAL_AI_NODE_PROJECT_ID"),
    reason="requires a running Local AI API, key, and indexed Node project",
)
def test_local_rag_retrieves_and_cites_node_project_inventory():
    api_base = os.environ.get("LOCAL_AI_API_URL", "http://127.0.0.1:8000").rstrip("/")
    project_id = os.environ["LOCAL_AI_NODE_PROJECT_ID"]
    request = Request(
        f"{api_base}/api/v1/projects/{project_id}/chat",
        data=json.dumps(
            {
                "question": (
                    "How many project-owned application services are there, "
                    "and where does the points expiry scheduler run?"
                )
            }
        ).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {os.environ['LOCAL_AI_API_KEY']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urlopen(request, timeout=120) as response:
        result = json.load(response)

    assert result["evidence_status"] == "passed"
    assert any(
        source["source"] == "node-express-mongo-inventory.md"
        for source in result["sources"]
    )
    answer = result["answer"].lower()
    assert "four" in answer or "4" in answer
    assert "reward" in answer and "scheduler" in answer
