# WAPSI

A voice-first returns inspection assistant for small Indian fashion sellers. Hackathon prototype.

## Run

```bash
docker compose up --build
```

Open http://localhost:8000. No `.env` file and no keys are needed.

If port 8000 is busy:

```bash
WAPSI_PORT=8010 docker compose up --build
```

## Status

Step 4 of 7.

- Five made-up sample orders, stored in SQLite. No shop or OMS is connected.
- Speak or type the order ID, the inspection and corrections (Hindi, Hinglish, English).
  The proposal is read back aloud.
- Words are read by a **keyword parser, not AI**. Nothing is final.
- Not built yet: video, model, approval.

Records are kept in a Docker volume. `docker compose down -v` erases them.

## Voice

Use Chrome. Voice input is the browser's Web Speech API: Chrome sends the audio to
Google to turn it into text. WAPSI itself receives only the text. Voice needs the
internet and a microphone, and works only on `localhost` or HTTPS. Without it, type,
or use any dictation tool that types into the text boxes. Read-back uses the voices
installed on your computer.

## How the action is chosen

1. Manual review, if the order is unknown, the speaker sounds unsure, nothing is
   understood, or nobody said whether it is the right item.
2. Claim draft, for a wrong item or colour, a stain, a tear or a missing tag.
3. Manual review, for other problems (for example a loose thread or a broken button).
4. Restock, only if the item matches, no problem is reported and every word was understood.

The keyword parser knows a fixed list of words. Unusual phrasing, spelling variants
and long unpunctuated sentences can be read wrongly, so check before approving.

## Tests

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```
