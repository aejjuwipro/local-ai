import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid4, uuid5


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ProjectRepository:
    """Small SQLite manifest for projects and independently versioned documents."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                    source TEXT NOT NULL,
                    current_version_id TEXT,
                    status TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    UNIQUE(project_id, source)
                );
                CREATE TABLE IF NOT EXISTS document_versions (
                    version_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
                    checksum TEXT NOT NULL,
                    status TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    size_bytes INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    storage_path TEXT,
                    error TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_documents_project
                    ON documents(project_id, status);
                CREATE INDEX IF NOT EXISTS idx_versions_document
                    ON document_versions(document_id, created_at);
                """
            )
            version_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(document_versions)").fetchall()
            }
            if "storage_path" not in version_columns:
                connection.execute("ALTER TABLE document_versions ADD COLUMN storage_path TEXT")

    def create_project(self, name: str, description: str = "") -> dict[str, Any]:
        project_id = uuid4().hex
        created_at = _utc_now()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO projects(project_id, name, description, created_at) VALUES (?, ?, ?, ?)",
                (project_id, name, description, created_at),
            )
        return {
            "project_id": project_id,
            "name": name,
            "description": description,
            "created_at": created_at,
        }

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
        return dict(row) if row else None

    def list_projects(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM projects ORDER BY created_at, project_id"
            ).fetchall()
        return [dict(row) for row in rows]

    def begin_document_version(
        self,
        project_id: str,
        source: str,
        checksum: str,
        size_bytes: int,
    ) -> tuple[str, str, str | None]:
        document_id = uuid5(NAMESPACE_URL, f"{project_id}\0{source}").hex
        version_id = uuid4().hex
        now = _utc_now()
        with self._connect() as connection:
            if not connection.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone():
                raise LookupError("Project does not exist")
            existing = connection.execute(
                "SELECT current_version_id FROM documents WHERE project_id = ? AND source = ?",
                (project_id, source),
            ).fetchone()
            previous_version_id = existing["current_version_id"] if existing else None
            connection.execute(
                """INSERT INTO documents
                   (document_id, project_id, source, current_version_id, status, updated_at)
                   VALUES (?, ?, ?, NULL, 'indexing', ?)
                   ON CONFLICT(project_id, source) DO UPDATE SET updated_at = excluded.updated_at""",
                (document_id, project_id, source, now),
            )
            connection.execute(
                """INSERT INTO document_versions
                   (version_id, document_id, checksum, status, size_bytes, created_at)
                   VALUES (?, ?, ?, 'indexing', ?, ?)""",
                (version_id, document_id, checksum, size_bytes, now),
            )
        return document_id, version_id, previous_version_id

    def complete_document_version(
        self,
        document_id: str,
        version_id: str,
        chunk_count: int,
        storage_path: str | None = None,
    ) -> None:
        now = _utc_now()
        with self._connect() as connection:
            connection.execute(
                """UPDATE document_versions SET status = 'indexed', chunk_count = ?,
                   storage_path = ? WHERE version_id = ?""",
                (chunk_count, storage_path, version_id),
            )
            connection.execute(
                """UPDATE documents SET current_version_id = ?, status = 'indexed',
                   chunk_count = ?, updated_at = ? WHERE document_id = ?""",
                (version_id, chunk_count, now, document_id),
            )
            connection.execute(
                """UPDATE document_versions SET status = 'superseded'
                   WHERE document_id = ? AND version_id != ? AND status = 'indexed'""",
                (document_id, version_id),
            )

    def fail_document_version(self, document_id: str, version_id: str, error: str) -> None:
        safe_error = error[:500]
        with self._connect() as connection:
            connection.execute(
                "UPDATE document_versions SET status = 'failed', error = ? WHERE version_id = ?",
                (safe_error, version_id),
            )
            connection.execute(
                """UPDATE documents SET status = CASE
                       WHEN current_version_id IS NULL THEN 'failed' ELSE 'indexed' END,
                   updated_at = ? WHERE document_id = ?""",
                (_utc_now(), document_id),
            )

    def list_documents(self, project_id: str) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT d.*, v.checksum, v.size_bytes, v.created_at AS version_created_at
                   FROM documents d LEFT JOIN document_versions v
                     ON v.version_id = d.current_version_id
                   WHERE d.project_id = ? ORDER BY d.source""",
                (project_id,),
            ).fetchall()
            version_rows = connection.execute(
                """SELECT v.* FROM document_versions v JOIN documents d
                     ON d.document_id = v.document_id
                   WHERE d.project_id = ? ORDER BY v.created_at""",
                (project_id,),
            ).fetchall()
        versions_by_document: dict[str, list[dict[str, Any]]] = {}
        for version in version_rows:
            versions_by_document.setdefault(version["document_id"], []).append(dict(version))
        result = []
        for row in rows:
            item = dict(row)
            item["versions"] = versions_by_document.get(item["document_id"], [])
            result.append(item)
        return result

    def get_document(self, project_id: str, document_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE project_id = ? AND document_id = ?",
                (project_id, document_id),
            ).fetchone()
        return dict(row) if row else None

    def get_indexed_versions(
        self,
        project_id: str,
        document_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        if document_ids == []:
            return []
        query = """SELECT d.document_id, d.source, v.version_id, v.checksum
                   FROM documents d JOIN document_versions v
                     ON v.version_id = d.current_version_id
                   WHERE d.project_id = ? AND d.status = 'indexed' AND v.status = 'indexed'"""
        parameters: list[Any] = [project_id]
        if document_ids is not None:
            placeholders = ",".join("?" for _ in document_ids)
            query += f" AND d.document_id IN ({placeholders})"
            parameters.extend(document_ids)
        query += " ORDER BY d.source"
        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
            if document_ids is not None and len(rows) != len(set(document_ids)):
                raise ValueError("One or more selected documents are not indexed in this project")
        return [dict(row) for row in rows]

    def delete_document_record(self, project_id: str, document_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM documents WHERE project_id = ? AND document_id = ?",
                (project_id, document_id),
            )
        return cursor.rowcount > 0

    def get_document_storage_paths(self, project_id: str, document_id: str) -> list[str]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT v.storage_path FROM document_versions v JOIN documents d
                     ON d.document_id = v.document_id
                   WHERE d.project_id = ? AND d.document_id = ? AND v.storage_path IS NOT NULL""",
                (project_id, document_id),
            ).fetchall()
        return [row["storage_path"] for row in rows]
