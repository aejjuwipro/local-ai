# Reusable Jenkins CI/CD

This deployment gives this project and future repositories a shared Jenkins controller, a labeled Python 3.13 build agent, and a separate TLS-protected Docker-in-Docker daemon. Keep these services in a dedicated Docker Compose project; do not add them to the Local AI application Compose stack.

The controller image is the official Jenkins LTS image. Jenkins recommends running builds on agents instead of the built-in controller node because build scripts execute with the agent's privileges. This setup follows that isolation boundary. The Docker build daemon is privileged, so only run trusted repositories/jobs on this shared agent and review Jenkins users, folder permissions, and credentials. See [Jenkins controller isolation](https://www.jenkins.io/doc/book/security/controller-isolation/) and [securing builds](https://www.jenkins.io/doc/book/security/securing-builds/).

## Services and boundaries

| Service | Purpose | Exposure |
|---|---|---|
| `jenkins` | Shared web UI, job configuration, credentials, build history | `127.0.0.1:8081` by default; persistent `jenkins_home` volume |
| `agent` | Python 3.13, Java 21, Git, Docker CLI, executes labeled pipelines | Private Compose network; WebSocket connection to controller |
| `docker` | Disposable Docker 29 build daemon for image build/push | TLS on private Compose network only; no host port and no host socket |

The agent label is `python-3.13-docker`. Its default executor count should be one because its workspace and Docker daemon are shared. A single Jenkins controller and agent are a practical personal/small-team setup, not a multi-tenant isolation boundary. Use separate agents/daemons for projects with different trust levels.

## Start the controller

From the repository root in WSL:

```bash
docker compose -f deploy/jenkins/compose.yaml up -d jenkins
docker compose -f deploy/jenkins/compose.yaml ps
```

Open <http://localhost:8081>. Complete the Jenkins unlock and first-user screens in the browser. If Jenkins asks for the initial administrator password, retrieve it locally using the instructions Jenkins displays; do not paste it into chat, a commit, or a report. Install the suggested plugins, ensuring Pipeline, Git, and Credentials Binding support are present. Configure Jenkins with authentication and authorization before exposing it beyond loopback. For remote access, use a trusted TLS reverse proxy and set `JENKINS_HTTP_BIND` only as appropriate for that network.

Jenkins data, installed plugins, credentials, and jobs persist in the named `jenkins_home` volume. Back up the volume using a Jenkins-consistent backup procedure before upgrades or migration. Pin the controller image to an approved tested LTS version/digest when establishing a production upgrade policy.

## Register the shared build agent

1. In Jenkins, open **Manage Jenkins → Nodes → New Node**.
2. Name it `shared-python-docker`; select a permanent agent.
3. Set remote root to `/home/jenkins/agent`, label to `python-3.13-docker`, and executors to `1`.
4. Select **Launch agents via WebSocket** / inbound connection mode. Do not enable controller executors: set the built-in node's executors to `0`.
5. Save, then copy the agent's secret directly into your local, untracked runtime environment. Do not include it in a checked-in Compose file or send it in logs.

Create a local `deploy/jenkins/.env` (ignored by Git) with:

```dotenv
JENKINS_AGENT_NAME=shared-python-docker
JENKINS_AGENT_SECRET=<paste-the-agent-secret-locally>
JENKINS_HTTP_PORT=8081
```

Start the agent and its private build daemon:

```bash
docker compose --env-file deploy/jenkins/.env -f deploy/jenkins/compose.yaml \
  --profile build-agent up -d --build
docker compose --env-file deploy/jenkins/.env -f deploy/jenkins/compose.yaml \
  --profile build-agent ps
```

Confirm the node is online in Jenkins. The profile keeps the privileged Docker daemon and agent out of the initial controller-only startup. `JENKINS_AGENT_SECRET` is passed only to the agent container; it is not stored in the repository image. Avoid printing expanded Compose configuration because it may include the runtime secret.

## Connect a repository

