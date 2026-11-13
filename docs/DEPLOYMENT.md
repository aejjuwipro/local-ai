# Deployment to another machine

This deployment path packages the API and Qdrant in Docker while Ollama remains a service on the host. It is separate from the existing local `docker-compose.yml`, which continues to run only the current Qdrant service.

## Build or publish an API image

### Local image build

From the repository root:

```bash
docker build -t local-ai-api:local .
```

### GitHub Container Registry release

After the repository is pushed to GitHub and Actions/package permissions are enabled, push a semantic version tag such as `v0.1.0`. The CI workflow runs tests and builds the image; the publish workflow creates `ghcr.io/<owner>/<repository>` tags based on that release. The publish job uses the repository's `GITHUB_TOKEN`; it does not need a registry password stored in source.

The release workflow currently publishes `linux/amd64`. A multi-architecture target can be added when a non-amd64 deployment host is selected and tested.

## Prepare the deployment host

The host needs Docker Engine/Compose, an Ollama service with the configured chat and embedding models, and a private runtime environment file. Keep its API and Qdrant keys out of Git and deployment logs. The same `QDRANT_API_KEY` is supplied to Qdrant and the API by Compose.

Configure these environment variables in `.env` on the deployment host:

- `LOCAL_AI_API_KEY` — API bearer key.
- `QDRANT_API_KEY` — Qdrant service key.
- `LOCAL_AI_API_IMAGE` — `local-ai-api:local` for a local build or the GHCR image and release tag.
- `OLLAMA_BASE_URL` — Ollama host URL, defaulting to `http://host.docker.internal:11434`.
- `QDRANT_IMAGE` — set a tested, pinned Qdrant version or digest for repeatable deployments; the Compose fallback is `qdrant/qdrant:latest`.
- Optional `LOCAL_AI_API_BIND` and `QDRANT_BIND_ADDRESS` — host interface for local port bindings; defaults bind to loopback.

Create the `.env` file using your secret manager or secure editor and restrict its permissions. Do not add actual key values to this guide, a shell transcript, or the repository.

## Start the stack

For a locally built image, run `docker build -t local-ai-api:local .` first. For GHCR, authenticate to the registry on the host if the package is private, then set `LOCAL_AI_API_IMAGE` to the release image.

For a GHCR release image, pull and start from the repository root:

```bash
docker compose --env-file .env -f deploy/compose.yaml pull
docker compose --env-file .env -f deploy/compose.yaml up -d
```

If you are using a local image, `pull` is unnecessary; run `docker compose --env-file .env -f deploy/compose.yaml up -d` after building. Check status and API health:

```bash
docker compose --env-file .env -f deploy/compose.yaml ps
curl http://localhost:8000/api/v1/health
curl http://localhost:8000/api/v1/ready
```

The API's SQLite manifest and uploaded originals use the persistent `local_ai_data` volume. Qdrant uses the persistent `qdrant_data` volume. Back up both volumes as part of the deployment's data recovery plan.

## Connect Open WebUI

When Open WebUI is another Docker container on this same Docker host, attach it to the deployment network once:

```bash
docker network connect local-ai-net open-webui
```

In Open WebUI, set the OpenAI-compatible base URL to `http://api:8000/v1` and use the configured `LOCAL_AI_API_KEY`. The container name in the command may differ on your host; check it with `docker ps` and substitute the actual Open WebUI container name. If it is already connected to `local-ai-net`, do not connect it again.

The deployment API port is bound to host loopback by default for Swagger and local checks. Open WebUI reaches it through the private Docker network. If Open WebUI is on a different host, do not simply expose the API port publicly: use a private network or TLS reverse proxy, restrict source access, and configure the required bearer key first.

## Updates and rollback

For a release update, set `LOCAL_AI_API_IMAGE` to the new version tag, then run `pull` and `up -d`. To roll back, set the prior image tag and repeat. Qdrant and project data remain in persistent volumes across API container replacements. Back up project data before release changes.

## Current delivery limits

- CI workflows are committed locally, but they will not run until this repository is pushed to a GitHub remote.
- The release workflow publishes an API container. It does not SSH into or change an unknown deployment machine.
- Open WebUI setup is manual because existing containers and network names vary by machine.
- Ollama model downloads and GPU configuration remain host responsibilities.
- Deployment secrets and persistent data must be configured and backed up by the operator.

For service metrics and a repeatable API/RAG latency report, see the [operations guide](OPERATIONS.md).
