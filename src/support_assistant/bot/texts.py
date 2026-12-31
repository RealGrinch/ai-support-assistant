"""Bilingual Telegram copy."""

from __future__ import annotations

from support_assistant.models import Language


def start_text(language: Language) -> str:
    if language == Language.RU:
        return (
            "Здравствуйте! Я демо-ассистент поддержки Cedar Lane Goods.\n"
            "Задайте вопрос о доставке, возврате, оплате или гарантии. "
            "Я отвечаю только по документам компании и указываю источники.\n"
            "Если ответа нет, можно позвать менеджера."
        )
    return (
        "Hello! I am the Cedar Lane Goods demo support assistant.\n"
        "Ask about delivery, returns, payment or warranty. "
        "I answer only from company documents and cite sources.\n"
        "If the answer is missing, you can call a manager."
    )


def helpful_label(language: Language) -> str:
    return "Полезно" if language == Language.RU else "Helpful"


def not_helpful_label(language: Language) -> str:
    return "Не полезно" if language == Language.RU else "Not helpful"


def manager_label(language: Language) -> str:
    return "Позвать менеджера" if language == Language.RU else "Call a manager"


def feedback_thanks(language: Language) -> str:
    return "Спасибо за оценку." if language == Language.RU else "Thanks for the feedback."


def admin_only(language: Language) -> str:
    return (
        "Эта команда доступна только администраторам."
        if language == Language.RU
        else "This command is available to administrators only."
    )
