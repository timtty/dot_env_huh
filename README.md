# dot_env_huh

A runnable demonstration of the dotenv load-timing bug that silently breaks Pydantic `BaseSettings` when environment variables are read before `.env` is loaded into `os.environ`.

## What it shows

Python resolves all top-level imports before executing any other code. If a module instantiates a `BaseSettings` class at import time — a common pattern — and `load_dotenv()` is called anywhere after that import, Pydantic never sees the `.env` values and silently falls back to field defaults. No error is raised.

## Files

| File | Purpose |
|---|---|
| `.env` | Sample environment file with `DATABASE_URL`, `API_KEY`, and `DEBUG` |
| `settings.py` | Pydantic `BaseSettings` class with a module-level `settings = AppSettings()` |
| `broken.py` | Imports `settings` before calling `load_dotenv()` — shows the bug |
| `fixed.py` | Calls `load_dotenv()` before importing `settings` — shows the fix |
| `explain.py` | Runs both scenarios in subprocesses and prints a full explanation |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install pydantic-settings python-dotenv
```

## Run

```bash
python explain.py
```

Or run the broken and fixed cases individually:

```bash
python broken.py
python fixed.py
```

---

## Output

```
============================================================
DOTENV + PYDANTIC BASESETTINGS TIMING BUG — EXPLAINED
============================================================

--- BROKEN OUTPUT ---
=== BROKEN (wrong order) ===
database_url : NOT SET
api_key      : NOT SET
debug        : False

Expected: real values from .env
Got     : defaults because dotenv loaded AFTER settings instantiation

--- FIXED OUTPUT ---
=== FIXED (correct order) ===
database_url : postgresql://user:secret@localhost/mydb
api_key      : super-secret-key-123
debug        : True

Got real values because dotenv loaded BEFORE settings instantiation.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WHY THIS HAPPENS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Pydantic BaseSettings reads environment variables at the moment
the class is instantiated.  If that happens before dotenv has
written values into os.environ, Pydantic sees nothing and falls
back to field defaults.

The trap: Python resolves ALL top-level imports before executing
any other code in the file.  So this:

    from settings import settings   # import is HOISTED
    from dotenv import load_dotenv

    load_dotenv()                   # runs after both imports complete

...is effectively:

    1. run settings.py (instantiate AppSettings — env is empty)
    2. run dotenv import
    3. call load_dotenv()           # too late

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
THE THREE SAFE PATTERNS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. IMPORT ORDER (simplest)
   Always import dotenv and call load_dotenv() before importing
   any module that instantiates BaseSettings at module level.

       from dotenv import load_dotenv
       load_dotenv()
       from settings import settings   # safe now

2. LAZY INSTANTIATION
   Don't instantiate settings at module level. Use a function
   or dependency injection so it's created only when called.

       # settings.py
       def get_settings() -> AppSettings:
           return AppSettings()       # reads env at call time

3. LET PYDANTIC-SETTINGS HANDLE IT
   Pass env_file directly in model_config and let pydantic-settings
   load the file itself — no manual load_dotenv() needed at all.

       class AppSettings(BaseSettings):
           model_config = {"env_file": ".env"}

   Caveat: this only works if the .env path is stable relative to
   the cwd when Python starts.  In complex projects (workers, tests,
   celery tasks) the cwd may differ, so explicit load_dotenv() with
   an absolute path is safer.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DANGER ZONES WHERE THIS BITES HARDEST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

- FastAPI apps where settings are imported in routers loaded at
  startup before the lifespan event calls load_dotenv()

- Celery workers where the task module is imported by the worker
  process before your app bootstrap code runs

- pytest fixtures that import application code before conftest.py
  loads the test environment

- Docker/K8s deployments where some env vars come from secrets
  mounted as files and load_dotenv() is the only thing reading them
```
