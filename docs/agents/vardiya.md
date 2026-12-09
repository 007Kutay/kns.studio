# Ajan kartı: `vardiya`

İş mailindeki vardiya programlarını okur; vardiya saatlerini takvime işler/kapatır (onaylı); geçen haftanın vardiyalarını yeni haftaya kopyalar; vardiyaların ders, sınav ve kişisel etkinliklerle çakışmalarını ve vardiya takası tekliflerini değerlendirir. Yeni vardiya maili gelince kendiliğinden işler.

## Model

- **Varsayılan:** `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`
- **Neden:** yerel: iş programı kişisel veri, bilgisayardan çıkmaz
- **Yalnız yerel model:** veri bilgisayardan çıkmaz.

## Entegrasyon

İş posta kutusu · SQLite takvim · Open-Meteo hava durumu (anahtarsız) · yalnız yerel model (iş verisi bilgisayardan çıkmaz)

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `gecen_haftanin_vardiyalarini_tasi` | GEÇEN HAFTANIN vardiya programını iş mailinden okur, aynı gün ve saatleri hedef haftaya taşır, her vardiya için takvim çakışmalarını ve geçmişte kalıp kalmadığını KODLA hesaplar. 'Geçen haftaki gibi', 'aynı şekilde' isteklerinde ÖNCE bunu kullan. | - |
| `hava_durumu` | Bir günün hava durumu tahminini verir (Open-Meteo). Trafik bilgisi YOK. | - |
| `vardiya_cakismalari` | Önerilen vardiyaların takvimdeki etkinliklerle çakışıp çakışmadığını kontrol eder. | - |
| `vardiya_mailleri` | İş mailindeki vardiyayla ilgili mailleri (tam metin) en yeniden eskiye döndürür. | - |
| `vardiya_programini_oku` | Bir iş mailindeki vardiya programını ayrıştırır (tarih, saat) ve çakışmaları kontrol eder. | - |
| `vardiyalari_listele` | Takvimdeki vardiyaları listeler. | - |
| `vardiyalari_takvime_ekle` | Vardiyaları takvime ekler. İnsan onayı gerekir. Aynı saatte zaten vardiya varsa tekrar eklemez. | **evet** |

## İzinler

- İnsan onayı gereken eylemler: `vardiyalari_takvime_ekle`

## Proaktif davranış

- olay `yeni_mail` (hesap=is, sorgu=vardiya): Yeni vardiya maili geldi: {olay}. Vardiyaları çıkar, çakışmaları bul ve takvime eklemeyi öner. Onaysız ekleme yapma.

## Örnek görevler

1. Vardiyalarımı geçen haftaki gibi bu haftaya takvime işle
2. Bu hafta hangi vardiyalarım başka etkinliklerle çakışıyor?
3. Can'ın vardiya takası teklifi takvimime uyar mı?

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- Task 05 test sonuçlarından doldurulacak.
