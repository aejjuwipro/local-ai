# Node Express Mongo project handoff

**Knowledge source:** `/home/an20664901/projects/node-express-mongo`
**Updated:** 2026-11-18
**Local AI RAG project ID:** `1061ec1b49284d1daf9aebe5c78fef23`
**Purpose:** Project-scoped reference for Local AI retrieval. This document contains no application secrets.

## What the project does

Node Users is a Node.js/Express and MongoDB user application. It has email/password registration and login, mobile OTP registration/login using a development-only mock provider, authenticated profile read/update endpoints, and browser pages at `/login` and `/registration`.

The mobile OTP provider is not an SMS gateway: it returns a six-digit pass in the development API response. Never use this behavior in production or return a real SMS OTP to a client.

## Architecture

- `server.js`: startup entrypoint; connects to MongoDB, then starts Express.
- `src/config/environment.js`: validates `PORT`, `JWT_SECRET`, and `OTP_PROVIDER`; reads the Mongo URI.
- `src/infrastructure/database.js`: MongoDB connection and user/OTP index setup.
- `src/infrastructure/otp-service.js`: mock OTP delivery adapter, intended to be replaced by a real provider.
- `src/models/`: Mongoose models for users, OTP challenges, and items.
- `src/middleware/require-auth.js`: JWT bearer authentication.
- `src/routes/`: auth, user profile, and item endpoints.
- `src/utils/auth.js`: safe user response, JWT creation, and auth response.
- `src/app.js`: Express middleware, static files, UI paths, route mounts, and error handler.
- `public/`: HTML, CSS, and JavaScript for the login and registration UI.
- `docker-compose.yml`: app, MongoDB, and Mongo Express services.
- `docs/`: quickstart, SDLC, and milestone/correction history.

## Important endpoints and ports

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | API liveness message |
| `GET` | `/login` | Browser login page |
| `GET` | `/registration` | Browser registration page |
| `POST` | `/auth/register` | Email/password registration |
| `POST` | `/auth/login` | Email/password login |
| `POST` | `/auth/mobile/request-otp` | Request mock OTP for an E.164 mobile number |
| `POST` | `/auth/mobile/verify-otp` | Verify OTP and register/sign in by mobile |
| `GET` | `/auth/me` | Authenticated account |
| `GET` | `/users/me` | Authenticated profile |
| `PATCH` | `/users/me` | Update authenticated user's name |

Compose port mappings: Express `3001:3001`; MongoDB `27017:27017`; Mongo Express host `8082` to container listener `8081`. The app connects to the MongoDB service using hostname `mongo`, not `localhost`.

Auth responses include a JWT. Protected endpoints require `Authorization: Bearer <token>`. The browser UI keeps the token in session storage.

OTP numbers must be in E.164 format. Challenges expire after five minutes, have a 60-second resend cooldown and five verification attempts, and are consumed on success. The pass is stored as a keyed hash.

## Environment and secret handling

Required runtime settings include `JWT_SECRET` (at least 32 bytes). Compose also reads MongoDB/Mongo Express credentials and `OTP_PROVIDER=mock` from `.env`. Use `.env.example` only as a template; do not copy secret values into this document, RAG prompts, Git, logs, or generated examples. `.env` is ignored by Git and excluded from the Docker build context.

## Milestones

The project Git history records:

- `e6bf414` — email registration and login
- `6af2fab` — Mongo Express host/container port correction
- `ed43277` — mobile OTP and profile management
- `cfd233d` — browser login and registration UI
- `b40106a` — application/infrastructure separation
- `adb519f` — README, quickstart, SDLC, and milestone documentation

The project `README.md`, `docs/quickstart.md`, `docs/project-sdlc.md`, and `docs/milestones.md` are the source documents for this handoff. The milestone document records known failures and fixes.

## Corrections that must not be repeated

1. **Missing JWT secret:** the app restarted without a valid `JWT_SECRET`. Keep a local secret of at least 32 bytes in `.env`; never commit or disclose it.
2. **Host `node_modules` permission failure:** a host dependency install failed with `EACCES`. The Docker image build installed runtime dependencies. Do not repair this by changing ownership of an unknown existing `node_modules` tree.
3. **Mongo Express port mismatch:** the process listens on container port `8081`, not `8082`; keep the mapping `8082:8081`.
4. **API health is not UI health:** test `/login`, `/registration`, and their static assets separately; a working `/` response does not imply the UI routes are wired.
5. **Startup readiness:** the app must connect to MongoDB and prepare indexes before it listens. Confirm both startup log messages, not just an open host port.
6. **Expected authorization responses:** `/auth/me` without a bearer token returns `401`; Mongo Express also requires basic auth. These are not port failures.
7. **OTP is mock-only:** do not carry the passcode-return behavior into a real SMS provider.
8. **Database indexes/data:** mobile-only accounts require a sparse email index. Preserve the existing Mongo volume when changing indexes; do not delete data to clear an application error.

## Development and verification

From the project root:

```sh
docker compose up -d --build
docker compose ps
docker compose logs --tail=50 app
node --check server.js
find src public -type f -name '*.js' -exec node --check '{}' \;
docker compose config --quiet
```

For code changes, smoke-test `/`, `/login`, `/registration`, changed auth endpoints, and authenticated `/users/me`. Test invalid inputs and OTP replay/expiry behavior when changing OTP logic. Run the end-to-end app in Docker on port `3001`.

## Tool and assistant provenance

The application work was performed using the Copilot SDK assistant in VS Code. The session usage record identified `gpt-6-luna`. No delegated agents or MCP servers were used to implement this application. Local workspace operations included file inspection/editing tools and Bash commands for Node.js, npm, Docker Compose, Git, and curl.

The Local AI platform already has read-only workspace MCP tools (`workspace_info`, `list_files`, `read_file`, `search_source`, `git_status`, `git_diff`, and `git_log`) scoped to `/home/an20664901/local-ai/projects`. The Node application repository is outside that allowlist. Do not widen the MCP workspace root just to ingest this project; use its project-scoped document RAG workflow instead. No additional MCP tools or agent definitions are required for this transfer.

## Transfer semantics and known limitation

This handoff is an indexed document for retrieval; it does not fine-tune or change local model weights. Ask questions in the new Node Express Mongo RAG project and verify answers against citations. The RAG service's evidence gate is a model-based safeguard, not a proof of correctness.
