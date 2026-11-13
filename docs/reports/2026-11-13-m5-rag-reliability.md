# M5 milestone report: RAG evidence verification reliability

**Date:** 2026-11-13  
**Scope:** Resolve live evidence-verification failures in direct project chat and the OpenAI-compatible chat endpoints.  
**Status:** Code and live checks pass on the active API process on port 8000.

## Cause

The configured Qwen 3.5 4B model was running CPU-only (Ollama reported zero VRAM use). Retrieval returned five full candidate passages. The old structured verifier asked the model to repeat each long evidence ID along with two boolean decisions. That request exceeded a bounded 45-second diagnostic; a direct call timed out. A bounded token cap could also end before the JSON was complete. The API correctly failed closed as `verification_failed`, but both chat routes therefore returned abstentions instead of useful answers.

## Changes

- Added settings for the evidence candidate limit, evidence output token cap, and answer output token cap (defaults: 3 passages, 128 verifier tokens, 512 answer tokens).
- Changed the verifier response to compact integer passage indexes. The application maps only valid, in-range integer indexes back to its original evidence records; boolean indexes and unknown indexes are rejected.
- Kept each selected passage complete so the prompt-injection and direct-support checks still inspect the entire retrieved chunk.
- Disabled model thinking for verifier and direct-answer calls, set deterministic temperature, and bounded generated tokens. Ollama documents the `think` request parameter for controlling reasoning behavior; see [Ollama thinking documentation](https://github.com/ollama/ollama/blob/main/docs/capabilities/thinking.mdx).
- Added safe server-side logging of the verifier exception class only; no query, passage, response, key, or exception message is logged.
- Preserved the existing fail-closed behavior, mandatory project/current-version retrieval filters, and source/evidence attribution.

## Verification

- Full unit suite: **43 passed**.
- `compileall` and `git diff --check`: passed.
- Live direct project-chat route on port 8000: HTTP 200, `evidence_status=passed`, one source.
- Live OpenAI-compatible non-streaming route on port 8000: HTTP 200, `evidence_status=passed`, one source, correct project ID.
- Live OpenAI-compatible streaming route on port 8000: HTTP 200, emitted `[DONE]`, `evidence_status=passed`, one source.
- The existing API uses Uvicorn reload and picked up the source changes. A temporary verification API on port 8001 was stopped after its tests.
- The compact three-passage structured verifier produced valid JSON in about 16 seconds on the observed CPU-only environment.
- Ruff was not available in the local environment and was not installed. Jenkins installs Ruff from `requirements-dev.txt` in CI.

## Tools and workflow changes

- **MCP tools changed:** none. Project-document RAG still invokes no MCP tools.
- **LangChain methods changed:** none. `OllamaEmbeddings.embed_query` and Qdrant scoped retrieval remain unchanged.
- **LangGraph changes:** same retrieve → verify → answer graph; bounded local classification and answer settings are applied in those nodes.
- **API routes changed:** no route contract changes. Both direct project chat and OpenAI-compatible chat share this graph and now passed live checks on updated code.

## Remaining work

- Confirm the Open WebUI container reaches the restarted API and verify a browser query with source attribution.
- Record a deployment-hardware latency baseline; CPU-only inference still takes measurable time and varies by host/model.
- The full Jenkins deployment/monitoring pipeline remains the next separate milestone; its deploy target and credentials are not configured.
