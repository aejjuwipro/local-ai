import importlib.util
from pathlib import Path

import pytest


SERVER_PATH = Path(__file__).resolve().parents[1] / "mcp-servers" / "restricted-dev" / "server.py"
SPEC = importlib.util.spec_from_file_location("restricted_server_under_test", SERVER_PATH)
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


def test_search_does_not_read_symlinks_outside_workspace(tmp_path, monkeypatch):
    workspace = tmp_path / "projects"
    workspace.mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("needle outside", encoding="utf-8")
    (workspace / "escape.py").symlink_to(outside)
    (workspace / "inside.py").write_text("needle inside", encoding="utf-8")
    monkeypatch.setattr(server, "WORKSPACE", workspace)

    matches = server.search_source("needle")

    assert len(matches) == 1
    assert "inside.py" in matches[0]
    assert "outside" not in matches[0]


def test_safe_path_rejects_parent_traversal(tmp_path, monkeypatch):
    workspace = tmp_path / "projects"
    workspace.mkdir()
    monkeypatch.setattr(server, "WORKSPACE", workspace)

    with pytest.raises(ValueError, match="outside"):
        server.safe_path("../outside.py")
