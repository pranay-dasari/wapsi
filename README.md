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

Step 1 of 7: skeleton only. The screen shows whether a model key is set. No orders,
voice, video, analysis or approval yet.

## Tests

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```
