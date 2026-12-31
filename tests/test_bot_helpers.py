from support_assistant.bot.app import is_admin
from support_assistant.bot.keyboards import answer_keyboard
from support_assistant.bot.texts import start_text
from support_assistant.language import detect_language
from support_assistant.models import Language


def test_admin_check() -> None:
    assert is_admin(1001, [1001, 1002]) is True
    assert is_admin(5, [1001]) is False
    assert is_admin(None, [1001]) is False


def test_keyboard_contains_feedback_and_manager() -> None:
    markup = answer_keyboard(Language.EN, "tg-1", offer_handoff=True)
    labels = [button.text for row in markup.inline_keyboard for button in row]
    assert "Helpful" in labels
    assert "Not helpful" in labels
    assert "Call a manager" in labels


def test_start_text_and_language() -> None:
    assert "Cedar Lane" in start_text(Language.EN)
    assert detect_language("Когда приедет курьер?") == Language.RU
    assert detect_language("When does the courier arrive?") == Language.EN
