"""docs/agents/<ad>.md ajan kartlarını agent.yaml'dan üretir.

--calistir verilirse her ajanın 3 örnek görevi GEÇİCİ bir veritabanında gerçekten çalıştırılır ve
çıktıları karta yazılır (onay istekleri otomatik reddedilir). 'Bilinen hatalar' bölümü elle yazılır ve korunur.
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

ISARET = "## Bilinen hatalar"


def _model_nedeni(klasor: Path) -> str:
    m = re.search(r"^model:\s*\S+\s*#\s*(.+)$", (klasor / "agent.yaml").read_text(encoding="utf-8"), re.M)
    return m.group(1).strip() if m else ""


def _tetikleyici_metni(t: dict) -> str:
    if "cron" in t:
        return f"zamanlanmış `{t['cron']}`: {t.get('gorev', '')}"
    ek = ", ".join(f"{k}={v}" for k, v in t.items() if k not in {"event", "gorev"})
    return f"olay `{t['event']}`{f' ({ek})' if ek else ''}: {t.get('gorev', '')}"


def kart_yaz(ajan, root: Path, ornek_ciktilari: list[tuple[str, str, str]] | None = None) -> Path:
    yol = root / "docs" / "agents" / f"{ajan.ad}.md"
    yol.parent.mkdir(parents=True, exist_ok=True)
    eski_hatalar = "- Task 05 test sonuçlarından doldurulacak."
    if yol.exists():
        eski = yol.read_text(encoding="utf-8")
        if ISARET in eski:
            eski_hatalar = eski.split(ISARET, 1)[1].strip()

    satirlar = [f"# Ajan kartı: `{ajan.ad}`", "", ajan.rol, ""]
    satirlar += ["## Model", "", f"- **Varsayılan:** `{ajan.modeller[0]}`"]
    if neden := _model_nedeni(ajan.klasor):
        satirlar.append(f"- **Neden:** {neden}")
    if len(ajan.modeller) > 1:
        satirlar.append("- **Yedekler (sırayla):** " + ", ".join(f"`{m}`" for m in ajan.modeller[1:]))
    if ajan.sadece_yerel:
        satirlar.append("- **Yalnız yerel model:** veri bilgisayardan çıkmaz.")
    satirlar += ["", "## Entegrasyon", "", ajan.cfg.get("entegrasyon", "-"), ""]
    satirlar += ["## Tool'lar", "", "| Tool | Ne yapar | Onay |", "|---|---|---|"]
    for ad, fn in ajan.tools.items():
        aciklama = fn._schema["function"]["description"].replace("|", "/")
        satirlar.append(f"| `{ad}` | {aciklama} | {'**evet**' if ad in ajan.onay_gerekenler else '-'} |")
    if ajan.mcp_istekleri:
        satirlar += ["", "## MCP", ""]
        for i in ajan.mcp_istekleri:
            satirlar.append(f"- `{i}` (tüm tool'lar)" if isinstance(i, str) else f"- `{i['server']}`: " + ", ".join(f"`{t}`" for t in i.get("izinli", [])))
    if ajan.skills:
        satirlar += ["", "## Skills (gerektiğinde yüklenir)", ""]
        satirlar += [f"- [`{s['ad']}`](../../skills/{s['ad']}/SKILL.md): {s['aciklama']}" for s in ajan.skills]
    satirlar += ["", "## İzinler", ""]
    satirlar.append("- İnsan onayı gereken eylemler: " + (", ".join(f"`{x}`" for x in sorted(ajan.onay_gerekenler)) or "yok (yalnız geri alınabilir işlemler)"))
    if ajan.gunluk_butce is not None:
        satirlar.append(f"- Günlük bütçe: ${ajan.gunluk_butce}; dolunca yalnız yerel model kullanılır.")
    satirlar += ["", "## Proaktif davranış", ""]
    satirlar += [f"- {_tetikleyici_metni(t)}" for t in ajan.tetikleyiciler] or ["- yok"]
    satirlar += ["", "## Örnek görevler", ""]
    if ornek_ciktilari:
        for i, (gorev, model, cikti) in enumerate(ornek_ciktilari, 1):
            satirlar += [f"### {i}. {gorev}", "", f"_Model: `{model}`_", "", "```text", cikti.strip()[:1500], "```", ""]
    else:
        satirlar += [f"{i}. {g}" for i, g in enumerate(ajan.ornekler, 1)]
        satirlar += ["", "_Çıktılar için: `uv run kns --kartlar --calistir`_", ""]
    satirlar += [ISARET, "", eski_hatalar, ""]
    yol.write_text("\n".join(satirlar), encoding="utf-8")
    return yol


def kartlari_uret(root: Path, calistir: bool = False, yazdir=print):
    from office.cli import ofisi_kur
    from office.context import hep_hayir

    _, mem, ajanlar, _, yeni_ctx = ofisi_kur(onay_fn=hep_hayir)
    for ajan in ajanlar.values():
        ciktilar = None
        if calistir:
            ciktilar = []
            for gorev in ajan.ornekler[:3]:
                with tempfile.TemporaryDirectory() as td:  # her örnek temiz veritabanında
                    _, tmem, tajanlar, _, tyeni = ofisi_kur(onay_fn=hep_hayir, db_path=Path(td) / "k.db")
                    ctx = tyeni()
                    ctx.gorev_id = tmem.gorev_baslat(f"[kart:{ajan.ad}] {gorev}")
                    try:
                        cikti = tajanlar[ajan.ad].run(gorev, ctx)
                    except Exception as e:
                        cikti = f"HATA: {e}"
                    r = tmem.db.execute("SELECT model FROM trace WHERE gorev_id=? AND olay='llm' ORDER BY id DESC LIMIT 1", (ctx.gorev_id,)).fetchone()
                    tmem.db.close()
                ciktilar.append((gorev, r["model"] if r else "-", cikti))
                yazdir(f"  {ajan.ad}: {gorev[:50]}… tamam")
        yol = kart_yaz(ajan, root, ciktilar)
        yazdir(f"{yol.relative_to(root)} yazıldı")
