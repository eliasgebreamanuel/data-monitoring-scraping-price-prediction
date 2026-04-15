1. Create a virtual environment

```
python3 -m venv env
```

1. Install requirements and dependencies

```
pip3 install -r requirements.txt
```

1. Run the BIM Microservice

```
python3 -m BIM.test
```

1. Run BIM microservice

```
uvicorn BIM.main:app --reload
```

1. Run QA report Main

```
python -m BIM.qa_main
```

1. Run QA report test

```
python -m pytest BIM/test_qa.py 
```

---

## Scraper (supplier bots)

Reusable scraper skeleton and supplier bots (e.g. Tomassini wardrobes, Natuzzi). By default the Tomassini bot walks every URL in each supplier’s `listing_paths` in `Scraper/config.py` (inside `SUPPLIER_WEBSITES`), paginates listings, fetches product details, and writes CSV. Natuzzi uses the same config shape with its own listing paths.

**Prerequisites:** Python 3 (e.g. 3.10+).

### Steps to run the Scraper (from scratch)

Use the `Scraper/` directory as the working directory (`config.py`, `run_bot.py`, `run_natuzzi_bot.py`, etc. live there).

1. **Create and activate a virtual environment** (from the repository root or anywhere you keep the venv):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows: `.venv\Scripts\activate` — you should see `(.venv)` in your shell prompt.

2. **Install dependencies** (from the repository root, using the root `requirements.txt`):

```bash
pip install -r requirements.txt
```

3. **(Optional)** Change URLs or pagination — edit `Scraper/config.py`: `SUPPLIER_WEBSITES` / `listing_paths`, `LISTING_PAGES_TO_SCRAPE`, etc.

4. **Run the Tomassini bot** (from `Scraper/`):

```bash
cd Scraper
python run_bot.py
```

You should see logs and a message like: `Done. Wrote 28 products to …/Scraper/output/tomassini_wardrobes.csv`.

5. **Natuzzi** (Cloudflare): use **FlareSolverr** in Docker, then run the Natuzzi bot from `Scraper/`:

```bash
docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
cd Scraper
FLARESOLVERR_URL=http://localhost:8191/v1 python run_natuzzi_bot.py
```

Output: `Scraper/output/natuzzi_editions.csv`. Without `FLARESOLVERR_URL`, the bot falls back to undetected-chromedriver (headed by default; pass `--headless` to run headless).

6. **Output** — CSV files under `Scraper/output/` (e.g. `tomassini_wardrobes.csv`, `natuzzi_editions.csv`).

### Run the bot without activating the venv

From `Scraper/` (adjust the path to `.venv` if yours is not next to `Scraper/`):

```bash
../.venv/bin/python run_bot.py
```

On Windows: `..\.venv\Scripts\python run_bot.py`

### Run Scraper-related tests

