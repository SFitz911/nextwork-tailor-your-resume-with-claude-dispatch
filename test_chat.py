"""Offline tests for chat.py (the model call is replaced by a stub)."""
import json, importlib
import pytest

@pytest.fixture
def chat(tmp_path, monkeypatch):
    monkeypatch.setenv("CHAT_HOME", str(tmp_path / "home"))
    import chat as m; m = importlib.reload(m)
    seen = []
    monkeypatch.setattr(m, "_llm", lambda msgs, num_predict=900: (seen.append(msgs), "Sure.\n```html\n<b>hi</b>\n```")[1])
    m.seen = seen; return m

def test_conversations_persist_rename_and_reopen(chat):
    cid = chat.new("first"); chat.say(cid, "hello"); chat.rename(cid, "Thank-you note")
    c = chat._load(cid); assert c["title"] == "Thank-you note" and len(c["messages"]) == 2
    assert [x["title"] for x in chat.listing()] == ["Thank-you note"]

def test_memory_and_instructions_reach_new_chats(chat):
    chat.set_instructions("Answer in bullet points."); cid = chat.new("a"); chat.say(cid, "Remember that I train 4 days a week")
    cid2 = chat.new("b"); chat.say(cid2, "What do you remember?")
    sys_prompt = chat.seen[-1][0]["content"]
    assert "bullet points" in sys_prompt and "I train 4 days a week" in sys_prompt

def test_artifacts_are_saved(chat):
    cid = chat.new("x"); _, arts = chat.say(cid, "make a page")
    assert arts and open(arts[0]).read() == "<b>hi</b>\n"
