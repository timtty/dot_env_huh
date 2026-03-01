"""
fixed.py — The fix: load dotenv BEFORE importing settings.

Execution order:
  1. dotenv.load_dotenv() runs → .env values are written into os.environ
  2. `from settings import settings` is resolved
  3. settings.py runs → AppSettings() is instantiated
  4. Pydantic reads os.environ — values are present this time
  5. settings holds the real values

Key rule: anything that reads os.environ at import/instantiation time
must be imported AFTER the environment is fully populated.
"""
from dotenv import load_dotenv

load_dotenv()                          # ← populate os.environ first

from settings import settings          # ← NOW settings.py runs, env is ready

print("=== FIXED (correct order) ===")
print(f"database_url : {settings.database_url}")
print(f"api_key      : {settings.api_key}")
print(f"debug        : {settings.debug}")
print()
print("Got real values because dotenv loaded BEFORE settings instantiation.")
