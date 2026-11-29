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

Step 2 of 7.

- Five made-up sample orders, stored in SQLite. No shop or OMS is connected.
- A typed inspection can be saved as a **draft** and appears in the history list.
- Not built yet: analysis, voice, video, correction, approval.

Records are kept in a Docker volume. `docker compose down -v` erases them.

## Tests

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```
