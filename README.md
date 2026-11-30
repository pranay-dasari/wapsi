# WAPSI

A voice-first returns inspection assistant for small Indian fashion sellers. The person at
the returns table speaks in Hinglish, Hindi or English, records a short video as proof,
corrects by voice, and approves. WAPSI saves an inspection record.

Hackathon prototype. Theme: livelihoods and small business.

## Run

You need Docker.

```bash
docker compose up --build
```

Open http://localhost:8000 in Chrome. No `.env` file and no keys are needed.

If port 8000 is busy, change the first number in `ports` in `docker-compose.yml`, for example
`"8010:8000"`.

To erase all records and videos:

```bash
docker compose down -v
```

## The flow

1. Pick one of 5 sample orders, or say or type its ID.
2. Speak (or type) what you see: "Item sahi hai, collar pe stain hai".
3. Optionally record a video of up to 60 seconds while speaking, or upload one.
4. WAPSI shows and reads back the observations, item match and proposed action.
5. Correct it by voice or text: "Stain nahi, dhaaga nikla hai".
6. Approve or Reject. Only then is the record final.
7. The record, with its video, is in the history list.

### Hands-free

For when both hands are holding the garment. Tap **Start hands-free** once (and
**Record video** first, if you want proof), then say the order number, describe the item,
and end with **"check karo"** (or pause, then say only **"done"**). Speak any correction, or say
**"next order"** on its own.
The mic pauses while WAPSI speaks. Approve and Reject stay as taps on purpose, so a
misheard word cannot make a record final.

## What is real and what is not

| Part | Status |
|---|---|
| Orders | **Sample data.** Five made-up orders. No Shopify, OMS or shop is connected. |
| Reading the words (no key) | **Keyword rules, not AI.** A fixed word list. Every result is labelled. |
| Reading the words (with a model) | Optional language model. **Tested only against a fake server, never a real provider.** |
| Choosing the action | Fixed backend rules, with or without a model. |
| Speech to text | The browser's Web Speech API. Chrome sends the audio to Google. |
| Read-back | The browser's `speechSynthesis`, using voices on your computer. |
| Video | Real recording and storage on local disk. **Never analysed.** |
| "Claim draft" | A label on the record. **No claim is written or filed.** |
| "Restock" | A label on the record. **No stock system is updated.** |
| Records | Real, in SQLite on a Docker volume. |

WAPSI does not detect fraud, does not grade items, and never calls anyone fraudulent.

## How the action is chosen

1. **Manual review**, if the order is unknown, the speaker sounds unsure, the input is not
   understood, or nobody said whether it is the right item. This wins over the rest.
2. **Claim draft**, for a wrong item or colour, a stain, a tear or a missing tag.
3. **Manual review**, for other problems (for example a loose thread or a broken button).
4. **Restock**, only if the item matches and no problem is reported. With keyword rules,
   every word must also be known.

So "Collar pe stain hai, tag missing hai" alone gives manual review: it does not say whether
this is the right item. Add "item sahi hai" to get a claim draft.

An order can have only one approved inspection. A second one is warned about and blocked.
Repeating an approval changes nothing.

## Architecture

One container, one port.

```
Browser (React)                           FastAPI (port 8000)
  mic    -> Web Speech API -> text  --->    parser.py (keyword rules)
                                              or llm.py (optional model, text only)
                                            rules.py  (chooses the action)
  camera -> MediaRecorder  -> file  --->    video.py  (checks and stores the file)
  read-back <- speechSynthesis              db.py     -> SQLite + videos in /data
```

State machine: `proposed -> approved | rejected`. Analysis happens in the same request that
creates a record, so a new record starts as `proposed`; `draft` exists in the schema but is
not used by the screen.

| Path | Purpose |
|---|---|
| `backend/app/main.py` | API and static files |
| `backend/app/parser.py`, `correction.py` | Keyword reading and corrections |
| `backend/app/rules.py` | Action rules |
| `backend/app/llm.py`, `analyse.py` | Model adapter, validation and fallback |
| `backend/app/video.py` | Video limits and storage |
| `backend/app/db.py` | SQLite |
| `frontend/src/` | React screen |

### API

| Method and path | Does |
|---|---|
| `GET /api/health` | Says whether a key is set (never returns it) |
| `GET /api/orders` | The sample orders |
| `GET /api/inspections` | History, newest first |
| `POST /api/inspections` | Form: `order_id`, `transcript`, optional `video`. Returns a proposal |
| `POST /api/inspections/{id}/correct` | JSON: `text` |
| `POST /api/inspections/{id}/decision` | JSON: `decision` = `approve` or `reject` |
| `GET /api/inspections/{id}/video` | Plays the saved video |

## Voice

Use Chrome. Voice input needs the internet and a microphone, and works only on `localhost`
or HTTPS. WAPSI itself receives only the text, but **Chrome sends your audio to Google** to
produce it. Choose `hi-IN` or `en-IN`. The text boxes always work, so you can type, or use a
dictation tool that types into them.

## Video

Evidence only. WebM, MP4 or MOV, up to 50 MB and 60 seconds. The server enforces size and
type. The 60-second limit is enforced by the browser only, and cannot be checked for an
uploaded file whose length the browser cannot read.

## Language model (optional)

Copy `.env.example` to `.env`, set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` for an
OpenAI-compatible chat completions API (take the model name from the provider's docs), and
run `docker compose up --build` again. `.env` is ignored by git.

- Sent to the provider: the transcript, and for a correction also the earlier findings.
  Never the video or the order details.
- The answer must match a fixed schema (Pydantic). On an error, bad answer or timeout
  (12 seconds), keyword rules are used and the screen says so.
- The model never chooses the action. A restock is refused if the keyword rules hear a
  problem the model missed.

## Limits

- **No login.** Port 8000 is open to your network, so anyone who can reach this computer can
  see and approve records. Run it only on a network you trust.
- A phone cannot use it as it stands: it is not served over HTTPS.
- The keyword parser knows a limited set of words and spellings. Unusual phrasing and long
  sentences without pauses can be read wrongly. Check the proposal before approving.
- A correction that names two places and a "no" is not guessed at: it goes to manual review.
  Casual replies such as "no" or "that is wrong" are not understood either.
- Spoken order numbers are read digit by digit ("one zero one", not "one oh one").
- Another website open in the same browser could create records (not approve them), and the
  server does not check the host name. `/docs` is open.
- A decision cannot be undone from the screen.
- Browser recordings may show no total length and may not allow skipping.
- Videos stay on disk until you remove the Docker volume, including those of rejected
  records.
- Microphone and camera behaviour varies by browser. Automated checks used stand-ins.

## Tests

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```

`tests/test_acceptance.py` covers: clean item, stain, missing tag, wrong colour, spoken
correction (as text), unclear input, unknown order and repeat approval.

A demo script is in [docs/DEMO.md](docs/DEMO.md).
