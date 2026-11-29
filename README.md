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

## What it does

- Five made-up sample orders, stored in SQLite. No shop or OMS is connected.
- Speak or type the order ID, the inspection and corrections. The proposal is read back.
- Optional video evidence (record or upload), saved on local disk and played back.
- Approve or reject. Only then is a record final (`proposed` to `approved` or `rejected`).
- Approving twice changes nothing. An order can have only one approved inspection.
- **Approving only saves the record.** No claim is filed and no stock is updated.

Records and videos are kept in a Docker volume. `docker compose down -v` erases them.

## Video

The video is **evidence only and is never analysed**, by rules or by a model. Limits:
WebM, MP4 or MOV, 50 MB, 60 seconds. The server enforces size and type. The 60 second
limit is enforced by the browser only, and cannot be checked for an uploaded file whose
length the browser cannot read.

## Language model (optional)

Copy `.env.example` to `.env` and set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` for
any OpenAI-compatible chat completions API, then run `docker compose up --build` again.

- Sent to the provider: the transcript, and for a correction also the earlier findings.
  Never the video or the order details.
- The answer is checked against a fixed schema. On any error, bad answer or timeout
  (12 seconds), the keyword rules are used and the screen says so.
- The model never chooses the action. Backend rules do, and a restock is refused if the
  keyword rules hear a problem the model missed.
- **Tested only against a fake server so far, not against a real model.**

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
