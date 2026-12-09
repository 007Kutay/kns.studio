"""Yerel panel: görev akışı, ajan trace'i, maliyet, bildirimler, onaylar.

  uv run kns --panel        -> http://localhost:8765 (5 saniyede bir yenilenir)
Yalnız bu bilgisayardan erişilir (127.0.0.1). Ek paket gerekmez.
"""
from __future__ import annotations

import html
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CSS = """
:root{--bg:#0f1115;--kart:#171a21;--cizgi:#262b36;--yazi:#e6e8ee;--soluk:#8b93a7;--vurgu:#7aa2f7;--iyi:#73daca;--kotu:#f7768e;--uyari:#e0af68}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--yazi)}
header{display:flex;align-items:baseline;gap:16px;padding:18px 24px;border-bottom:1px solid var(--cizgi)}
header h1{font-size:18px;margin:0}header span{color:var(--soluk)}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px;padding:16px 24px}
section{background:var(--kart);border:1px solid var(--cizgi);border-radius:10px;padding:14px 16px;overflow:auto;max-height:460px}
section.genis{grid-column:1/-1}h2{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--soluk);margin:0 0 10px}
.ozet{display:flex;gap:28px}.ozet b{display:block;font-size:22px}.ozet small{color:var(--soluk)}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:5px 8px;border-bottom:1px solid var(--cizgi);vertical-align:top}
th{color:var(--soluk);font-weight:500;position:sticky;top:0;background:var(--kart)}td.n{text-align:right;font-variant-numeric:tabular-nums}
.e{display:inline-block;padding:1px 7px;border-radius:9px;font-size:12px;background:#222838}
.bitti,.onay{color:var(--iyi)}.hata,.ret{color:var(--kotu)}.soru{color:var(--uyari)}
pre{white-space:pre-wrap;margin:0;font:12px/1.4 ui-monospace,Consolas,monospace;color:var(--soluk)}
"""


def _q(db, sql, *a):
    return [dict(r) for r in db.execute(sql, a).fetchall()]