The repository must be available from the agent over Git/SCM. Configure a Jenkins Multibranch Pipeline (recommended for branch and tag discovery) or Pipeline job pointing at the repository and select its `Jenkinsfile`. Add the appropriate SCM credential in Jenkins when the repository requires authentication. The current Local AI checkout has no Git remote configured, so a Jenkins job cannot fetch this checkout until you provide a reachable remote or mirror. GitHub is not required; any supported Git service or internal Git server can be used.

The Jenkinsfile performs:

1. SCM checkout.
2. Python 3.13 virtual environment and development dependency install.
3. Compile, Ruff, pytest, coverage XML, and JUnit output.
4. API image build on every branch/tag build.
5. Image push on semantic version tags only (`vMAJOR.MINOR.PATCH`, optionally with a `-` or `.` suffix).
6. JUnit/coverage artifact archival and job workspace cleanup.

Build reports are retained as Jenkins build artifacts; configure Jenkins artifact retention/backups for your needs. On every run, inspect both the test result and the downloadable `reports/coverage.xml` artifact.

## Registry credentials and releases

For release publishing, create a Jenkins **Username with password** credential with a least-privilege registry account. Use a folder-scoped credential where possible. Configure these non-secret variables in the Jenkins folder/job environment:

| Variable | Example | Purpose |
|---|---|---|
| `CONTAINER_REGISTRY` | `registry.example.net` or `docker.io` | Registry host used for login |
| `CONTAINER_IMAGE` | `registry.example.net/team/local-ai-api` | Complete image name without tag |
| `CONTAINER_REGISTRY_CREDENTIALS_ID` | `container-registry` | Jenkins credential ID; defaults to this value |

Do not put a username/password, token, or `.env` value into the Jenkinsfile or repository. Jenkins binds the selected credential only during the push step. Ensure the registry path agrees with the login host. A discovered semantic version tag triggers `docker push`; ordinary branch builds only create and remove a local CI image. Start with a test registry/repository and restricted credentials.

## Reuse for future projects

Keep the Jenkins Compose project running independently of application stacks. For each new repository:

1. Add a repo-owned `Jenkinsfile` with the same agent label or an appropriate project-specific label.
2. Configure a Pipeline or Multibranch Pipeline job to use that file.
3. Grant only the job/folder the SCM and registry credentials it needs.
4. Add project-specific tests, report archival, image build, and release rules.
5. Keep the built-in node at zero executors and review whether the shared privileged Docker daemon is appropriate for that project's trust level.

The Docker agent can build containers but does not mount `/var/run/docker.sock` from the WSL host. `docker:dind` runs privileged inside its own container and shares only its TLS client certificate volume with the agent. Keep Jenkins, agent, and daemon patched; use trusted build definitions; do not treat a shared agent as a sandbox for hostile repositories.

## Stop and troubleshooting

Stop services without deleting persistent volumes:

```bash
docker compose --env-file deploy/jenkins/.env -f deploy/jenkins/compose.yaml \
  --profile build-agent down
```

Do not add `--volumes` unless you intend to remove Jenkins history/configuration, daemon image cache, and work data. For a controller-only stop, omit `--profile build-agent`.

| Symptom | Check |
|---|---|
| Browser cannot reach Jenkins | Check `docker compose ... ps`, port `8081`, and whether the local port was changed. |
| Agent exits immediately | Confirm the node name matches, the runtime secret is current, and the node is configured for inbound WebSocket. |
| Agent is online but job waits | Confirm its label is exactly `python-3.13-docker` and built-in node executors are zero. |
| Docker command cannot connect | Check that `docker` service is healthy and agent has the read-only TLS cert mount. Do not expose port 2376 to the host. |
| Checkout fails | Confirm the Jenkins agent can resolve/reach the configured SCM URL and has only the needed SCM credential. |
| Release push fails | Check semantic tag discovery, image path, registry host, credential ID/scope, and repository permissions without printing credential values. |

## Local validation status

The Compose definition and project tests are checked as part of the M4 milestone report. The current workspace has no Docker socket access and no Git remote, so the Jenkins controller, privileged daemon, inbound agent, SCM checkout, and registry push must be verified on the WSL Docker host after configuring a reachable repository. See the [M4 report](reports/2026-11-13-m4-jenkins.md).
