# M1 report: modular engineering and CI quality gates

- Date: 2026-11-13
- Milestone: M1 from [engineering roadmap](../ENGINEERING_ROADMAP.md)
- Commit: `feat(ci): establish Python quality gates and test reports` (this milestone)
- Python used locally: 3.13.18 (`.venv`)

## Changes

- Separated developer tooling from runtime dependencies with `requirements-dev.txt`.
- Added Ruff configuration and GitHub Actions CI for Python 3.13.
- CI runs Python syntax compilation, Ruff, and pytest with coverage. It uploads JUnit XML and coverage XML as a run artifact even when an earlier check fails.
- Reworked the MCP workflow test to mock its stdio transport. This keeps unit tests independent of child-process execution; MCP workspace path/symlink tests still exercise the actual server boundary.
- Added this milestone report and updated the project overview, user guide, and roadmap.

## Verification

| Check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | Passed: 28 tests in 1.84 seconds |
| `.venv/bin/python -m compileall -q app scripts mcp-servers/restricted-dev/server.py` | Passed |
| `git diff --check` | Passed after removing a documentation whitespace issue |
| Ruff | Not run locally: Ruff is not installed in the existing environment; CI installs it from `requirements-dev.txt` |
| Coverage | Not measured locally: coverage plugin is not installed; CI emits `coverage.xml` and terminal summary |
| Hosted GitHub Actions | Not run: no Git remote is configured in this checkout |

## Report artifacts

GitHub Actions publishes `junit.xml` and `coverage.xml` under the `test-reports-{run_number}` artifact for each workflow run. The local test count above is the pre-CI baseline; a coverage percentage is intentionally not claimed until CI has run.

## Known gap

The full test suite is service-independent after the MCP unit test transport was mocked. A live MCP stdio integration test and live Ollama/Qdrant tests are not run by default and should be added as opt-in integration coverage when a CI service environment is defined.