From the **repository root**, Scraper supplier / DB tests are part of the Wave 1 pytest command — see [Running the database CRUD tests](#running-the-database-crud-tests).

---

## Coohom (global API client)

Python helpers live under `**Coohom/**` (`coohom_client.py`, `utility/getters.py`). They call `**https://api.coohom.com**` for team tags, project list, **i18n design list** (`GET /global/i18n-design/list` — same style of paginated `result` / `count` / `totalCount` as the global design list, but signing includes `appuid`; getter `list_i18n_design_projects`, FastAPI **`GET /coohom/projects`** on `Coohom.main:app`), global design basic, **global design items** (`/global/design/{designId}/item`, paginated “Obtain BOM from project” style payload), **global floor plan basic** (`/global/floorplan/{planId}/basic`), IFC import, and enterprise register; `**https://openapi.kujiale.com`** for **floor plan basic v2** (multi-storey); and the **SaaS Open API** on `www` for the **BOM listing** flow (init → optional sync → furniture detail), using the documented signing modes per route.

### Configuration

1. Copy `**Coohom/.env.example`** to `**Coohom/.env**` (same folder as `coohom_client.py`). Do not commit `.env`.
2. Set at least `**COOHOM_API_KEY**`, `**COOHOM_API_SECRET**`, and `**COOHOM_APP_UID**`.
3. `**GET /global/design/list**` (project list) only works for an `**appuid` that is registered** via Coohom enterprise registration. If you see `user not registered`, either register that user (`enterprise_register` / Postman **Register API**) or call the list with a registered id, e.g. `list_user_design_projects(appuid='abz_ils')`, or set `**COOHOM_APP_UID`** to that registered id.
4. Optional: `**COOHOM_IFC_APPUID**` if IFC import uses a different registered user than `**COOHOM_APP_UID**`.
5. Importable Postman collection (env-based scripts, no secrets in the file): `**Coohom/postman/Coohom.postman_collection.json**`.

### How to run (repository root)

Always run from `**ils_ai_re**` (the directory that contains `**Coohom/**`, `BIM/`, `requirements.txt`, etc.) so the `Coohom` package resolves:

```bash
cd /path/to/ils_ai_re
```

Use `**PYTHONPATH=.**` (or an activated venv with the project root on `PYTHONPATH`):

```bash
export PYTHONPATH=.
# or prefix each command: PYTHONPATH=. python3 ...
```

### Example one-liners

**List projects** for a registered user (response includes `result`, `count`, `totalCount`):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import list_user_design_projects; import json; print(json.dumps(list_user_design_projects(appuid='YOUR_REGISTERED_APPUID'), indent=2, default=str))"
```

If `**COOHOM_APP_UID**` in `.env` is already registered, you can omit `appuid=`:

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import list_user_design_projects; import json; print(json.dumps(list_user_design_projects(), indent=2, default=str))"
```

**I18n design list** (`GET /global/i18n-design/list` — Postman-style sign with `appuid`; optional query `start`, `num` on the HTTP API):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import list_i18n_design_projects; import json; print(json.dumps(list_i18n_design_projects(extra_params={'start': 0, 'num': 50}), indent=2, default=str))"
```

**Coohom FastAPI** (OpenAPI at `/docs`; includes **Get Project Designs** → `/coohom/projects`):

```bash
uvicorn Coohom.main:app --reload --host 0.0.0.0 --port 8001
```

**Team project tags** (folders):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import get_team_project_tags; import json; print(json.dumps(get_team_project_tags(), indent=2, default=str))"
```

**Global design / plan basic** (no `appuid` query by default, matching Postman):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import get_global_project_basic; import json; print(json.dumps(get_global_project_basic('YOUR_PLAN_ID'), indent=2, default=str))"
```

**Floor plan basic** (`GET /global/floorplan/{planId}/basic` — [Open Platform doc](https://open.coohom.com/pub/saas/open-platform/doc-detail?app_id=1&node_id=339&node_type=0&doc_tab=doc)):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import get_global_floorplan_basic; import json; print(json.dumps(get_global_floorplan_basic('YOUR_PLAN_ID'), indent=2, default=str))"
```

**Floor plan basic v2** (multi-storey on `openapi.kujiale.com` — [doc](https://open.coohom.com/pub/saas/open-platform/doc-detail?app_id=1&node_id=149&node_type=1&doc_tab=doc)):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import get_floorplan_basic_v2; import json; print(json.dumps(get_floorplan_basic_v2('YOUR_PLAN_ID'), indent=2, default=str))"
```

Optional one storey: add `level=1` (or `-1` for basement) inside the call.

**Global design items** (paginated `GET /global/design/{designId}/item` — Coohom global API, same signing as global basic):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import get_global_design_items; import json; print(json.dumps(get_global_design_items('YOUR_DESIGN_ID', start=0, num=20), indent=2, default=str))"
```

**Obtain BOM from project** (SaaS flow: listing init → furniture / soft outfit detail; set `**COOHOM_APP_UID**` and BOM signing env vars as in `Coohom/.env.example` if the API returns sign errors):

```bash
PYTHONPATH=. python3 -c "from Coohom.utility.getters import obtain_bom_from_project; import json; print(json.dumps(obtain_bom_from_project('YOUR_DESIGN_ID'), indent=2, default=str))"
```

To run a **listing sync** before detail (when your contract requires it): `obtain_bom_from_project('YOUR_DESIGN_ID', sync_before_detail=True)`.

### Run Coohom client unit tests

From the **repository root**, `coohom_client` tests mock HTTP (no real API calls or `.env` required for signing/URL checks):

```bash
python3 -m pytest Coohom/test/test_coohom_client.py -v
```

---

## Database (Wave 1) and CRUD modules

PostgreSQL settings are loaded from the **project root `.env`** (see `.env.example`). Shared helpers live under `**db/**` (e.g. `connection.py`, `schema.sql`, `apply_schema.py`).

Each microservice keeps its own `**database/**` package (independent code, same physical database in dev):


| Location                | Role                                                                                |
| ----------------------- | ----------------------------------------------------------------------------------- |
| `**db/**`               | Connection, schema application, shared PostgreSQL setup                             |
| `**Scraper/database/**` | `SupplierOperations`, `SupplierMaterialOperations` (suppliers, `supplier_material`) |
| `**BIM/database/**`     | `MaterialsOperations` (`materials` table)                                           |
| `**Coohom/database/**`  | `MaterialsOperations` (`materials` table), separate copy for service independence   |


---

## Running the database CRUD tests

From the **repository root** (with venv activated and PostgreSQL reachable per `.env`):

```bash
pytest Scraper/test/test_db.py BIM/test/test_bim_materials_db.py Coohom/test/test_coohom_materials_db.py -v
```

This runs the full Wave 1 DB test suite (Scraper supplier + supplier_material, BIM materials, Coohom materials). All tests should pass when the DB and schema are configured correctly.
