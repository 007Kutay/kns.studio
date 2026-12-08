# Ajan kartı: `ders_video`

Ders kayıtlarının transkriptlerini (Pusula kayıtları ya da yerel Whisper çıktısı) okur; konu özeti, formüller, hocanın sınav ipuçları ve ödevleri çıkarır; özetleri ders notu klasörüne kaydeder. Yeni kayıt gelince kendiliğinden özetler.

## Model

- **Varsayılan:** `cohere_chat/command-a-03-2025`
- **Neden:** uzun metin özetleme; `kns --ping` ile doğrula
- **Yedekler (sırayla):** `gemini/gemini-3.5-flash-lite`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

Yerel dosya sistemi: transkript klasörü izlenir (Pusula kaydı / Whisper çıktısı) · özetler ders notu klasörüne

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `ozet_kaydet` | Kaydın özetini ders notu olarak kaydeder. | - |
| `ozetleri_listele` | Kaydedilmiş özetleri listeler. | - |
| `transkript_oku` | Bir kaydın transkriptini okur. | - |
| `videolari_listele` | Klasördeki ders kayıtlarını (transkriptleri) en yeniden eskiye listeler. | - |

## İzinler

- İnsan onayı gereken eylemler: yok (yalnız geri alınabilir işlemler)
- Günlük bütçe: $0.05; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- olay `yeni_dosya` (klasor=videolar): Yeni ders kaydı geldi: {olay}. Transkripti oku; özet, formüller, sınav ipuçları ve ödevleri çıkar, ozet_kaydet ile kaydet.

## Örnek görevler

1. Son ders videolarını özetle
2. MMY Laplace dersinde finale dair hoca ne söyledi?
3. Veritabanı 9. hafta kaydından sınav ipuçlarını çıkar

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- Task 05 test sonuçlarından doldurulacak.
