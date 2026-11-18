# Copilot SDK and Local AI capability handoff

**Updated:** 2026-11-18
**Scope:** Transferable workflow and tool capability notes from work on `/home/an20664901/projects/node-express-mongo`. No credentials or application secrets are included.
**Indexed in Local AI project:** `local-ai-dev-knowledge` (`fddf06e88a3e44df961c8dcf9c3cb661`)

## Local-AI-first rule

For each future implementation request, query the relevant Local AI project-scoped RAG first. Inspect its evidence/source and ask whether it can do the requested operation. Use Copilot SDK in VS Code only as a fallback when local evidence is absent/stale or when the work needs code editing, shell execution, Docker, tests, Git writes, or browser interaction not provided by Local AI.

This handoff is documentation for RAG. It does not fine-tune model weights, install tools, or provide an automatic handoff to Copilot. Ingesting tool knowledge does not grant tool permissions.

## Tools/resources used in the Copilot project sessions

### Workspace tool APIs actually used

- `view`: inspect project files.
- `rg` and `glob`: search symbols and list project files.
- `apply_patch`: make scoped source/documentation edits.
- `bash`: run local CLI commands.
- `multi_tool_use.parallel`: run independent inspections/checks in parallel.
- `tool_search`: discover deferred browser capabilities; browser automation was not subsequently used.
- `session_store_sql`: inspect session/model usage metadata.
- `task_complete`: record completion.

### Command-line tools actually used

- Node.js: JavaScript syntax checks and local HTTP/API integration checks.
- npm: dependency and lockfile operations.
- Docker and Docker Compose: image builds, service lifecycle, logs, status, and config validation.
- Git: initialize repository, inspect state, stage changes, and create milestone commits.
- curl: local service accessibility probes.
- Basic shell utilities including `find`, `awk`, `cmp`, `diff`, `head`, `ls`, `cp`, and `rm`.

The project also used its existing npm dependencies (`express`, `mongoose`, `bcryptjs`, `jsonwebtoken`) and Docker images (`node:22-alpine`, `mongo:latest`, `mongo-express:latest`). Registry access was used for package/image builds. No web pages or external documentation were fetched, and no secret values were transferred.

### Tools/agents actually used

- No MCP server was used in the Copilot implementation sessions.
- No subagent or delegated coding agent was used.
- The Copilot session had scoped local file-edit and command execution tools; these are not MCP servers and are not configured in Local AI.

## What Local AI currently has

Local AI has project-scoped document ingestion and RAG through its authenticated project API, plus a restricted MCP server with read-only tools:

- `workspace_info`
- `list_files`
- `read_file`
- `search_source`
- `git_status`
- `git_diff`
- `git_log`

The MCP workspace is `~/local-ai/projects`. These tools cannot write files, execute arbitrary shell commands, run project tests, build Docker images, or inspect arbitrary repositories outside that workspace. Project-document RAG does not invoke those MCP tools.

## Capability gaps and policy

| Need | Copilot capability used | Local AI gap | Safe handling |
|---|---|---|---|
| Read/edit files in the requested repository | `view`, `rg`, `glob`, `apply_patch` | MCP reads are restricted to `~/local-ai/projects`; no write/edit tool | Use Copilot for authorized changes; transfer non-secret results back as documents |
| Run project checks | Bash with Node/npm, Docker Compose, Git, curl | No shell or test runner tool | Use Copilot/local terminal; record exact checks and results |
| Browser interaction | None used in these tasks | No browser tool documented | Do not claim browser validation unless separately configured and used |
| Delegate implementation | None used | No coding-agent workflow used | No agent transfer needed |
| Connect to an MCP server | None used by Copilot | Local AI has its own restricted MCP server | Do not add or widen MCP access unless a specific requirement and security review justify it |

Do not treat a RAG answer as code execution. Do not widen MCP filesystem access or add write/shell tools based only on documentation. Such capabilities require a separately scoped authorization/approval design.

## Project knowledge transferred

The related Node/Express/Mongo project handoff is indexed separately in Local AI project `node-express-mongo`. It covers architecture, routes, ports, OTP limits, Git milestones, environment setup, and corrections:

- Missing `JWT_SECRET` caused the app to restart; require at least 32 bytes and keep the secret local.
- Mongo Express listens on container port 8081; publish host 8082 to container 8081.
- Host dependency installation failed with `EACCES`; Docker image build installed runtime packages.
- `/` API health does not prove `/login` or `/registration` UI routes work.
- Check MongoDB and server startup logs, not just whether a host TCP port is open.
- Mobile OTP is mock-only; never return a real SMS passcode to clients.

The local-first process, tool boundary, and fallback instructions are also documented in [`docs/AI_DEVELOPMENT_WORKFLOW.md`](../docs/AI_DEVELOPMENT_WORKFLOW.md).

## Transfer verification

An opt-in test queries the project RAG and checks that a passing evidence response cites this document and recalls the fallback/tool-boundary information. Set `LOCAL_AI_KNOWLEDGE_PROJECT_ID` to the project containing this file and `LOCAL_AI_API_KEY` from the local secret store, then run:

```bash
.venv/bin/python -m pytest -q tests/test_knowledge_transfer.py
```

On 2026-11-18 the first local-AI-first query cited `knowledge/local-ai-chat-history.md` and returned `evidence_status=passed`; it correctly reported read-only MCP tools and the lack of arbitrary repository editing/test execution, but had no evidence about knowledge-transfer verification. After adding and indexing this handoff, the opt-in retrieval test passed and the RAG query cited this document.
