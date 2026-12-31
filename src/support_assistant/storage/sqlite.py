"""SQLite persistence for dialogs, tickets and feedback."""

from __future__ import annotations

import csv
import io
from pathlib import Path

import aiosqlite

from support_assistant.models import (
    DialogRecord,
    FeedbackRecord,
    FeedbackValue,
    StatsSnapshot,
    TicketRecord,
    TicketStatus,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS dialogs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    user_id TEXT,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    user_id TEXT,
    username TEXT,
    reason TEXT NOT NULL,
    summary TEXT NOT NULL,
    question TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    user_id TEXT,
    dialog_id INTEGER,
    value TEXT NOT NULL,
    comment TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_dialogs_session ON dialogs(session_id, id);
"""


class SQLiteStorage:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._initialized = False

    async def initialize(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self._path) as db:
            await db.executescript(_SCHEMA)
            await db.commit()
        self._initialized = True

    async def add_dialog(self, record: DialogRecord) -> int:
        await self._ensure()
        async with aiosqlite.connect(self._path) as db:
            cursor = await db.execute(
                """
                INSERT INTO dialogs (session_id, channel, user_id, role, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record.session_id,
                    record.channel,
                    record.user_id,
                    record.role,
                    record.content,
                    record.created_at.isoformat(),
                ),
            )
            await db.commit()
            return int(cursor.lastrowid)

    async def recent_messages(self, session_id: str, limit: int) -> list[DialogRecord]:
        await self._ensure()
        async with aiosqlite.connect(self._path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT * FROM dialogs
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            )
            rows = await cursor.fetchall()
        records = [_dialog_from_row(row) for row in reversed(rows)]
        return records

    async def create_ticket(self, record: TicketRecord) -> TicketRecord:
        await self._ensure()
        async with aiosqlite.connect(self._path) as db:
            cursor = await db.execute(
                """
                INSERT INTO tickets (
                    session_id, channel, user_id, username, reason, summary,
                    question, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.session_id,
                    record.channel,
                    record.user_id,
                    record.username,
                    record.reason,
                    record.summary,
                    record.question,
                    record.status.value,
                    record.created_at.isoformat(),
                ),
            )
            await db.commit()
            record.id = int(cursor.lastrowid)
        return record

    async def add_feedback(self, record: FeedbackRecord) -> FeedbackRecord:
        await self._ensure()
        async with aiosqlite.connect(self._path) as db:
            cursor = await db.execute(
                """
                INSERT INTO feedback (
                    session_id, channel, user_id, dialog_id, value, comment, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.session_id,
                    record.channel,
                    record.user_id,
                    record.dialog_id,
                    record.value.value,
                    record.comment,
                    record.created_at.isoformat(),
                ),
            )
            await db.commit()
            record.id = int(cursor.lastrowid)
        return record

    async def list_tickets(self) -> list[TicketRecord]:
        await self._ensure()
        async with aiosqlite.connect(self._path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM tickets ORDER BY id")
            rows = await cursor.fetchall()
        return [_ticket_from_row(row) for row in rows]

    async def list_feedback(self) -> list[FeedbackRecord]:
        await self._ensure()
        async with aiosqlite.connect(self._path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM feedback ORDER BY id")
            rows = await cursor.fetchall()
        return [_feedback_from_row(row) for row in rows]

    async def stats(self, indexed_chunks: int) -> StatsSnapshot:
        await self._ensure()
        async with aiosqlite.connect(self._path) as db:
            dialogs = await _scalar(db, "SELECT COUNT(DISTINCT session_id) FROM dialogs")
            questions = await _scalar(db, "SELECT COUNT(*) FROM dialogs WHERE role = 'user'")
            tickets_open = await _scalar(db, "SELECT COUNT(*) FROM tickets WHERE status = 'open'")
            tickets_total = await _scalar(db, "SELECT COUNT(*) FROM tickets")
            helpful = await _scalar(db, "SELECT COUNT(*) FROM feedback WHERE value = 'helpful'")
            not_helpful = await _scalar(
                db, "SELECT COUNT(*) FROM feedback WHERE value = 'not_helpful'"
            )
        return StatsSnapshot(
            dialogs=dialogs,
            questions=questions,
            tickets_open=tickets_open,
            tickets_total=tickets_total,
            feedback_helpful=helpful,
            feedback_not_helpful=not_helpful,
            indexed_chunks=indexed_chunks,
        )

    async def export_csv(self) -> dict[str, str]:
        tickets = await self.list_tickets()
        feedback = await self.list_feedback()
        return {
            "tickets.csv": _tickets_csv(tickets),
            "feedback.csv": _feedback_csv(feedback),
        }

    async def _ensure(self) -> None:
        if not self._initialized:
            await self.initialize()


async def _scalar(db: aiosqlite.Connection, query: str) -> int:
    cursor = await db.execute(query)
    row = await cursor.fetchone()
    return int(row[0] if row else 0)


def _dialog_from_row(row: aiosqlite.Row) -> DialogRecord:
    return DialogRecord(
        id=int(row["id"]),
        session_id=row["session_id"],
        channel=row["channel"],
        user_id=row["user_id"],
        role=row["role"],
        content=row["content"],
        created_at=row["created_at"],
    )


def _ticket_from_row(row: aiosqlite.Row) -> TicketRecord:
    return TicketRecord(
        id=int(row["id"]),
        session_id=row["session_id"],
        channel=row["channel"],
        user_id=row["user_id"],
        username=row["username"],
        reason=row["reason"],
        summary=row["summary"],
        question=row["question"],
        status=TicketStatus(row["status"]),
        created_at=row["created_at"],
    )


def _feedback_from_row(row: aiosqlite.Row) -> FeedbackRecord:
    return FeedbackRecord(
        id=int(row["id"]),
        session_id=row["session_id"],
        channel=row["channel"],
        user_id=row["user_id"],
        dialog_id=row["dialog_id"],
        value=FeedbackValue(row["value"]),
        comment=row["comment"],
        created_at=row["created_at"],
    )


def _tickets_csv(tickets: list[TicketRecord]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "session_id",
            "channel",
            "user_id",
            "username",
            "reason",
            "summary",
            "question",
            "status",
            "created_at",
        ]
    )
    for ticket in tickets:
        writer.writerow(
            [
                ticket.id,
                ticket.session_id,
                ticket.channel,
                ticket.user_id or "",
                ticket.username or "",
                ticket.reason,
                ticket.summary,
                ticket.question,
                ticket.status.value,
                ticket.created_at.isoformat()
                if hasattr(ticket.created_at, "isoformat")
                else ticket.created_at,
            ]
        )
    return buffer.getvalue()


def _feedback_csv(feedback: list[FeedbackRecord]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "session_id", "channel", "user_id", "dialog_id", "value", "comment", "created_at"]
    )
    for item in feedback:
        writer.writerow(
            [
                item.id,
                item.session_id,
                item.channel,
                item.user_id or "",
                item.dialog_id or "",
                item.value.value,
                item.comment or "",
                item.created_at.isoformat()
                if hasattr(item.created_at, "isoformat")
                else item.created_at,
            ]
        )
    return buffer.getvalue()
