import json
from pathlib import Path


DATASET = (
    Path(__file__).resolve().parents[1]
    / "knowledge"
    / "training"
    / "node-express-mongo-sft.jsonl"
)


def test_node_project_sft_dataset_uses_chat_messages():
    examples = [
        json.loads(line)
        for line in DATASET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    assert examples
    for example in examples:
        messages = example["messages"]
        assert [message["role"] for message in messages] == ["user", "assistant"]
        assert all(message["content"].strip() for message in messages)
