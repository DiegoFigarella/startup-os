import importlib
from types import SimpleNamespace


def test_watched_includes_configured_categories_and_threads(monkeypatch) -> None:
    monkeypatch.setenv("DISCORD_GUILD_ID", "1")
    monkeypatch.setenv("DISCORD_CHANNEL_IDS", "10")
    monkeypatch.setenv("DISCORD_CATEGORY_IDS", "20")
    import bot
    importlib.reload(bot)

    category = SimpleNamespace(id=20)
    included = SimpleNamespace(id=11, parent=None, category=category)
    thread = SimpleNamespace(id=12, parent=included)
    excluded = SimpleNamespace(id=13, parent=None, category=SimpleNamespace(id=21))

    assert bot.watched(SimpleNamespace(id=10, parent=None, category=None))
    assert bot.watched(included)
    assert bot.watched(thread)
    assert not bot.watched(excluded)
