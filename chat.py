"""A small local stand-in for a chat assistant app (Claude.ai / ChatGPT / Gemini), backed by a local Ollama model.
Features the guides use: saved conversations you can rename, list, and reopen; project/custom instructions (system prompt);
a memory file the assistant reads in every new chat; and artifacts (HTML/SVG/CSV blocks in a reply are saved as files).
CLI:  python chat.py new "title"            -> prints conversation id
      python chat.py say <id> "message"     -> sends a turn, prints the reply
      python chat.py rename <id> "new title" | list | show <id> | remember "fact" | memory
      python chat.py run script.json         -> runs a scripted session (what the guide asks you to type), writes transcript.md
Env: MODEL (default qwen2.5:3b), OLLAMA_URL, CHAT_HOME (default ./chat-data)"""
import datetime, json, os, re, sys, time, urllib.request, uuid
from pathlib import Path

MODEL = os.environ.get("MODEL", "qwen2.5:3b")
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
HOME = Path(os.environ.get("CHAT_HOME", "chat-data"))
CONV, ART, MEM, INSTR = HOME / "conversations", HOME / "artifacts", HOME / "memory.json", HOME / "instructions.md"


def _llm(messages, num_predict=None):
    # whole HTML/SVG pages need more room than a chat reply; artifact sessions get a larger budget
    num_predict = num_predict or (2200 if os.environ.get("CHAT_ARTIFACTS") == "1" else 650)
    body = json.dumps({"model": MODEL, "messages": messages, "stream": False,
                       "options": {"temperature": 0.4, "num_predict": num_predict, "num_ctx": 8192, "num_thread": int(os.environ.get("CHAT_THREADS", "4"))}}).encode()
    req = urllib.request.Request(OLLAMA + "/api/chat", body, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=1800))["message"]["content"].strip()


def _load(cid): return json.loads((CONV / f"{cid}.json").read_text())
def _save(c): CONV.mkdir(parents=True, exist_ok=True); (CONV / f"{c['id']}.json").write_text(json.dumps(c, indent=1))
def memory(): return json.loads(MEM.read_text()) if MEM.exists() else []


def remember(fact):
    m = memory(); m.append(fact); HOME.mkdir(parents=True, exist_ok=True); MEM.write_text(json.dumps(m, indent=1)); return m


def set_instructions(text): HOME.mkdir(parents=True, exist_ok=True); INSTR.write_text(text)


def new(title="New chat"):
    c = {"id": uuid.uuid4().hex[:8], "title": title, "created": datetime.datetime.now().isoformat(timespec="seconds"), "messages": []}
    _save(c); return c["id"]


def system_prompt():
    parts = ["You are a helpful assistant in a chat app."]
    if INSTR.exists(): parts.append("Instructions from the user (apply to every chat):\n" + INSTR.read_text())
    if memory(): parts.append("Things the user asked you to remember:\n" + "\n".join(f"- {m}" for m in memory()))
    if os.environ.get("CHAT_ARTIFACTS") == "1":   # like enabling artifacts: only for guides that build an interactive page
        parts.append("If you produce an interactive page, put it in one ```html code block.")
    return "\n\n".join(parts)


def save_artifacts(cid, text):
    out = []
    for i, (lang, code) in enumerate(re.findall(r"```(html|svg|csv)\n(.*?)```", text, re.S)):
        ART.mkdir(parents=True, exist_ok=True); p = ART / f"{cid}-{len(list(ART.glob(cid + '-*')))+1}.{lang}"
        p.write_text(code); out.append(str(p))
    return out


def say(cid, text):
    c = _load(cid)
    if re.match(r"\s*remember (that )?", text, re.I):           # explicit memory requests are stored, like the apps do
        remember(re.sub(r"^\s*remember (that )?", "", text, flags=re.I).strip())
    msgs = [{"role": "system", "content": system_prompt()}] + c["messages"] + [{"role": "user", "content": text}]
    t0 = time.time(); reply = _llm(msgs)
    c["messages"] += [{"role": "user", "content": text}, {"role": "assistant", "content": reply, "secs": round(time.time() - t0)}]
    _save(c); arts = save_artifacts(cid, reply)
    return reply, arts


def rename(cid, title): c = _load(cid); c["title"] = title; _save(c)
def listing(): return sorted((json.loads(p.read_text()) for p in CONV.glob("*.json")), key=lambda c: c["created"]) if CONV.exists() else []


def run(script_path):
    """Script: {"title": ..., "steps": [{"say": "..."}|{"new": "title"}|{"rename": "t"}|{"instructions": "..."}|{"remember": "..."}|{"reopen": true}|{"heading": "..."}]}"""
    s = json.loads(Path(script_path).read_text())
    if s.get("artifacts"): os.environ["CHAT_ARTIFACTS"] = "1"
    L = [f"# {s.get('title', 'Chat session')}\n", f"_Local chat app (`chat.py`) on **{MODEL}** via Ollama, {datetime.date.today()}. "
         + s.get("note", "This stands in for the vendor's chat app; the prompts are the guide's, with fictional details.") + "_\n"]
    cid = None
    for st in s["steps"]:
        if "heading" in st: L.append(f"\n## {st['heading']}\n")
        elif "instructions" in st: set_instructions(st["instructions"]); L.append(f"**Saved instructions:**\n\n```text\n{st['instructions']}\n```\n")
        elif "remember" in st: remember(st["remember"]); L.append(f"**Saved to memory:** {st['remember']}\n")
        elif "new" in st: cid = new(st["new"]); L.append(f"**New chat:** \"{st['new']}\" (`{cid}`)\n")
        elif "rename" in st: rename(cid, st["rename"]); L.append(f"**Renamed chat** `{cid}` → \"{st['rename']}\"\n")
        elif "reopen" in st:
            c = _load(cid); L.append(f"**Reopened** \"{c['title']}\" from disk: {len(c['messages'])//2} turns saved. Last reply:\n\n> " + c["messages"][-1]["content"].replace("\n", "\n> ") + "\n")
        elif "say" in st:
            cid = cid or new(s.get("title", "Chat"))
            reply, arts = say(cid, st["say"])
            L += [f"**You:**\n\n```text\n{st['say']}\n```\n", f"**Assistant** ({_load(cid)['messages'][-1]['secs']}s):\n\n{reply}\n"]
            if arts: L.append("_Artifacts saved: " + ", ".join(f"`{a}`" for a in arts) + "_\n")
    out = Path(s.get("out", "docs/transcript.md")); out.parent.mkdir(parents=True, exist_ok=True); out.write_text("\n".join(L))
    print(f"wrote {out}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(0)
    cmd = a[0]
    if cmd == "new": print(new(a[1] if len(a) > 1 else "New chat"))
    elif cmd == "say": r, arts = say(a[1], a[2]); print(r); [print("artifact:", x) for x in arts]
    elif cmd == "rename": rename(a[1], a[2])
    elif cmd == "list": [print(c["id"], c["title"], len(c["messages"]) // 2, "turns") for c in listing()]
    elif cmd == "show": [print(f"{m['role']}: {m['content']}\n") for m in _load(a[1])["messages"]]
    elif cmd == "remember": print(remember(a[1]))
    elif cmd == "memory": print(json.dumps(memory(), indent=1))
    elif cmd == "run": run(a[1])
