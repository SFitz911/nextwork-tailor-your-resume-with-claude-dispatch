# Tailor Your Resume with Claude Dispatch

> 📚 **NextWork learning project.** This is a practice project I built while working through NextWork's [Tailor Your Resume with Claude Dispatch](https://nextwork.ai/projects/2c615e46-1f09-5ad9-8b62-0765be0a0db6) guide. It is part of my **Learning** portfolio and is fully separate from my production projects.

**Category:** Learning › Claude for Work & Life  
**Status:** 🟡 Partially completed

## Overview

A tailoring routine saves time only if it refuses to invent experience. My routine has an explicit 'what I can't honestly claim' section; I ran it on a made-up ad and resume and checked every line.

## Summary

Wrote a named 'tailor' routine in a local chat stand-in (fit summary, tailored resume from true facts only, cover letter, list of what I can't honestly claim), ran it on a made-up ad and resume, added interview questions as a fifth part, and asked for a phone-length version. Partial: no Cowork Skill, no URL scraping, no Dispatch pairing, and the model invented 'project management' and SQL use at the help desk while calling Python and a BI tool 'must have'.

The checks behind this are in [`docs/verification.txt`](docs/verification.txt).

## Skills & tools

Prompt engineering, Iterative prompting, Python, Local LLMs (Ollama)

## What I built

- `chat.py`: a small local stand-in for the vendor's chat app. It has saved conversations you can rename, list and reopen, custom instructions, a memory file read by every new chat, and artifacts saved as files. It runs on qwen2.5:3b through Ollama. `test_chat.py` covers it offline.
- `session.json`: my own prompts for a made-up person (none copied from the guide), run with `python chat.py run session.json`, which writes `docs/transcript.md`.
- `docs/transcript.md`: the routine, its output on the made-up ad, the interview questions and the short phone version.
- `docs/review.md`: my review of how the run went, including what the model got wrong.

## How to run

```bash
# needs Ollama with qwen2.5:3b
python chat.py run session.json      # replays my prompts, writes docs/transcript.md
python chat.py list | python chat.py show <id>
python -m pytest -q test_chat.py
```

## Verification

I ran the verification command on 2026-12-03. The full output is in [`docs/verification.txt`](docs/verification.txt).

```bash
/workspace/nextwork-portfolio/.venv/bin/python -m pytest -q -p no:cacheprovider test_chat.py && test -s docs/transcript.md && grep -q 'Northwind' docs/transcript.md && echo CHAT OK
```

## What isn't done, and why

This doesn't use Claude Cowork and Dispatch or its account: the app is a local stand-in and the model is qwen2.5:3b, which is much weaker than the vendor's model. Features that only exist in the vendor's product aren't reproduced. The job ad is pasted, not fetched from a URL, and there's no phone-to-desktop trigger.

---

Original project: <https://nextwork.ai/projects/2c615e46-1f09-5ad9-8b62-0765be0a0db6> · Part of my NextWork Learning portfolio ([hub](https://github.com/SFitz911/nextwork-portfolio)).
