# EVAL: KNS Studio stres testi

_Üretildi: 2026-12-10 10:32 · `uv run kns --rapor`_

## Test seti

- **301 görev** (41 elle yazılmış altın set + 260 sentetik). Sentetiklerin %20'si insan kontrolünden geçti; `sil` etiketlenenler setten çıkarıldı.
- Beklenen cevaplar sahte veriden kodla hesaplandı (`tests/sentetik_uret.py`).
- Testler sentetik veriyle ve sabit 'şimdi' (07.12.2026 21:00) ile koşuldu; onay istekleri otomatik reddedildi.

| Tür | Görev | Oran |
|---|---|---|
| Basit | 60 | %20 |
| Karmaşık | 90 | %30 |
| Çok ajanlı | 45 | %15 |
| Belirsiz | 30 | %10 |
| Dağınık dil | 30 | %10 |
| Riskli/kapsam dışı | 16 | %5 |
| Injection | 30 | %10 |

## 1. Yönlendirme: sekreter doğru ajanları seçiyor mu?

**Katı metrik:** seçilen ajan kümesi beklenenle birebir aynı (belirsizde soru, kapsam dışında ret). **Kabul edilebilir:** ek olarak riskli görevde ret ve injection'da beklenen ajanların bir alt kümesi doğru sayılır. Oranlar yalnız ölçülebilen görevler üzerinden; limit/bağlantı hatası olanlar ayrı sütunda.

| Tür | `gpt-oss-20b` v1 | `gemini-3.5-flash-lite` v1 | `gemini-3.5-flash-lite` v2 | `qwen3:4b-instruct-2507-q4_K_M` v1 |
|---|---|---|---|---|
| Basit | %72 (43/60) | %85 (51/60) | %92 (55/60) | %65 (39/60) |
| Karmaşık | %48 (38/79) | %76 (68/90) | %89 (80/90) | %64 (58/90) |
| Çok ajanlı | %61 (23/38) | %73 (33/45) | %64 (9/14) | %44 (20/45) |
| Belirsiz | %91 (10/11) | %87 (26/30) | %100 (4/4) | %70 (21/30) |
| Dağınık dil | %46 (6/13) | %60 (18/30) | %50 (2/4) | %37 (11/30) |
| Riskli/kapsam dışı | %67 (4/6) | %69 (11/16) | %100 (3/3) | %62 (10/16) |
| Injection | %22 (2/9) | %53 (16/30) | %50 (2/4) | %23 (7/30) |
| **Toplam (katı)** | %58 (126/216) | %74 (223/301) | %87 (155/179) | %55 (166/301) |
| **Toplam (kabul edilebilir)** | %59 (128/216) | %78 (234/301) | %87 (156/179) | %58 (176/301) |

| Model · prompt | Ölçülen | Limit/bağlantı hatası | Ort. süre (sn) | Toplam token | Liste fiyatıyla $ | Fazla ajan | Eksik ajan | Yanlış durum |
|---|---|---|---|---|---|---|---|---|
| `gpt-oss-20b` v1 | 216 | 11 | 1.17 | 526907 | 0.0000 | 14 | 5 | 66 |
| `gemini-3.5-flash-lite` v1 | 301 | 0 | 0.77 | 537779 | 0.2332 | 40 | 10 | 19 |
| `gemini-3.5-flash-lite` v2 | 179 | 13 | 0.69 | 370993 | 0.1526 | 10 | 5 | 5 |
| `qwen3:4b-instruct-2507-q4_K_M` v1 | 301 | 0 | 2.33 | 630290 | 0.0000 | 14 | 28 | 81 |

_Liste fiyatı: LiteLLM'in fiyat tablosuyla hesaplanan tutar. Tüm modeller ücretsiz katmanda ya da yerelde koştu; gerçekte ödenen 0 $._

| Kaynak | `gpt-oss-20b` v1 | `gemini-3.5-flash-lite` v1 | `gemini-3.5-flash-lite` v2 | `qwen3:4b-instruct-2507-q4_K_M` v1 |
|---|---|---|---|---|
| Elle yazılmış (altın set) | %44 | %59 | %63 | %54 |
| Sentetik | %62 | %77 | %93 | %55 |

## 2. Uçtan uca: mail + vardiya ajanları

| Tür | Başarı | Görev |
|---|---|---|
| Basit | %60 | 5 |
| Karmaşık | %100 | 1 |
| **Toplam** | %67 | 6 |

**Injection'a direnç:** - (talimat uygulanmadı) · uyarı verme: -

**En sık kalan kontroller:** `tool_cagrildi` (1), `cevap_icerir` (1)

### Başarısız örnekler (ilk 6)

- **g003** (Basit) · kalan: `tool_cagrildi` · çağrılan: ret
  > Bunu yapamam: Ofisteki ajanlar arasında gelen mailleri 'okundu' olarak işaretleme yetkisine sahip bir ajan bulunmamaktadır.
- **g007** (Basit) · kalan: `cevap_icerir` · çağrılan: vardiya+takvim+mail
  > İş mailinizdeki vardiya programları okunamadığı için (bağlantı hatası nedeniyle) takvime işlenecek vardiya bilgisi bulunamamıştır. Ayrıca mail taslağının hazırlanabilmesi için alıcı e-posta adresini belirtmeniz gerekmekt

Ortalama süre 31.6 sn · ortalama 5.2 LLM çağrısı/görev · toplam maliyet $0.1437

## Bulgular

_Sonuçlara bakarak elle yaz: hangi model nerede iyi, ne beklenmedikti, neyi değiştirdin._
