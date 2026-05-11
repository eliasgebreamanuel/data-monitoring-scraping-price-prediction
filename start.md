# Starting BIM and Coohom

Work from the **repository root** (the directory that contains `BIM/`, `Coohom/`, and `requirements.txt`).

## Prerequisites

- Python 3.10+ recommended
- Virtual environment (recommended)
- **PostgreSQL** if you use BIM/Coohom database features: configure the project root `.env` (see `.env.example`). Coohom SKU validation can use `materials` in Postgres via env vars in `Coohom/.env.example`.

## One-time setup

```bash
cd "/path/to/Wave 1"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate with `.venv\Scripts\activate`.

## BIM microservice (HTTP API)

The BIM service is a **FastAPI** app exposed with **uvicorn**. Run it from the repo root so the `BIM` package resolves.

```bash
cd "/path/to/Wave 1"
source .venv/bin/activate
uvicorn BIM.main:app --reload --host 0.0.0.0 --port 8000
```

- **Health check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- **Interactive API docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Route prefixes include `/bim/qa`, `/bim/qto`, and the BOQ prefix from `BIM` config.

Production-style run (no auto-reload): drop `--reload`.

## Coohom microservice (HTTP API)

The Coohom service is a **FastAPI** app (same pattern as BIM). Run it from the repo root so the `Coohom` package resolves.

1. Copy `Coohom/.env.example` to `Coohom/.env` and set credentials your contract requires (for example `COOHOM_API_KEY`, `COOHOM_API_SECRET`, and often `COOHOM_APP_UID`). See **Coohom** in `README.md` for registration and signing notes.
2. Start the API (use another port if BIM already uses `8000`):

```bash
cd "/path/to/Wave 1"
source .venv/bin/activate
uvicorn Coohom.main:app --reload --host 0.0.0.0 --port 8001
```

- **Health check:** [http://127.0.0.1:8001/health](http://127.0.0.1:8001/health)
- **Interactive API docs:** [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)
- API routes are under `/coohom`: project basic (and v2), IFC import + status, and BOM from project — see `/docs` for paths and parameters.

Production-style run: drop `--reload`. Adjust `--port` as needed.

### Library usage without uvicorn

You can still import the package and call `Coohom/utility/getters.py` or `coohom_client.py` from scripts. If something does not resolve as a package, from the repo root use `export PYTHONPATH=.` (or `PYTHONPATH=. python ...`).

### Tests

```bash
python3 -m pytest Coohom/test/test_coohom_client.py -v
```

## Running both sides in practice

| Piece | What you start |
| ----- | ---------------- |
| **BIM** | `uvicorn BIM.main:app --reload --port 8000` (long-running terminal) |
| **Coohom** | Configure `Coohom/.env`, then `uvicorn Coohom.main:app --reload --port 8001` (second terminal; pick a free port if `8001` is taken) |

For database-backed tests across services, see `README.md` (“Running the database CRUD tests”).

## User microservice (HTTP API)

The User service is a **FastAPI** app (same pattern as BIM/Coohom). Run it from the repo root so the `ils_ai_re.User` package resolves.

```bash
cd "/path/to/Wave 1"
source .venv/bin/activate
uvicorn User.main:app --reload --host 0.0.0.0 --port 8003
```

- **Health check:** [http://127.0.0.1:8010/health](http://127.0.0.1:8010/health)
- **Interactive API docs:** [http://127.0.0.1:8010/docs](http://127.0.0.1:8010/docs)
- Registration endpoint: `POST /user/register`
