# Copilot SDK and Local AI capability handoff

**Updated:** 2026-11-20
**Scope:** Sanitized tool, agent, and capability inventory for
`/home/an20664901/projects/node-express-mongo`. No credentials or application
secrets are included.

## Local-AI-first workflow

For each future implementation request, query the relevant Local AI project
RAG first and inspect the cited evidence. Use Copilot SDK in VS Code only when
the evidence is missing/stale or when the requested operation needs capabilities
not present in Local AI. After the work, transfer only reusable, non-secret
facts and verify retrieval against citations.

This is a documented workflow, not an automatic model-to-model handoff. Local
AI cannot invoke Copilot SDK, and Copilot does not automatically call the
Local AI API.

## History scope

The local session store exposed two matching project sessions: one from Nov
17–19 with 29 recorded user messages, and one from Nov 20 with five recorded
user messages. A cloud-history lookup for those records returned no additional
matches. The resulting history and inventory are sanitized summaries, not
verbatim transcripts and not a claim about inaccessible account history.

Private system/developer instructions, raw tool arguments, credentials, OTPs,
JWTs, and account data are excluded. See
[`projects/node-express-mongo-history.md`](projects/node-express-mongo-history.md)
for the chronology and
[`projects/node-express-mongo-inventory.md`](projects/node-express-mongo-inventory.md)
for the service/tool reconciliation.

## Tools and resources actually used

### Copilot SDK / workspace tools

Recorded tools used across the project sessions included:

- Workspace inspection and search: `view`, `rg`, and `glob`.
- Scoped edits: `apply_patch`.
- Shell execution: `bash`.
- Parallel tool invocation and deferred tool discovery:
  `multi_tool_use.parallel` and `tool_search`.
- Browser automation: Playwright page opening and `runPlaywrightCode` for
  regression checks.
- Session-history lookup: `session_store_sql`.
- Clarification workflow: `ask_user`.

### Local command-line tools

- Node.js and npm for application checks and dependency operations.
- Docker and Docker Compose for image builds, services, health, and integration
  checks.
- Java and Maven for Spring Boot build/tests.
- Git for repository state and milestone work.
- curl for local API/service probes.
- Playwright for browser workflow regression.

These are capabilities used by the assistant in the project workspace; they
are not Local AI MCP tools.

### Agent and MCP activity

- **No delegated coding/review agent was used** in the recorded Node project
  implementation work.
- **No MCP server was used** by Copilot to build the Node project.
- No GitHub MCP or web documentation tool use was recorded for these
  implementation tasks.
- Local AI's `agents/restricted-agent/test_ollama.py` is an Ollama connectivity
  test, not a coding agent.

## Local AI capabilities and current gaps

Local AI provides authenticated, project-scoped document RAG backed by SQLite,
Qdrant, Ollama, and LangGraph, plus OpenAI-compatible project chat endpoints.
Its restricted development MCP server is rooted at `~/local-ai/projects` and
provides seven read-only tools:

- `workspace_info`
- `list_files`
- `read_file`
- `search_source`
- `git_status`
- `git_diff`
- `git_log`

The restricted MCP server does not expose a general file writer, shell,
Docker/Compose, Maven, project test runner, browser/Playwright, Git commit/push,
or coding-agent execution path. Project-document RAG does not invoke that MCP
server because its shared workspace is not the uploaded project-document
evidence boundary.

The Local AI repository has no fine-tuning trainer or model-weight update path.
Ingesting documents is RAG, not training. A sanitized SFT seed dataset is
maintained separately at
[`training/node-express-mongo-sft.jsonl`](training/node-express-mongo-sft.jsonl);
it has not been used to change model weights.

## Capability matrix

| Need | Used Copilot capability | Local AI gap | Safe handling |
|---|---|---|---|
| Read/search the requested repository | `view`, `rg`, `glob` | MCP root is limited to `~/local-ai/projects` | Keep repository access scoped to the authorized workspace |
| Edit project files | `apply_patch` | No write/edit MCP tool | Use a separately authorized coding workflow |
| Build and test | Bash with Node/npm, Docker Compose, Java/Maven, Git, curl | No general shell or project test runner | Record exact test commands/results |
| Verify browser workflows | Playwright through browser tools | No browser tool documented | Do not claim browser verification without a run |
| Delegate implementation | No delegated agent used | No coding-agent execution path established | Do not infer agent availability from the `agents/` directory |
| Query and transfer project knowledge | Session history plus local project RAG | RAG is not a code executor or fine-tuning pipeline | Keep source citations and knowledge/model training distinct |

No broader MCP filesystem access or write/shell tools were added. The project
handoff is available through the existing authenticated project RAG workflow.

## Knowledge transfer and verification

Project-scoped documents are maintained under `knowledge/projects/`:

- `node-express-mongo.md`: current architecture, endpoint, and UI handoff.
- `node-express-mongo-history.md`: sanitized synthesis of the available
  conversations.
- `node-express-mongo-inventory.md`: reconciled application and Local AI
  service/tool inventories.
- `training/node-express-mongo-sft.jsonl`: curated SFT seed data only.

The project handoff is indexed in Local AI project
`node-express-mongo` (`1061ec1b49284d1daf9aebe5c78fef23`). The Local AI API
retrieval test requires `LOCAL_AI_API_KEY` and
`LOCAL_AI_NODE_PROJECT_ID`. The general tool-handoff retrieval test uses
`LOCAL_AI_KNOWLEDGE_PROJECT_ID`.

Run the opt-in retrieval checks from the Local AI repository root:

```bash
.venv/bin/python -m pytest -q tests/test_knowledge_transfer.py
```

The tests require a live Local AI API, an API key from the local secret store,
and project IDs. They verify passing evidence and citations; they do not prove
model correctness. The SFT JSONL format test is
`tests/test_project_training_dataset.py`.

The dataset is a small, curated seed, not a complete export or sufficient
training corpus. No model weights, Ollama model, or runtime settings were
changed.
