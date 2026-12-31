"""aiogram 3 Telegram bot."""

from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from support_assistant.bot.keyboards import answer_keyboard
from support_assistant.bot.texts import admin_only, feedback_thanks, start_text
from support_assistant.container import AppContainer
from support_assistant.language import detect_language
from support_assistant.models import FeedbackRecord, FeedbackValue, Language, TicketRecord

logger = logging.getLogger(__name__)
router = Router()


def is_admin(user_id: int | None, admin_ids: list[int]) -> bool:
    return user_id is not None and user_id in admin_ids


async def notify_admins(bot: Bot, admin_ids: list[int], ticket: TicketRecord) -> None:
    text = (
        f"New ticket #{ticket.id}\n"
        f"Channel: {ticket.channel}\n"
        f"User: {ticket.username or ticket.user_id or 'unknown'}\n"
        f"Reason: {ticket.reason}\n"
        f"Question: {ticket.question}"
    )
    for chat_id in admin_ids:
        try:
            await bot.send_message(chat_id, text)
        except Exception:
            logger.exception("Failed to notify admin chat %s", chat_id)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    language = detect_language(message.text or "")
    if message.from_user and message.from_user.language_code == "ru":
        language = Language.RU
    await message.answer(start_text(language))


@router.message(Command("reindex"))
async def cmd_reindex(message: Message, container: AppContainer) -> None:
    language = _message_language(message)
    user_id = message.from_user.id if message.from_user else None
    if not is_admin(user_id, container.settings.telegram_admin_ids):
        await message.answer(admin_only(language))
        return
    report = container.ingest.run(container.settings.kb_dir, rebuild=True)
    await message.answer(
        f"Reindexed {report.files} files, {report.pages} pages, {report.chunks} chunks."
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message, container: AppContainer) -> None:
    language = _message_language(message)
    user_id = message.from_user.id if message.from_user else None
    if not is_admin(user_id, container.settings.telegram_admin_ids):
        await message.answer(admin_only(language))
        return
    stats = await container.storage.stats(container.retriever.indexed_chunks())
    await message.answer(
        "Stats\n"
        f"Dialogs: {stats.dialogs}\n"
        f"Questions: {stats.questions}\n"
        f"Open tickets: {stats.tickets_open}/{stats.tickets_total}\n"
        f"Helpful: {stats.feedback_helpful}\n"
        f"Not helpful: {stats.feedback_not_helpful}\n"
        f"Indexed chunks: {stats.indexed_chunks}"
    )


@router.message(Command("export"))
async def cmd_export(message: Message, container: AppContainer) -> None:
    language = _message_language(message)
    user_id = message.from_user.id if message.from_user else None
    if not is_admin(user_id, container.settings.telegram_admin_ids):
        await message.answer(admin_only(language))
        return
    files = await container.storage.export_csv()
    for name, content in files.items():
        payload = BufferedInputFile(content.encode("utf-8"), filename=name)
        await message.answer_document(payload)
    if not files:
        await message.answer("Nothing to export.")


@router.callback_query(F.data.startswith("fb:"))
async def on_feedback(callback: CallbackQuery, container: AppContainer) -> None:
    parts = (callback.data or "").split(":", 2)
    if len(parts) != 3:
        await callback.answer()
        return
    _, value, session_id = parts
    language = detect_language(callback.message.text if callback.message else "")
    user_id = str(callback.from_user.id) if callback.from_user else None
    await container.storage.add_feedback(
        FeedbackRecord(
            session_id=session_id,
            channel="telegram",
            user_id=user_id,
            value=FeedbackValue(value),
        )
    )
    await callback.answer(feedback_thanks(language))


@router.callback_query(F.data.startswith("handoff:"))
async def on_handoff(callback: CallbackQuery, container: AppContainer) -> None:
    session_id = (callback.data or "").split(":", 1)[-1]
    question = ""
    if callback.message and callback.message.reply_to_message:
        question = callback.message.reply_to_message.text or ""
    if not question and callback.message:
        question = callback.message.text or "Customer asked for a manager"
    user = callback.from_user
    answer = await container.agent.handoff(
        session_id=session_id,
        channel="telegram",
        user_id=str(user.id) if user else None,
        username=user.username if user else None,
        question=question,
        language=detect_language(question),
    )
    if callback.message:
        await callback.message.answer(answer.text)
    await callback.answer()


@router.message(F.text)
async def on_question(message: Message, container: AppContainer) -> None:
    question = (message.text or "").strip()
    if not question or question.startswith("/"):
        return
    user = message.from_user
    session_id = f"tg-{message.chat.id}"
    answer = await container.agent.ask(
        question,
        session_id=session_id,
        channel="telegram",
        user_id=str(user.id) if user else None,
        username=user.username if user else None,
    )
    await message.answer(
        answer.text,
        reply_markup=answer_keyboard(
            answer.language,
            answer.session_id,
            offer_handoff=answer.offer_handoff or answer.refused,
        ),
    )


def _message_language(message: Message) -> Language:
    if message.from_user and message.from_user.language_code == "ru":
        return Language.RU
    return detect_language(message.text or "")


async def run_bot(container: AppContainer) -> None:
    token = container.settings.telegram_bot_token
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required to run the bot")
    bot = Bot(token=token)
    dispatcher = Dispatcher()
    dispatcher["container"] = container

    async def _notify(ticket: TicketRecord) -> None:
        await notify_admins(bot, container.settings.telegram_admin_ids, ticket)

    container.set_ticket_notifier(_notify)
    dispatcher.include_router(router)
    logger.info("Starting Telegram bot")
    await dispatcher.start_polling(bot)
