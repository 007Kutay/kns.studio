"""Bir görev boyunca ajanlara ve tool'lara verilen ortak bağlam."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

from office.memory import Memory


def terminal_onay(ajan: str, eylem: str, arguman: dict) -> bool:
    """Geri alınamaz eylem için terminalde onay ister. Etkileşimsiz ortamda her zaman HAYIR."""
    if not sys.stdin.isatty():
        return False
    print("\n" + "=" * 60)
    print(f"ONAY GEREKİYOR  ajan={ajan}  eylem={eylem}")
    print(json.dumps(arguman, ensure_ascii=False, indent=2))
    print("=" * 60)
    cevap = input("Onaylıyor musun? [e/H] ").strip().lower()
    return cevap in {"e", "evet", "y", "yes"}


def hep_hayir(ajan: str, eylem: str, arguman: dict) -> bool:
    return False


@dataclass
class Context:
    mem: Memory
    now: datetime
    data_dir: Path
    gorev_id: int = 0
    aylik_butce: float = 5.0
    cikti_dir: Path | None = None          # raporlar, brifler, .ics dosyaları (git'e girmez)
    klasorler: dict = field(default_factory=dict)  # office.yaml -> klasorler
    onay_fn: Callable[[str, str, dict], bool] = terminal_onay
    olaylar: list[dict] = field(default_factory=list)  # test/eval için: hangi tool çağrıldı

    def json_oku(self, ad: str):
        p = self.data_dir / ad
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def cikti(self, alt: str, ad: str) -> Path:
        base = self.cikti_dir or (self.data_dir.parent.parent / "output")
        p = base / alt
        p.mkdir(parents=True, exist_ok=True)
        return p / ad

    def klasor(self, ad: str) -> Path:
        """office.yaml'daki klasorler.<ad> yolu (göreli ise proje köküne göre)."""
        yol = Path(self.klasorler.get(ad, ""))
        if not yol.is_absolute():
            yol = self.data_dir.parent.parent / yol
        return yol

    def onay_iste(self, ajan: str, eylem: str, arguman: dict) -> bool:
        karar = bool(self.onay_fn(ajan, eylem, arguman))
        self.mem.onay_kaydet(self.gorev_id, ajan, eylem, arguman, "onay" if karar else "ret")
        return karar
