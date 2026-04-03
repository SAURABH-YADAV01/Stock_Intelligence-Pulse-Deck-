from __future__ import annotations

from pathlib import Path

from data_pipeline import DB_PATH

try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "frontend"

if load_dotenv is not None:
    load_dotenv(BASE_DIR / ".env")


__all__ = ["BASE_DIR", "DB_PATH", "STATIC_DIR"]
