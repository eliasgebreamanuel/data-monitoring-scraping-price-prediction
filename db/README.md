# Shared PostgreSQL helpers

## Which SQL file is applied?

| File | Role |
|------|------|
| **`schema.sql`** (this directory) | **Canonical** Wave 1 DDL for `python -m db.apply_schema`. Hand-maintained, readable, safe for `psql` as a single script (includes PL/pgSQL in `$$` blocks). |
| **`../wave1_schema.sql`** (repo root) | **Reference / archive** — output of `pg_dump`, not the default migration source. Contains dump noise (`\restrict`, many `SET` lines, etc.). Keep for diffing or history; do not treat it as the primary migration unless you explicitly set `SCHEMA_SQL` and accept that format. |

Set **`SCHEMA_SQL`** in **`.env`** (see **`.env.example`**) — typically `db/schema.sql` (relative to the **repository root**, not your shell’s current directory). If `SCHEMA_SQL` is omitted, `apply_schema` still uses that same file as a fallback, but defining it in `.env` keeps the path config-driven as in code review guidance.
