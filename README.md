# Local AI-Powered CRUD API

A Python backend built with **FastAPI + SQLite + Ollama (local Llama)** and deployed as a **systemd** background service. No paid API keys and no cloud inference — every request and model run stays on your machine.

## What it does

- **CRUD API** — `GET`, `POST`, `PUT`, `DELETE` on `/notes`, persisted in SQLite (`data/app.db`).
- **Local AI endpoint** — `POST /ai/ask` sends a question to a local Llama model served by Ollama, returns the answer, and saves the Q&A pair in the `ai_history` table (`GET /ai/history`).
- **Background service** — `deploy/local-ai-crud-api.service` runs Uvicorn under `systemctl`, restarts automatically after crashes, and writes logs to `journalctl`.

```
HTTP client ──> FastAPI (Uvicorn :8000)
                    ├── /notes      ──> SQLite (notes)
                    ├── /notes/{id} ──> SQLite (notes)
                    ├── /ai/ask     ──> Ollama /api/generate (local Llama)
                    │                  └──> SQLite (ai_history)
                    └── /ai/history ──> SQLite (ai_history)
```

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/download) with a local model, e.g. `ollama pull llama3.2:1b`
- Linux with `systemd` (for the service deployment)

## Quick start (local development)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt

# start Ollama in another terminal and pull a model
ollama serve
ollama pull llama3.2:1b

# run the API with auto-reload
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive Swagger docs: http://127.0.0.1:8000/docs

## Configuration

All settings come from environment variables (optionally a `.env` file copied from `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `APP_DB_PATH` | `data/app.db` | SQLite database file |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Local Ollama server |
| `OLLAMA_MODEL` | `llama3.2:1b` | Default Llama model |
| `OLLAMA_TIMEOUT` | `120` | Seconds to wait for generation |

`POST /ai/ask` also accepts an optional `"model"` field to override the default per request.

## API usage

```bash
# Health (shows whether Ollama is reachable)
curl http://127.0.0.1:8000/health

# Create a note
curl -X POST http://127.0.0.1:8000/notes \
  -H 'Content-Type: application/json' \
  -d '{"title": "Day 1", "content": "Set up FastAPI and SQLite"}'

# List / read / update / delete
curl http://127.0.0.1:8000/notes
curl http://127.0.0.1:8000/notes/1
curl -X PUT http://127.0.0.1:8000/notes/1 \
  -H 'Content-Type: application/json' -d '{"title": "Day 1 (done)"}'
curl -X DELETE http://127.0.0.1:8000/notes/1

# Ask the local Llama model (answer is saved to ai_history)
curl -X POST http://127.0.0.1:8000/ai/ask \
  -H 'Content-Type: application/json' \
  -d '{"question": "Explain REST APIs in two sentences."}'

# Read saved Q&A history
curl http://127.0.0.1:8000/ai/history
```

If Ollama is not running or the model is not pulled, `/ai/ask` returns `503 Service Unavailable` with an actionable message; CRUD endpoints keep working.

## Deploy as a systemd service

```bash
chmod +x deploy/install.sh
./deploy/install.sh
```

That creates the virtualenv, installs dependencies, copies the unit into `~/.config/systemd/user/`, and enables + starts it. Manage it with:

```bash
systemctl --user status local-ai-crud-api
systemctl --user restart local-ai-crud-api
journalctl --user -u local-ai-crud-api -f
```

To keep user services running after logout on a server: `sudo loginctl enable-linger "$USER"`.

## Screenshots

1. **Ollama model list and a local Llama reply** (`/api/generate` with `llama3.2:1b`)  
   ![Ollama list and model reply](screenshots/01-ollama-list-and-generate.png)

2. **Swagger `/docs` with all endpoints and a successful `POST /notes` (201)**  
   ![Swagger docs and successful request](screenshots/02-swagger-docs-and-request.png)

3. **CRUD, `/ai/ask`, `/ai/history`, and proof that data survives a service restart**  
   ![AI ask, history and persistence](screenshots/03-ai-ask-and-history.png)

4. **`systemctl status` after `SIGKILL` — the service auto-restarted with a new Main PID**  
   ![Systemd auto-restart](screenshots/04-service-auto-restart.png)

5. **`journalctl` logs showing the service's HTTP requests**  
   ![Journalctl logs](screenshots/05-journalctl-logs.png)

## A problem I faced and how I solved it

The first Ollama install failed with `This version requires zstd for extraction` because `zstd` was missing on the machine. Installing it with `sudo apt install -y zstd` and re-running the Ollama install script fixed it; I then verified `/health` reported `ollama_reachable: true` and `/ai/ask` returned a real answer from `llama3.2:1b`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

Tests cover the full CRUD lifecycle, `/ai/ask` persistence, and the `503` error path with Ollama stubbed out (no model download needed to run them).

## Project structure

```
app/
  config.py      # env-driven settings
  database.py    # SQLite schema + CRUD helpers
  schemas.py     # Pydantic models
  ollama.py      # async local Ollama client
  main.py        # FastAPI routes + lifespan
deploy/
  local-ai-crud-api.service
  install.sh
tests/test_api.py
```
