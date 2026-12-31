from pathlib import Path

from support_assistant.models import DialogRecord, FeedbackRecord, FeedbackValue, TicketRecord
from support_assistant.storage.sqlite import SQLiteStorage


async def test_storage_roundtrip_and_csv(tmp_path: Path) -> None:
    storage = SQLiteStorage(tmp_path / "assistant.db")
    await storage.initialize()
    await storage.add_dialog(
        DialogRecord(session_id="abc", channel="telegram", user_id="7", role="user", content="Hi")
    )
    ticket = await storage.create_ticket(
        TicketRecord(
            session_id="abc",
            channel="telegram",
            user_id="7",
            username="demo",
            reason="handoff",
            summary="Need a manager",
            question="Call a manager",
        )
    )
    await storage.add_feedback(
        FeedbackRecord(
            session_id="abc",
            channel="telegram",
            user_id="7",
            value=FeedbackValue.HELPFUL,
        )
    )
    stats = await storage.stats(indexed_chunks=12)
    assert stats.questions == 1
    assert stats.tickets_total == 1
    assert stats.feedback_helpful == 1
    exported = await storage.export_csv()
    assert "tickets.csv" in exported
    assert str(ticket.id) in exported["tickets.csv"]
    assert "helpful" in exported["feedback.csv"]
