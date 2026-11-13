# M2 report: portable container and release delivery

- Date: 2026-11-13
- Milestone: M2 from [engineering roadmap](../ENGINEERING_ROADMAP.md)
- Commit: `feat(deploy): add portable API image and GHCR release pipeline` (this milestone)

## Changes

- Added a Python 3.13 API Dockerfile that runs as a non-root user and has an HTTP health check.
- Added `.dockerignore` rules to prevent `.env`, Qdrant files, documents, virtual environments, and tests from entering the image build context.
- Added `deploy/compose.yaml` as a deployment stack separate from the current local Compose setup. API and Qdrant use a private Docker network; API metadata and uploaded originals plus Qdrant data use persistent named volumes.
- Added CI image build validation and a tag-triggered GHCR image publishing workflow for `linux/amd64` releases.
- Added a deployment guide for another host, persistent data, runtime-only secrets, Open WebUI network connection, release updates, and rollback.

## Verification

| Check | Result |
|---|---|
| Deployment Compose interpolation/syntax via `docker compose config --quiet` with disposable placeholders | Passed |
| Python syntax compilation | Passed |
| `git diff --check` | Passed |
| Local Docker image build | Not run: workspace cannot access `/var/run/docker.sock` |
| GitHub CI image build and GHCR publication | Not run: this checkout has no Git remote |

## Delivery boundaries

The workflow publishes images after semantic version tags are pushed to GitHub, but it does not deploy to a machine over SSH. There is no deployment host or credential configured. The default Compose Qdrant image uses `latest`; deployment operators should set `QDRANT_IMAGE` to a tested pinned tag or digest. Release images currently target amd64 only.
