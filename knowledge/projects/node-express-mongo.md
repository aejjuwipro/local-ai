# Node Express Mongo project handoff

**Knowledge source:** `/home/an20664901/projects/node-express-mongo`
**Updated:** 2026-11-20
**Local AI RAG project:** `node-express-mongo` (`1061ec1b49284d1daf9aebe5c78fef23`)
**Purpose:** Current, secret-free architecture, API, UI, and operations reference.

## Project summary

Node Users is a multi-service account and rewards application. It has four
project-owned application services: the Node Users API, Java Registration
service, API Gateway, and Java Reward service. The expiry/reconciliation
scheduler runs inside Reward; it is not a fifth service. MongoDB, Redis, Kafka,
Mailpit, and the monitoring stack are supporting infrastructure.

The Node and Java services share MongoDB user records and a JWT signing secret.
The browser can authenticate through either implementation. Java-authenticated
sessions use the shared JWT on the dashboard and Rewards page. Point awards
are accepted only from a trusted server caller; there is no user self-award UI.

## Architecture and request routing

Browser pages are served by Node at `http://localhost:3001`. Node pages call
Node APIs directly. Java authentication and Rewards pages call the public
gateway URL configured for the browser, normally `http://localhost:3003`.
Gateway CORS is restricted to the configured web origin.

| Gateway path | Destination | Behavior |
|---|---|---|
| `/auth/**` | Java Registration service | Forward unchanged |
| `/node/**` | Node Users API | Strip `/node`, then forward |
| `/rewards/**` | Reward service | Forward unchanged |
| `/points/**` | Reward service | Forward unchanged |

Java registration events are published to Kafka and consumed by the
Registration service's notification consumer. Trusted purchase completions are
published to `points.fulfillment`; Reward consumes those events asynchronously.
Redis holds Java OTP and pending email-verification state. The API Gateway has
separate health/Actuator endpoints.

## Login and user ID lifecycle

- Node email login verifies the BCrypt password and returns a user object and
  JWT. Java email login does the same after email verification.
- Mobile OTP verification signs in an existing account or creates a new mobile
  account. Java email registration creates a permanent user only after a valid
  verification code.
- The unique user ID is the MongoDB document ID. It is generated when the
  permanent user document is first saved, not during login and not by a
  separate “Valid ID” generator. Java pending email registration is not yet a
  permanent user.
- Authenticated requests send `Authorization: Bearer <token>`. Browser tokens
  are stored in session storage.
- The mobile OTP provider is a local development mock. Its returned pass must
  never be treated as production SMS delivery.

## Points and rewards

The starter earning rule awards **10 points for each unique
`PURCHASE_COMPLETED` event**. The caller must provide the trusted
`X-Fulfillment-Key`; clients cannot choose the point amount. The API responds
`202 Accepted` when Kafka accepts the event, and the consumer applies the
credit asynchronously and idempotently by event ID.

Point lots expire after 60 days by default. Reward runs a daily 02:00 UTC
expiration/reconciliation job. Balance and redemption operations also expire
due lots before use. Users can inspect their balance, catalog, and transactions
and redeem demo offers. The demo records redemptions but does not issue real
vouchers or tickets.

## Endpoint inventory

### Node Users API

Direct base URL: `http://localhost:3001`. Through the gateway, prepend `/node`
to Node API paths.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Root response |
| `GET` | `/health/live` | Liveness |
| `GET` | `/health/ready` | Mongo-backed readiness |
| `GET` | `/metrics` | Prometheus metrics |
| `POST` | `/auth/register` | Email/password registration |
| `POST` | `/auth/login` | Email/password login |
| `POST` | `/auth/mobile/request-otp` | Request mock mobile OTP |
| `POST` | `/auth/mobile/verify-otp` | Verify OTP; sign in or register |
| `GET` | `/auth/me` | Authenticated account |
| `GET` | `/users/me` | Authenticated profile |
| `PATCH` | `/users/me` | Update profile |
| `PATCH` | `/users/me/password` | Change password |
| `POST` | `/users/me/contact-verification/request` | Request email/mobile change verification |
| `POST` | `/users/me/contact-verification/verify` | Verify and apply contact change |
| `POST` | `/items` | Create a generic item |
| `GET` | `/items` | List generic items |

### Java Registration service

Through gateway base URL `http://localhost:3003`:

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/register` | Begin email registration |
| `POST` | `/auth/email/request-verification` | Resend email verification |
| `POST` | `/auth/email/verify` | Verify email and issue JWT |
| `POST` | `/auth/login` | Email/password login |
| `POST` | `/auth/mobile/request-otp` | Request mobile verification pass |
| `POST` | `/auth/mobile/verify-otp` | Verify pass; sign in or register |

Successful verification returns the user ID and JWT. Email and mobile
verification state is one-time and expires. Error responses include validation,
authentication, duplicate-account, and cooldown statuses.

### Reward service

| Method | Path | Request/authentication | Purpose |
|---|---|---|---|
| `GET` | `/rewards` | Public | List demo offers |
| `GET` | `/points/balance` | Bearer JWT | Read current user's points |
| `GET` | `/points/transactions` | Bearer JWT | Read earned/redeemed/expired transactions |
| `POST` | `/points/fulfill` | Trusted `X-Fulfillment-Key`; event ID, user ID, event type | Queue completed-purchase event |
| `POST` | `/rewards/{rewardId}/redeem` | Bearer JWT and `Idempotency-Key` | Record an idempotent demo redemption |

The complete JSON request/response examples are in the source
[architecture/API reference](/home/an20664901/projects/node-express-mongo/docs/project-architecture-and-api.md).

## Browser screen inventory

The Node web application serves `/login`, `/registration`, `/dashboard`,
`/java-auth`, `/rewards`, and `/client-config`. Java auth UI supports email
registration/verification/login and mobile OTP sign-in/registration. The
dashboard supports profile/contact/password workflows and displays the Rewards
summary. The Rewards page shows balance, offer catalog, transactions, and
redemption; it intentionally exposes no point-award control.

Regression details and expected API statuses are in the
[Playwright regression report](/home/an20664901/projects/node-express-mongo/docs/regression-test-report.md).

## Verification and known behavior

The recorded regression run exercised Node, Java Registration, Reward,
Gateway, browser screens, Kafka fulfillment, expiry/reconciliation, and
monitoring routes. The follow-up UI run verified Java-issued JWT handoff,
Java email/mobile UI, Rewards access control, and redemption. The CI Compose
smoke test passed. See the regression report for exact cases and results.

Known behavior to preserve or review:

1. `/items` is unauthenticated and returns generic items globally; do not imply
   per-user ownership.
2. Mobile OTP pass values appear only in local mock mode; never expose real
   SMS credentials or passcodes.
3. Point awards require the trusted server key; never add a browser award
   form.
4. Demo reward redemptions are records, not external voucher delivery.
5. Do not copy `.env`, passwords, JWTs, verification codes, fulfillment keys,
   or account data into this knowledge base.

## Project files and source of truth

- Architecture and API contracts: `docs/project-architecture-and-api.md`
- Browser/API test matrix and results: `docs/regression-test-report.md`
- Setup: `docs/quickstart.md`
- Web routes: `src/app.js`
- Node API routes: `src/routes/`
- Java services and gateway: `java-registration/`
- Browser UI: `public/`
- Compose and CI smoke test: `docker-compose.yml`, `ci/`

For the sanitized conversation chronology, see
[`node-express-mongo-history.md`](node-express-mongo-history.md). For the
cross-project service/tool comparison, see
[`node-express-mongo-inventory.md`](node-express-mongo-inventory.md).
