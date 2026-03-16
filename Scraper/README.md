# Bot Skeleton

Reusable scraper skeleton and one supplier bot (Tomassini wardrobes). The bot fetches product listing and detail pages from config-defined URLs and exports results to CSV.

**Prerequisites:** Python 3 (e.g. 3.10+).

---

## Steps to run (from scratch)

All commands are from the **project root** (the folder that contains `config.py` and `run_bot.py`).

### 1. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

You should see `(.venv)` in your prompt.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. (Optional) Change URLs or number of pages

Edit `config.py`: set `SUPPLIER_WEBSITES` and `LISTING_PAGES_TO_SCRAPE` as needed.

### 4. Run the bot

```bash
python run_bot.py
```

The script will fetch listing and detail pages, then write a CSV. You’ll see log lines and a final message like:

`Done. Wrote 28 products to /path/to/output/tomassini_wardrobes.csv`

**Natuzzi:** The site is behind Cloudflare. The recommended way is to use **FlareSolverr in Docker**, then run the bot against it:

1. **Start FlareSolverr** (Docker):
   ```bash
   docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
   ```
2. **Run the Natuzzi bot** (with venv activated):
   ```bash
   FLARESOLVERR_URL=http://localhost:8191/v1 python run_natuzzi_bot.py
   ```
   Output: `output/natuzzi_editions.csv`. Without `FLARESOLVERR_URL`, the bot falls back to undetected-chromedriver (headed by default; use `--headless` to run headless).

### 5. Output

CSV files are written under **`output/`** (e.g. `output/tomassini_wardrobes.csv`, `output/natuzzi_editions.csv`).

---

## Run without activating the venv

From project root:

```bash
.venv/bin/python run_bot.py
```

(On Windows: `.venv\Scripts\python run_bot.py`)

---

## Run tests

With venv activated:

```bash
pytest
```

