"""KNS Studio'yu MCP server olarak açar: Claude Desktop / Claude Code'dan ofise iş ver.

Claude Desktop -> Settings -> Developer -> Edit Config (claude_desktop_config.json):
{
  "mcpServers": {
    "kns-studio": {"command": "uv", "args": ["--directory", "C:\\\\dev\\\\kns.studio", "run", "kns-mcp"]}
  }
}
Claude Code:  claude mcp add kns-studio -- uv --directory /yol/kns.studio run kns-mcp

Not: MCP üzerinden gelen görevlerde geri alınamaz eylemler (mail gönderme, silme, takvim taşıma,
başvuru) ONAYSIZ çalışmaz; ofis bunları yapmaz, önerir. Onay için terminalden `uv run kns` kullan.
"""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from office.context import hep_hayir

sunucu = MCPServer(
    "kns-studio",
    instructions="KNS Studio: kullanıcının yerel ajan ofisi. Görevleri tek cümleyle sekretere_gorev_ver ile ver; "
                 "sekreter işi uygun uzman ajanlara dağıtır. Geri alınamaz eylemler bu kanaldan yapılmaz.",
)
_OFIS = None


def _ofis():
    global _OFIS
    if _OFIS is None:
        from office.cli import ofisi_kur
        _OFIS = ofisi_kur(onay_fn=hep_hayir)
    return _OFIS


@sunucu.tool()
def sekretere_gorev_ver(gorev: str) -> str:
    """KNS Studio sekreterine tek cümlelik bir görev ver (Türkçe). Sekreter görevi uzman ajanlara
    (mail, takvim, hatırlatıcı, ders, kariyer, araştırma, ders_video, vardiya, kalite, brif, finans)
    dağıtır ve birleşik cevabı döndürür. Onay gerektiren eylemler yapılmaz, yalnız önerilir."""
    _, _, _, sekreter, yeni_ctx = _ofis()
    sonuc = sekreter.handle(gorev, yeni_ctx())
    ajanlar = " → ".join(sonuc.cagrilan_ajanlar) or "-"
    onaysiz = [o for o in sonuc.olaylar if o.get("onay") is False]
    ek = ("\n\n(Onay gereken eylem yapılmadı: " + ", ".join(o["tool"] for o in onaysiz)
          + ". Onaylamak için terminalden `uv run kns` kullan.)") if onaysiz else ""
    return f"[{sonuc.durum}] ajanlar: {ajanlar}\n\n{sonuc.cevap}{ek}"


@sunucu.tool()
def bildirimleri_getir(adet: int = 5) -> str:
    """Proaktif ajanların (sen sormadan çalışan) son bildirimlerini getirir."""
    _, mem, *_ = _ofis()
    rows = mem.db.execute("SELECT * FROM bildirimler ORDER BY id DESC LIMIT ?", (max(1, min(adet, 20)),)).fetchall()
    if not rows:
        return "Henüz bildirim yok."
    return "\n\n".join(f"[{r['zaman']}] {r['ajan']} ({r['tetikleyici']})\n{r['metin']}" for r in rows)


@sunucu.tool()
def maliyet_ozeti() -> str:
    """Bugün ve bu ay harcanan tahmini API maliyeti ile ajan başına çağrı sayısı."""
    _, mem, *_ = _ofis()
    rows = mem.db.execute("SELECT ajan, COUNT(*) n, COALESCE(SUM(maliyet_usd),0) usd, COALESCE(SUM(giris_token+cikis_token),0) tok "
                          "FROM trace WHERE olay='llm' GROUP BY ajan ORDER BY usd DESC").fetchall()
    satirlar = [f"- {r['ajan']}: {r['n']} çağrı, {r['tok']} token, ${r['usd']:.4f}" for r in rows]
    return f"Bugün: ${mem.bugun_harcanan():.4f} · Bu ay: ${mem.bu_ay_harcanan():.4f}\n" + ("\n".join(satirlar) or "Henüz çağrı yok.")


@sunucu.tool()
def ajanlari_listele() -> str:
    """Ofisteki uzman ajanları, görevlerini ve modellerini listeler."""
    _, _, ajanlar, *_ = _ofis()
    return "\n".join(f"- {a.ad} ({a.modeller[0]}): {a.rol}" for a in ajanlar.values())


def main():
    sunucu.run("stdio")


if __name__ == "__main__":
    main()
