"""
broken.py — The bug: settings module imported BEFORE dotenv is loaded.

Execution order:
  1. Python resolves the `from settings import settings` line
  2. settings.py runs → AppSettings() is instantiated
  3. At that moment, os.environ has NO values from .env yet
  4. dotenv.load_dotenv() is called later — too late, object already built
  5. settings still holds the default "NOT SET" values

This is the classic ordering trap.  The import happens at parse time,
not at the point in the function where you call load_dotenv().
"""
from settings import settings          # ← triggers AppSettings() NOW
from dotenv import load_dotenv

load_dotenv()                          # ← too late, settings is already frozen

print("=== BROKEN (wrong order) ===")
print(f"database_url : {settings.database_url}")
print(f"api_key      : {settings.api_key}")
print(f"debug        : {settings.debug}")
print()
print("Expected: real values from .env")
print("Got     : defaults because dotenv loaded AFTER settings instantiation")
