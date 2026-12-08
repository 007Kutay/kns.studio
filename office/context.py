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
    onay_fn: Callable[[str, str, dict], bool] = terminal_onay
    olaylar: list[dict] = field(default_factory=list)  # test/eval için: hangi tool çağrıldı

    def json_oku(self, ad: str):
        p = self.data_dir / ad
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def onay_iste(self, ajan: str, eylem: str, arguman: dict) -> bool:
        karar = bool(self.onay_fn(ajan, eylem, arguman))
        self.mem.onay_kaydet(self.gorev_id, ajan, eylem, arguman, "onay" if karar else "ret")
        return karar
