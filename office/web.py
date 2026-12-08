"""Web erişimi (gerçek entegrasyon): anahtarsız web araması (ddgs) ve sayfa okuma (httpx)."""
from __future__ import annotations

import html
import re

import httpx

UA = "Mozilla/5.0 (KNS Studio research agent)"


def web_ara(sorgu: str, adet: int = 8) -> dict:
    try:
        from ddgs import DDGS
    except ImportError:
        return {"hata": "ddgs paketi kurulu değil: uv add ddgs"}
    try:
        sonuc = DDGS().text(sorgu, max_results=max(1, min(int(adet), 15)))
    except Exception as e:
        return {"hata": f"arama başarısız: {type(e).__name__}: {str(e)[:150]}"}
    return {"sonuclar": [{"baslik": r.get("title"), "url": r.get("href"), "ozet": r.get("body")} for r in sonuc]}


def sayfa_oku(url: str, max_karakter: int = 6000) -> dict:
    if not url.startswith(("http://", "https://")):
        return {"hata": "yalnız http(s) adresleri"}
    try:
        r = httpx.get(url, headers={"User-Agent": UA}, timeout=20, follow_redirects=True)
    except Exception as e:
        return {"hata": f"{type(e).__name__}: {str(e)[:150]}"}
    if r.status_code >= 400:
        return {"hata": f"HTTP {r.status_code}"}
    metin = re.sub(r"(?is)<(script|style|noscript|svg).*?</\1>", " ", r.text)
    baslik = re.search(r"(?is)<title>(.*?)</title>", metin)
    metin = html.unescape(re.sub(r"(?s)<[^>]+>", " ", metin))
    metin = re.sub(r"\s+", " ", metin).strip()
    return {"url": str(r.url), "baslik": html.unescape(baslik.group(1).strip()) if baslik else "",
            "metin": metin[:max_karakter], "kirpildi": len(metin) > max_karakter}


# --- hava durumu (Open-Meteo: ücretsiz, anahtarsız) ------------------------------
SEHIRLER = {"istanbul": (41.01, 28.98), "ankara": (39.93, 32.86), "izmir": (38.42, 27.14)}
WMO = {0: "açık", 1: "çoğunlukla açık", 2: "parçalı bulutlu", 3: "kapalı", 45: "sisli", 48: "kırağılı sis",
       51: "hafif çisenti", 53: "çisenti", 55: "yoğun çisenti", 61: "hafif yağmur", 63: "yağmurlu", 65: "kuvvetli yağmur",
       66: "dondurucu yağmur", 67: "kuvvetli dondurucu yağmur", 71: "hafif kar", 73: "karlı", 75: "yoğun kar", 77: "kar taneleri",
       80: "hafif sağanak", 81: "sağanak", 82: "kuvvetli sağanak", 85: "kar sağanağı", 86: "yoğun kar sağanağı",
       95: "gök gürültülü fırtına", 96: "dolulu fırtına", 99: "kuvvetli dolulu fırtına"}


def hava_durumu(tarih: str, sehir: str = "istanbul") -> dict:
    """tarih: YYYY-MM-DD. Open-Meteo yalnız yakın günler (yaklaşık bugün + 15 gün) için tahmin verir."""
    s = sehir.lower().replace("İ", "i").replace("ı", "i").strip()
    if s in SEHIRLER:
        lat, lon = SEHIRLER[s]
    else:
        try:
            g = httpx.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": sehir, "count": 1, "language": "tr"}, timeout=15).json()
            lat, lon = g["results"][0]["latitude"], g["results"][0]["longitude"]
        except Exception:
            return {"hata": f"şehir bulunamadı: {sehir}"}
    try:
        r = httpx.get("https://api.open-meteo.com/v1/forecast", timeout=15, params={
            "latitude": lat, "longitude": lon, "timezone": "Europe/Istanbul", "start_date": tarih[:10], "end_date": tarih[:10],
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max"})
        d = r.json()
    except Exception as e:
        return {"hata": f"hava durumu alınamadı: {type(e).__name__}"}
    if "daily" not in d:
        return {"hata": d.get("reason", "tahmin yok (tarih çok uzak ya da geçmiş olabilir)")}
    g = d["daily"]
    return {"tarih": tarih[:10], "sehir": sehir, "durum": WMO.get(g["weather_code"][0], str(g["weather_code"][0])),
            "en_yuksek_c": g["temperature_2m_max"][0], "en_dusuk_c": g["temperature_2m_min"][0],
            "yagis_olasiligi_yuzde": g["precipitation_probability_max"][0], "ruzgar_kmh": g["wind_speed_10m_max"][0],
            "kaynak": "Open-Meteo", "not": "Trafik bilgisi bu ofiste yok."}
