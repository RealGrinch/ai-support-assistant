from support_assistant.config import Settings


def test_admin_ids_parsed_from_csv() -> None:
    settings = Settings(telegram_admin_ids="10, 20,30", _env_file=None)
    assert settings.telegram_admin_ids == [10, 20, 30]


def test_empty_admin_ids() -> None:
    settings = Settings(telegram_admin_ids="", _env_file=None)
    assert settings.telegram_admin_ids == []
