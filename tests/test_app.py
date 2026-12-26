import asyncio
import runpy
import shutil
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, Mock

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def bot(tmp_path, monkeypatch):
    path = shutil.copy(ROOT / "main.py", tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", " test-only ")
    ui = Mock()
    ui.on_message = ui.on_chat_start = lambda handler: handler
    ui.Message.return_value.send = AsyncMock()
    client = Mock()
    create = AsyncMock(return_value=Obj(choices=[Obj(message=Obj(content="answer"))]))
    client.return_value.chat.completions.create = create
    monkeypatch.setitem(sys.modules, "chainlit", ui)
    monkeypatch.setitem(sys.modules, "openai", Obj(AsyncOpenAI=client))
    return Obj(load=lambda: runpy.run_path(path), ui=ui, client=client, create=create)


def test_missing_key_rejected_before_client_init(bot, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "   ")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        bot.load()
    bot.client.assert_not_called()


def test_reply_and_empty_input(bot):
    handle = bot.load()["on_message"]
    assert bot.client.call_args.kwargs["api_key"] == "test-only"
    asyncio.run(handle(Obj(content="   ")))
    bot.create.assert_not_called()
    asyncio.run(handle(Obj(content="hello")))
    bot.ui.Message.assert_called_with(content="answer")


def test_no_provider_details_in_errors(bot, capsys):
    bot.create.side_effect = RuntimeError("sensitive provider detail")
    asyncio.run(bot.load()["on_message"](Obj(content="hello")))
    content = bot.ui.Message.call_args.kwargs["content"]
    assert "temporarily unavailable" in content and "sensitive" not in content
    assert capsys.readouterr() == ("", "")


def test_browser_origins_are_local():
    config = tomllib.loads((ROOT / ".chainlit/config.toml").read_text(encoding="utf-8"))
    assert set(config["project"]["allow_origins"]) == {
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    }
