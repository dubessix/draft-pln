"""
Ultron Local Notes Tool (V2.1)
Creates, lists, searches and deletes the owner's quick notes in the local
SQLite database (Level 1 Security). Notes stay on this PC; nothing is sent
anywhere unless the owner explicitly asks a connected tool to send it.

Works fully offline — no LLM key required — so the local command engine and
the AI brain both use the same validated storage path.
"""

import uuid
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

from backend.app.tools.tool_base import BaseTool
from backend.app.database.db import get_db_connection


class NoteArgs(BaseModel):
    action: str = Field(
        ...,
        description="Action to perform: create, list, search, delete.",
    )
    title: Optional[str] = Field(None, description="Short title of the note (create).")
    content: Optional[str] = Field(None, description="Full note text (create/update).")
    tags: Optional[str] = Field(None, description="Optional comma-separated tags (create).")
    query: Optional[str] = Field(None, description="Words to look for (search).")
    note_id: Optional[str] = Field(
        None,
        description="Note id (delete). If you only remember the title, pass it here instead.",
    )


class ManageNoteTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(
            tool_id="manage_note",
            name="Local Notes Manager",
            description=(
                "Creates, lists, searches, or deletes the owner's local quick notes. "
                "Use for 'note down ...', 'show my notes', 'find note ...'."
            ),
            category="productivity",
            tags=["note", "notes", "remember", "write down", "memo"],
            permission_level=1,  # Level 1: local write, no manual confirmation needed
            args_model=NoteArgs,
            usage_examples=[
                "manage_note(action='create', title='Buy milk', content='2 litres, skimmed', tags='shopping')",
                "manage_note(action='list')",
                "manage_note(action='search', query='exam')",
                "manage_note(action='delete', note_id='<uuid>')",
            ],
        )

    @staticmethod
    def _clean(value: Optional[str], limit: int) -> str:
        return (value or "").strip()[:limit]

    @staticmethod
    def _find_id(cursor, note_id: str) -> Optional[str]:
        """Accept a real id, or a unique title fragment the model remembered."""
        row = cursor.execute("SELECT id FROM notes WHERE id = ?;", (note_id,)).fetchone()
        if row:
            return row["id"]
        rows = cursor.execute(
            "SELECT id FROM notes WHERE lower(title) LIKE ? ORDER BY updated_at DESC LIMIT 2;",
            (f"%{note_id.strip().lower()}%",),
        ).fetchall()
        return rows[0]["id"] if len(rows) == 1 else None

    async def execute(self, **kwargs) -> Dict[str, Any]:
        action = (kwargs.get("action") or "").strip().lower()
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                if action == "create":
                    return self._create(cursor, conn, kwargs)
                if action == "list":
                    return self._list(cursor)
                if action == "search":
                    return self._search(cursor, kwargs)
                if action == "delete":
                    return self._delete(cursor, conn, kwargs)
                return self._fail(
                    f"Unknown note action '{action}'. Use create, list, search or delete."
                )
        except Exception as exc:
            return self._fail(f"Notes store unavailable: {exc}")

    def _create(self, cursor, conn, kwargs) -> Dict[str, Any]:
        content = self._clean(kwargs.get("content"), 20000)
        title = self._clean(kwargs.get("title"), 200)
        if not title and content:
            title = " ".join(content.split()[:8])[:120]
        if not title:
            return self._fail("A note needs at least a title or some content.")
        note_id = str(uuid.uuid4())
        tags = ", ".join(
            part.strip() for part in (kwargs.get("tags") or "").split(",") if part.strip()
        )[:200]
        cursor.execute(
            "INSERT INTO notes (id, title, content, tags) VALUES (?, ?, ?, ?);",
            (note_id, title, content, tags),
        )
        conn.commit()
        return self._ok(
            {
                "message": f"Noted, Sir: '{title}'.",
                "note": {"id": note_id, "title": title, "tags": tags},
            }
        )

    def _list(self, cursor) -> Dict[str, Any]:
        rows = cursor.execute(
            "SELECT id, title, content, tags, updated_at FROM notes "
            "ORDER BY updated_at DESC LIMIT 20;"
        ).fetchall()
        notes = [
            {
                "id": row["id"],
                "title": row["title"],
                "preview": (row["content"] or "")[:140],
                "tags": row["tags"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]
        if not notes:
            return self._ok({"message": "No notes yet, Sir.", "notes": [], "count": 0})
        return self._ok(
            {
                "message": f"You have {len(notes)} note(s), Sir.",
                "notes": notes,
                "count": len(notes),
            }
        )

    def _search(self, cursor, kwargs) -> Dict[str, Any]:
        query = self._clean(kwargs.get("query") or kwargs.get("title"), 200)
        if not query:
            return self._fail("Tell me which words to look for, Sir.")
        rows = cursor.execute(
            "SELECT id, title, content, tags, updated_at FROM notes "
            "WHERE lower(title) LIKE ? OR lower(content) LIKE ? OR lower(tags) LIKE ? "
            "ORDER BY updated_at DESC LIMIT 20;",
            (f"%{query.lower()}%",) * 3,
        ).fetchall()
        notes = [
            {
                "id": row["id"],
                "title": row["title"],
                "preview": (row["content"] or "")[:140],
                "tags": row["tags"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]
        if not notes:
            return self._ok(
                {"message": f"No note matches '{query}', Sir.", "notes": [], "count": 0}
            )
        return self._ok(
            {
                "message": f"Found {len(notes)} note(s) for '{query}', Sir.",
                "notes": notes,
                "count": len(notes),
            }
        )

    def _delete(self, cursor, conn, kwargs) -> Dict[str, Any]:
        target = self._clean(kwargs.get("note_id") or kwargs.get("title"), 200)
        if not target:
            return self._fail("Which note should I delete, Sir? Give the id or its title.")
        found = self._find_id(cursor, target)
        if not found:
            return self._fail(f"No single note matches '{target}', Sir. Nothing was deleted.")
        cursor.execute("DELETE FROM notes WHERE id = ?;", (found,))
        conn.commit()
        return self._ok({"message": "Deleted, Sir.", "deleted_id": found})

    @staticmethod
    def _ok(data: Dict[str, Any]) -> Dict[str, Any]:
        return {"success": True, "data": data, "error": None, "metadata": {}}

    @staticmethod
    def _fail(error: str) -> Dict[str, Any]:
        return {"success": False, "data": {}, "error": error, "metadata": {}}
