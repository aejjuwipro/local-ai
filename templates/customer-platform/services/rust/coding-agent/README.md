# Rust coding-agent service

This initial service exposes health and proposed-patch path validation. It does not generate code, write to a repository, run tests, or create an execution sandbox. The path check is lexical input validation only and is not an authorization or sandbox boundary. Implement an isolated workspace and explicit approval flow before adding code execution.
