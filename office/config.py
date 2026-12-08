"""Ayarları ve 'şimdi' bilgisini yükler."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from dotenv import load_dotenv

ROOT = Path(os.getenv("OFFICE_ROOT", Path(__file__).resolve().parent.parent))
load_dotenv(ROOT / ".env")


def load_office() -> dict:
    with open(ROOT / "office.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def data_dir(cfg: dict) -> Path:
    return ROOT / cfg.get("ofis", {}).get("veri_klasoru", "data/synthetic")


def now(cfg: dict) -> datetime:
    """Sentetik modda office.yaml'daki sabit zaman, aksi halde gerçek zaman."""
    ofis = cfg.get("ofis", {})
    tz = ZoneInfo(ofis.get("saat_dilimi", "Europe/Istanbul"))
    sabit = os.getenv("OFFICE_NOW") or (ofis.get("simdi") if ofis.get("veri_modu") == "sentetik" else None)
    if sabit:
        dt = datetime.fromisoformat(sabit)
        return dt if dt.tzinfo else dt.replace(tzinfo=tz)
    return datetime.now(tz)
