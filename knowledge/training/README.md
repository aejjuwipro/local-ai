# Node Express Mongo SFT seed dataset

`node-express-mongo-sft.jsonl` is a small, curated supervised fine-tuning seed
dataset in generic chat `messages` JSONL format. It was derived from the two
matching project conversation records available in the local session store,
the current architecture/API document, and the Playwright regression report.
It is a sanitized summary, not a verbatim export of chats.

## Safety and completeness

- No system/developer instructions, credentials, environment values, OTPs,
  JWTs, raw tool-call arguments, or user account data are included.
- The accessible session store contained two matching project sessions; the
  cloud lookup returned no additional records. This does not claim to include
  chats that were not present in the accessible history.
- Agent/tool examples distinguish tools actually used from tools available.
- Review every example against the source documents before training.

## Training status

This file is **data only**. Local AI currently indexes knowledge with project
RAG and does not contain a fine-tuning trainer or model-weight update workflow.
The configured chat model is `qwen3.5:4b`, but no local GPU information was
available in the checked shell. No weights, Ollama model, or runtime settings
were changed.

The seven curated examples are a format/transfer smoke-test seed, not enough
data to establish model quality or justify a training run. Keep RAG as the
source of current project facts; a fine-tune can teach response style or
repeated task patterns but can become stale. Before a training run, choose a
compatible base-model revision, trainer/adapter format, compute budget, and
evaluation set, then run a held-out factuality test against the current
architecture/API source.

## Validation

Run the dataset format test from the Local AI repository root:

```bash
.venv/bin/python -m pytest -q tests/test_project_training_dataset.py
```

For knowledge retrieval, see `tests/test_knowledge_transfer.py` and the
project-specific RAG transfer test documented in
`docs/AI_DEVELOPMENT_WORKFLOW.md`.
