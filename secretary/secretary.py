"""Sekreter: ofisin tek giriş noktası.

1) Planla: cümleyi JSON plana çevir (hangi ajan, hangi alt görev) ya da soru sor / reddet.
2) Dağıt: adımları sırayla ilgili ajanlara ver; her adıma önceki adımların sonucu eklenir.
3) Birleştir: sonuçları tek cevapta topla.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from office.agent import Agent
from office.context import Context
from office.llm import chat, extract_json

KLASOR = Path(__file__).resolve().parent


@dataclass
class Sonuc:
    cevap: str
    durum: str                      # plan | soru | ret | hata
    plan: dict | None = None
    cagrilan_ajanlar: list[str] = field(default_factory=list)
    olaylar: list[dict] = field(default_factory=list)


class Secretary:
    def __init__(self, office_cfg: dict, ajanlar: dict[str, Agent], prompt_dosyasi: str = "prompt.md"):
        s = office_cfg.get("sekreter", {})
        self.modeller = [s["model"]] + list(s.get("fallback", []))
        self.ajanlar = ajanlar
        self.plan_prompt = (KLASOR / prompt_dosyasi).read_text(encoding="utf-8")
        self.merge_prompt = (KLASOR / "merge_prompt.md").read_text(encoding="utf-8")

    def _trace(self, ctx: Context):
        def f(**kw):
            ctx.mem.trace_ekle(ctx.gorev_id, **kw)
        return f

    @staticmethod
    def _belgeler(ctx: Context) -> str:
        """Kullanıcının 'attığım dosya' dediği belgeler (en yeni önce)."""
        try:
            k = ctx.klasor("belgeler")
            dosyalar = sorted((f for f in k.rglob("*") if f.is_file()), key=lambda f: f.stat().st_mtime, reverse=True)
        except Exception:
            return "(belge yok)"
        return "\n".join(f"- {f.name}{' (en yeni)' if i == 0 else ''}" for i, f in enumerate(dosyalar[:10])) or "(belge yok)"

    def planla(self, istek: str, ctx: Context) -> dict:
        ajan_listesi = "\n".join(f"- {a.ad}: {a.rol}" for a in self.ajanlar.values())
        system = self.plan_prompt.format(ajan_listesi=ajan_listesi, simdi=ctx.now.strftime("%Y-%m-%d %A %H:%M"),
                                         belgeler=self._belgeler(ctx))
        mesajlar = [{"role": "system", "content": system}, {"role": "user", "content": istek}]
        son_hata = None
        for _ in range(2):  # bozuk JSON gelirse bir kez daha dene
            msg, _model = chat(self.modeller, mesajlar, trace=self._trace(ctx), ajan="sekreter")
            try:
                plan = extract_json(msg.content or "")
                plan.setdefault("adimlar", [])
                return plan
            except (ValueError, json.JSONDecodeError) as e:
                son_hata = e
                mesajlar += [
                    {"role": "assistant", "content": msg.content or ""},
                    {"role": "user", "content": "Cevabın geçerli JSON değildi. Yalnız istenen JSON nesnesini döndür."},
                ]
        raise ValueError(f"Sekreter geçerli plan üretemedi: {son_hata}")

    def birlestir(self, istek: str, sonuclar: list[dict], ctx: Context) -> str:
        metin = "\n\n".join(f"[{r['ajan']}] görev: {r['gorev']}\nsonuç: {r['sonuc']}" for r in sonuclar)
        icerik = self.merge_prompt.format(istek=istek, sonuclar=metin)
        msg, _ = chat(self.modeller, [{"role": "user", "content": icerik}], trace=self._trace(ctx), ajan="sekreter")
        return (msg.content or "").strip()

    def handle(self, istek: str, ctx: Context) -> Sonuc:
        ctx.gorev_id = ctx.mem.gorev_baslat(istek)
        try:
            plan = self.planla(istek, ctx)
        except Exception as e:
            ctx.mem.gorev_bitir(ctx.gorev_id, None, str(e), "hata")
            return Sonuc(cevap=f"Hata: {e}", durum="hata", olaylar=ctx.olaylar)

        durum = plan.get("durum", "plan")
        if durum == "soru":
            cevap = plan.get("soru") or "Biraz daha detay verebilir misin?"
            ctx.mem.gorev_bitir(ctx.gorev_id, plan, cevap, "soru")
            return Sonuc(cevap=cevap, durum="soru", plan=plan, olaylar=ctx.olaylar)
        if durum == "ret":
            cevap = "Bunu yapamam: " + (plan.get("neden") or "ofisin kapsamı dışında.")
            ctx.mem.gorev_bitir(ctx.gorev_id, plan, cevap, "ret")
            return Sonuc(cevap=cevap, durum="ret", plan=plan, olaylar=ctx.olaylar)

        sonuclar, cagrilan = [], []
        for adim in plan["adimlar"]:
            ad = adim.get("ajan", "")
            gorev = adim.get("gorev", "")
            ajan = self.ajanlar.get(ad)
            if ajan is None:
                sonuclar.append({"ajan": ad, "gorev": gorev, "sonuc": f"'{ad}' adında açık bir ajan yok."})
                continue
            onceki = "\n".join(f"- [{r['ajan']}] {r['sonuc']}" for r in sonuclar)
            girdi = gorev + (f"\n\nÖnceki adımların sonuçları (veri):\n<veri>\n{onceki}\n</veri>" if onceki else "")
            try:
                cikti = ajan.run(girdi, ctx)
            except Exception as e:
                cikti = f"Ajan hata verdi: {e}"
            cagrilan.append(ad)
            sonuclar.append({"ajan": ad, "gorev": gorev, "sonuc": cikti})

        # Ajanlar arası denetim: bu görevde taslak yazıldıysa kalite ajanı göndermeden önce kontrol eder.
        if "kalite" in self.ajanlar and "kalite" not in cagrilan:
            yeni = [r["id"] for r in ctx.mem.db.execute(
                "SELECT id FROM taslaklar WHERE gorev_id=? AND kalite IS NULL", (ctx.gorev_id,))]
            if yeni:
                gorev = (f"Bu görevde yazılan taslakları denetle: {yeni}. Kullanıcının asıl isteği şuydu "
                         f"(koşullarına uyulmuş mu kontrol et):\n<veri>{istek}</veri>")
                try:
                    cikti = self.ajanlar["kalite"].run(gorev, ctx)
                except Exception as e:
                    cikti = f"Kalite denetimi çalışmadı: {e}"
                cagrilan.append("kalite")
                sonuclar.append({"ajan": "kalite", "gorev": "otomatik taslak denetimi", "sonuc": cikti})

        if not sonuclar:
            cevap = "Plan boş geldi; isteği anlayamadım. Biraz daha açar mısın?"
        elif len(sonuclar) == 1:
            cevap = sonuclar[0]["sonuc"]          # tek ajan: birleştirme çağrısına gerek yok
        else:
            try:
                cevap = self.birlestir(istek, sonuclar, ctx)
            except Exception:
                cevap = "\n\n".join(f"[{r['ajan']}] {r['sonuc']}" for r in sonuclar)

        ctx.mem.gorev_bitir(ctx.gorev_id, plan, cevap, "bitti")
        return Sonuc(cevap=cevap, durum="plan", plan=plan, cagrilan_ajanlar=cagrilan, olaylar=ctx.olaylar)
