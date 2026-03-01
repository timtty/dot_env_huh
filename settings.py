"""
settings.py — Pydantic BaseSettings definition.

This module is intentionally kept separate so it can be imported
at different points in the program lifecycle, which is the root
cause of the timing bug demonstrated in broken.py vs fixed.py.
"""
from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    database_url: str = "NOT SET"
    api_key: str = "NOT SET"
    debug: bool = False

    # No env_file here — we rely solely on os.environ being populated
    # before this class is instantiated.  This is what makes import
    # order matter.
    model_config = {"extra": "ignore"}


# Module-level instantiation — common pattern, dangerous timing
settings = AppSettings()
