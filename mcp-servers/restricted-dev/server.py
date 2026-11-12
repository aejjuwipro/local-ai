from pathlib import Path
import subprocess
from mcp.server.fastmcp import FastMCP


mcp = FastMCP("Restricted Development MCP")

WORKSPACE = Path.home() / "local-ai" / "projects"
MAX_FILE_SIZE = 1_000_000
MAX_SEARCH_FILES = 5_000

ALLOWED_EXTENSIONS = {
    ".py",
    ".java",
    ".kt",
    ".js",
    ".ts",
    ".json",
    ".yaml",
    ".yml",
    ".xml",
    ".md",
    ".txt",
    ".properties",
    ".gradle",
}


def safe_path(relative_path: str) -> Path:
    """Resolve a path and guarantee that it remains inside WORKSPACE."""

    candidate = (WORKSPACE / relative_path).resolve()
    workspace = WORKSPACE.resolve()

    if candidate != workspace and workspace not in candidate.parents:
        raise ValueError("Access outside the configured workspace is denied")

    return candidate


def run_git(args: list[str]) -> str:
    """Run only explicitly constructed Git commands."""

    result = subprocess.run(
        ["git", *args],
        cwd=WORKSPACE,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )

    output = result.stdout

    if result.stderr:
        output += "\n" + result.stderr

    return output.strip()


@mcp.tool()
def workspace_info() -> str:
    """Return information about the restricted workspace."""

    return (
        f"Restricted workspace: {WORKSPACE}\n"
        "Mode: read-only\n"
        f"Maximum readable file size: {MAX_FILE_SIZE} bytes"
    )


@mcp.tool()
def list_files(relative_path: str = ".") -> list[str]:
    """List files and directories inside the restricted workspace."""
    path = safe_path(relative_path)

    if not path.exists():
        raise ValueError("Path does not exist")

    if not path.is_dir():
        raise ValueError("Path is not a directory")

    return sorted(
        str(item.relative_to(WORKSPACE))
        for item in path.iterdir()
    )


@mcp.tool()
def read_file(relative_path: str) -> str:
    """Read an approved text/source file from the restricted workspace."""

    path = safe_path(relative_path)

    if not path.exists():
        raise ValueError("File does not exist")

    if not path.is_file():
        raise ValueError("Path is not a file")

    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"File type '{path.suffix}' is not allowed"
        )

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File exceeds maximum allowed size")

    return path.read_text(
        encoding="utf-8",
        errors="replace",
    )


@mcp.tool()
def search_source(text: str, relative_path: str = ".") -> list[str]:
    """Search approved source/text files inside the workspace."""

    if not text:
        raise ValueError("Search text must not be empty")

    root = safe_path(relative_path)

    if not root.exists():
        raise ValueError("Search path does not exist")

    matches = []

    scanned_files = 0

    for path in root.rglob("*"):

        if len(matches) >= 100:
            break

        if not path.is_file():
            continue

        if path.suffix.lower() not in ALLOWED_EXTENSIONS:
            continue

        try:
            # Resolve each discovered entry too: a symlink inside the workspace
            # must not let search_source read a file outside it.
            resolved = path.resolve(strict=True)
            workspace = WORKSPACE.resolve()
            if resolved != workspace and workspace not in resolved.parents:
                continue

            scanned_files += 1
            if scanned_files > MAX_SEARCH_FILES:
                break

            if not resolved.is_file() or resolved.stat().st_size > MAX_FILE_SIZE:
                continue

            with resolved.open(
                "r",
                encoding="utf-8",
                errors="replace",
            ) as file:

                for line_number, line in enumerate(file, start=1):

                    if text.lower() in line.lower():

                        relative = path.relative_to(WORKSPACE)

                        matches.append(
                            f"{relative}:{line_number}:"
                            f"{line.strip()[:300]}"
                        )

                        if len(matches) >= 100:
                            break

        except OSError:
            continue

    return matches


@mcp.tool()
def git_status() -> str:
    """Return Git working-tree status."""

    return run_git([
        "status",
        "--short",
        "--branch",
    ])


@mcp.tool()
def git_diff() -> str:
    """Return the current unstaged Git diff."""

    return run_git([
        "diff",
        "--no-ext-diff",
        "--",
    ])


@mcp.tool()
def git_log(limit: int = 10) -> str:
    """Return recent Git history. Maximum 25 commits."""

    limit = max(1, min(limit, 25))

    return run_git([
        "log",
        f"-{limit}",
        "--oneline",
        "--decorate",
    ])


if __name__ == "__main__":
    mcp.run()
