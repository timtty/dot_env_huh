"""
explain.py — Annotated walkthrough of the dotenv/pydantic timing bug.

Runs both scenarios side-by-side using subprocess so each gets a
clean os.environ, then explains exactly what happened and why.
"""
import subprocess
import sys
import os

python = sys.executable
here = os.path.dirname(os.path.abspath(__file__))


def run(script: str) -> str:
    result = subprocess.run(
        [python, script],
        capture_output=True,
        text=True,
        cwd=here,
    )
    return result.stdout.strip()


broken_output = run("broken.py")
fixed_output = run("fixed.py")

print("=" * 60)
print("DOTENV + PYDANTIC BASESETTINGS TIMING BUG — EXPLAINED")
print("=" * 60)

print("\n--- BROKEN OUTPUT ---")
print(broken_output)

print("\n--- FIXED OUTPUT ---")
print(fixed_output)

print("""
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
""")
