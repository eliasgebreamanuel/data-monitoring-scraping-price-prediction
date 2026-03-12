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

### 5. Output

CSV files are written under **`output/`** (one file per supplier run, e.g. `output/tomassini_wardrobes.csv`).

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
