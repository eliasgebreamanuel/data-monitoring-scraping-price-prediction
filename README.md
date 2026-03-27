1. Create a virtual environment
```
python3 -m venv env
```

2. Install requirements and dependencies
```
pip3 install -r requirements.txt
```

3. Run the BIM Microservice
```
python3 -m BIM.test
```

4. Run BIM microservice
```
uvicorn BIM.main:app --reload
```
5. Run QA report Main 
```
python -m BIM.qa_main
```

6. Run QA report test
```
python -m pytest BIM/test_qa.py 
```

---

## Scraper (supplier bots)

Reusable scraper skeleton and supplier bots (e.g. Tomassini wardrobes, Natuzzi). The bot fetches product listing and detail pages from config-defined URLs and exports results to CSV.

**Prerequisites:** Python 3 (e.g. 3.10+).

### Steps to run the Scraper (from scratch)

Use the **`Scraper/`** directory as the working directory (it contains `config.py`, `run_bot.py`, etc.).

1. **Create and activate a virtual environment** (from repo root or anywhere):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows: `.venv\Scripts\activate`

2. **Install dependencies** (from repo root, using the root `requirements.txt`, or install Scraper-specific deps if you maintain a separate list):

```bash
pip install -r requirements.txt
```

3. **(Optional)** Change URLs or number of pages — edit **`Scraper/config.py`**: `SUPPLIER_WEBSITES`, `LISTING_PAGES_TO_SCRAPE`, etc.

4. **Run the bot** (from **`Scraper/`**):

```bash
cd Scraper
python run_bot.py
```

You should see logs and a message like: `Done. Wrote 28 products to /path/to/output/tomassini_wardrobes.csv`

**Natuzzi** (Cloudflare): use **FlareSolverr** in Docker, then:

```bash
docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
cd Scraper
FLARESOLVERR_URL=http://localhost:8191/v1 python run_natuzzi_bot.py
```

Output: `Scraper/output/natuzzi_editions.csv`. Without `FLARESOLVERR_URL`, the bot can fall back to undetected-chromedriver (use `--headless` if needed).

5. **Output** — CSV files under **`Scraper/output/`** (e.g. `tomassini_wardrobes.csv`, `natuzzi_editions.csv`).

### Run the bot without activating the venv

From **`Scraper/`**:

```bash
../.venv/bin/python run_bot.py
```

(Adjust path to `.venv` if your venv lives elsewhere.)

---

## Database (Wave 1) and CRUD modules

PostgreSQL settings are loaded from the **project root `.env`** (see `.env.example`). Shared helpers live under **`db/`** (e.g. `connection.py`, `schema.sql`, `apply_schema.py`).

**Schema files:** `db/schema.sql` is the **canonical** migration applied by `python -m db.apply_schema` (default). The file `wave1_schema.sql` at the repo root is a **pg_dump snapshot for reference only** (verbose dump headers); see `db/README.md`.

Each microservice keeps its own **`database/`** package (independent code, same physical database in dev):

| Location | Role |
|----------|------|
| **`db/`** | Connection, schema application, shared PostgreSQL setup |
| **`Scraper/database/`** | `SupplierOperations`, `SupplierMaterialOperations` (suppliers, `supplier_material`) |
| **`BIM/database/`** | `MaterialsOperations` (`materials` table) |
| **`Coohom/database/`** | `MaterialsOperations` (`materials` table), separate copy for service independence |

---

## Running the database CRUD tests

From the **repository root** (with venv activated and PostgreSQL reachable per `.env`):

```bash
pytest Scraper/test/test_db.py BIM/test/test_bim_materials_db.py Coohom/test/test_coohom_materials_db.py -v
```

This runs the full Wave 1 DB test suite (Scraper supplier + supplier_material, BIM materials, Coohom materials). All tests should pass when the DB and schema are configured correctly.
