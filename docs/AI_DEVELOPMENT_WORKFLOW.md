# Local-AI-first development workflow

## Purpose and limits

Start each implementation request by consulting the relevant Local AI project knowledge. If the answer lacks evidence or the task requires capabilities Local AI does not have, hand implementation and verification to Copilot SDK in VS Code. Afterward, transfer only non-secret, reusable knowledge back into Local AI and verify that it can retrieve it.

This is a documented workflow, not an automatic model-to-model handoff. Local AI cannot invoke Copilot SDK, and Copilot does not automatically call the Local AI API. A user or IDE workflow must explicitly perform the first Local AI query and then decide whether Copilot fallback is needed.

Local AI RAG ingestion is retrieval augmentation, not model-weight fine-tuning. Ingesting a tool description teaches the model what the tool is and when it is relevant; it does not install, grant, or execute the tool.

## Capability matrix

| Capability | Local AI platform | Copilot SDK task session |
|---|---|---|
| Project knowledge | Project-scoped document RAG, with source/evidence reporting | Workspace file inspection plus session-history lookup |
| Workspace inspection | Restricted MCP read-only tools, scoped to `~/local-ai/projects` | `view`, `rg`, `glob`, and shell reads were available and used against the requested workspace |
| File edits | No write MCP tool or arbitrary-repository editor in the current setup | `apply_patch` was used to create/edit project files |
| Commands and tests | No shell/test-runner MCP tool in the current setup | Bash ran Node/npm, Docker Compose, Git, curl, syntax checks, and integration checks |
| Browser | No browser-control tool documented in the current Local AI allowlist | Browser helpers were discoverable, but not used for this project |
| Agents | No coding-agent execution path established for this workflow | No delegated agent was used |
| MCP | Read-only `workspace_info`, `list_files`, `read_file`, `search_source`, `git_status`, `git_diff`, and `git_log` | No MCP server was used in the recorded implementation sessions |
| External resources | Local Ollama, Qdrant, SQLite, and local project documents | Project files, npm packages, and Docker images; no external web documentation was fetched |

The Local AI MCP path intentionally restricts filesystem access and excludes project-document RAG queries. Do not widen its root or add write/command tools just to make a task appear executable. If editing or running tests is necessary, use the Copilot fallback with user authorization and the repository's existing change/test controls.

## Procedure for each software task

1. **Identify the project.** Select the correct Local AI RAG project and confirm that it contains the relevant current documentation. Do not ask a project RAG to infer repository state from another project's documents.
2. **Ask Local AI first.** Query the task and ask for evidence, source documents, assumptions, and whether it has the tools needed to perform the requested work.
3. **Apply the capability gate.**
   - If the task is knowledge-only and the response is supported by relevant sources, use its answer as the first result and validate critical facts.
   - If evidence is missing, the model abstains, the source is stale, or implementation requires file edits, shell commands, Docker, tests, Git writes, or browser interaction, route that work to Copilot SDK.
   - A successful RAG answer is not proof of repository state or code correctness.
4. **Use Copilot for the missing operations.** Keep changes scoped to the user's request, inspect existing files first, run relevant tests/builds, and report any unavailable tools or resources precisely. Do not claim Local AI performed actions it cannot perform.
5. **Record the delta.** Update a non-secret knowledge document with reusable decisions, actual tools/resources used, capabilities absent from Local AI, corrections, and verification results. Distinguish tools actually invoked from tools merely available.
6. **Transfer and verify.** Upload the document to the appropriate project-scoped RAG project. Run the opt-in integration test described below and require the response to cite the transferred source with passing evidence.
7. **Protect boundaries.** Never upload credentials, `.env` files, access tokens, customer data, or sensitive code unless explicitly approved and appropriate. Do not add a writable MCP tool or broader filesystem root without a separate security review and explicit scope.

## Knowledge transfer currently recorded

The project-specific handoff is in [`knowledge/copilot-sdk-workflow.md`](../knowledge/copilot-sdk-workflow.md). It records:

- The observed Copilot SDK tools, browser automation, and command-line utilities used for the Node/Express/Mongo project.
- Which corresponding capabilities are absent from this Local AI platform.
- That no Copilot MCP server or delegated agent was used.
- Why no new MCP tool or agent was necessary or safely added.
- The current project services/endpoints/screens, sanitized conversation scope, corrections, and non-secret validation results.

The Node Express Mongo handoff and inventory are maintained in the project
RAG project, separately from the general Local AI knowledge project. The
project-scoped retrieval test checks that the current service count and
scheduler placement can be retrieved with citations. A small SFT JSONL dataset
is also maintained separately; it is not indexed as a replacement for RAG and
does not modify model weights.

## Run the transfer test

The integration test makes real project-scoped RAG queries. It is skipped in ordinary CI unless `LOCAL_AI_API_KEY` and the matching project ID environment variables are set.

```bash
LOCAL_AI_API_KEY='<local API key>' \
LOCAL_AI_KNOWLEDGE_PROJECT_ID='<project containing copilot-sdk-workflow.md>' \
LOCAL_AI_NODE_PROJECT_ID='<node-express-mongo project id>' \
.venv/bin/python -m pytest -q tests/test_knowledge_transfer.py
```

The tests pass only if the local API returns `evidence_status=passed`, cites the expected handoff source, and retrieves the Node project service/scheduler facts. The key must come from the local secret store and must not be committed or printed.
