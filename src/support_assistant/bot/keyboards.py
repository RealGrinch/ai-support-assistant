"""Inline keyboards for feedback and handoff."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from support_assistant.bot.texts import helpful_label, manager_label, not_helpful_label
from support_assistant.models import Language


def answer_keyboard(
    language: Language,
    session_id: str,
    *,
    offer_handoff: bool = True,
) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=helpful_label(language),
                callback_data=f"fb:helpful:{session_id}",
            ),
            InlineKeyboardButton(
                text=not_helpful_label(language),
                callback_data=f"fb:not_helpful:{session_id}",
            ),
        ]
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=manager_label(language),
                callback_data=f"handoff:{session_id}",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