def sayfa(db_yolu: Path) -> str:
    db = sqlite3.connect(db_yolu)
    db.row_factory = sqlite3.Row
    e = html.escape
    bugun = db.execute("SELECT COALESCE(SUM(maliyet_usd),0), COUNT(*) FROM trace WHERE olay='llm' AND substr(zaman,1,10)=date('now','localtime')").fetchone()
    ay = db.execute("SELECT COALESCE(SUM(maliyet_usd),0) FROM trace WHERE substr(zaman,1,7)=strftime('%Y-%m','now','localtime')").fetchone()[0]
    gorev_say = db.execute("SELECT COUNT(*) FROM gorevler").fetchone()[0]

    gorevler = _q(db, "SELECT g.*, (SELECT COALESCE(SUM(maliyet_usd),0) FROM trace t WHERE t.gorev_id=g.id) usd, "
                      "(SELECT COALESCE(SUM(sure_s),0) FROM trace t WHERE t.gorev_id=g.id) sn, "
                      "(SELECT COALESCE(SUM(giris_token+cikis_token),0) FROM trace t WHERE t.gorev_id=g.id) tok "
                      "FROM gorevler g ORDER BY id DESC LIMIT 25")
    g_satir = []
    for g in gorevler:
        try:
            plan = json.loads(g["plan"] or "{}")
            ajanlar = " → ".join(a.get("ajan", "?") for a in plan.get("adimlar", [])) or plan.get("proaktif", "") or "-"
        except Exception:
            ajanlar = "-"
        g_satir.append(f"<tr><td class=n>{g['id']}</td><td>{e(g['metin'][:110])}</td><td>{e(ajanlar)}</td>"
                       f"<td><span class='e {e(g['durum'])}'>{e(g['durum'])}</span></td><td class=n>{g['tok']}</td>"
                       f"<td class=n>{g['sn']:.1f}</td><td class=n>${g['usd']:.4f}</td></tr>")

    trace = _q(db, "SELECT * FROM trace ORDER BY id DESC LIMIT 60")
    t_satir = [f"<tr><td class=n>{t['gorev_id']}</td><td>{e(t['ajan'] or '')}</td><td>{e(t['olay'] or '')}</td>"
               f"<td>{e((t['model'] or t['detay'] or '')[:70])}</td><td class=n>{t['giris_token'] or 0}</td>"
               f"<td class=n>{t['cikis_token'] or 0}</td><td class=n>{(t['sure_s'] or 0):.2f}</td><td class=n>${(t['maliyet_usd'] or 0):.5f}</td></tr>" for t in trace]

    model = _q(db, "SELECT ajan, model, COUNT(*) n, SUM(giris_token+cikis_token) tok, AVG(sure_s) ort, SUM(maliyet_usd) usd "
                   "FROM trace WHERE olay='llm' GROUP BY ajan, model ORDER BY usd DESC, n DESC")
    m_satir = [f"<tr><td>{e(m['ajan'])}</td><td>{e(m['model'])}</td><td class=n>{m['n']}</td><td class=n>{m['tok'] or 0}</td>"
               f"<td class=n>{(m['ort'] or 0):.2f}</td><td class=n>${(m['usd'] or 0):.4f}</td></tr>" for m in model]

    bild = _q(db, "SELECT * FROM bildirimler ORDER BY id DESC LIMIT 10")
    b_html = "".join(f"<p><span class=e>{e(b['ajan'])}</span> <small>{e(b['tetikleyici'])} · {e(b['zaman'])}</small></p><pre>{e(b['metin'][:600])}</pre>" for b in bild) or "<p>Henüz bildirim yok.</p>"

    onay = _q(db, "SELECT * FROM onaylar ORDER BY id DESC LIMIT 15")
    o_satir = [f"<tr><td>{e(o['zaman'])}</td><td>{e(o['ajan'])}</td><td>{e(o['eylem'])}</td><td><span class='e {e(o['karar'])}'>{e(o['karar'])}</span></td></tr>" for o in onay]
    db.close()

    def tablo(bas, satirlar):
        return f"<table><tr>{''.join(f'<th>{h}</th>' for h in bas)}</tr>{''.join(satirlar) or '<tr><td>—</td></tr>'}</table>"

    return f"""<!doctype html><html lang=tr><meta charset=utf-8><meta http-equiv=refresh content=5>
<title>KNS Studio · Panel</title><style>{CSS}</style>
<header><h1>KNS Studio</h1><span>görev akışı · trace · maliyet · 5 sn'de bir yenilenir</span></header>
<main>
<section class=genis><div class=ozet><div><b>${bugun[0]:.4f}</b><small>bugün</small></div><div><b>{bugun[1]}</b><small>bugünkü model çağrısı</small></div>
<div><b>${ay:.4f}</b><small>bu ay</small></div><div><b>{gorev_say}</b><small>toplam görev</small></div></div></section>
<section class=genis><h2>Görev akışı</h2>{tablo(['#','Görev','Ajanlar','Durum','Token','Sn','$'], g_satir)}</section>
<section><h2>Ajan × model</h2>{tablo(['Ajan','Model','Çağrı','Token','Ort. sn','$'], m_satir)}</section>
<section><h2>Onaylar</h2>{tablo(['Zaman','Ajan','Eylem','Karar'], o_satir)}</section>
<section class=genis><h2>Trace (son 60)</h2>{tablo(['Görev','Ajan','Olay','Model / tool','Gir','Çık','Sn','$'], t_satir)}</section>
<section class=genis><h2>Proaktif bildirimler</h2>{b_html}</section>
</main></html>"""


def calistir(db_yolu: Path, port: int = 8765):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            govde = sayfa(db_yolu).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(govde)))
            self.end_headers()
            self.wfile.write(govde)

        def log_message(self, *a):
            pass

    print(f"Panel: http://localhost:{port}  (Ctrl+C ile kapat)")
    try:
        ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
    except KeyboardInterrupt:
        print("\nPanel kapandı.")
