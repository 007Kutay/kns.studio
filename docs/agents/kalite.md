# Ajan kartı: `kalite`

Diğer ajanların yazdığı mail taslaklarını göndermeden önce denetler: kaynakta olmayan (uydurma) sayı ve tarih, yanlış ya da dış alıcı, hariç tutulması istenen kişi, bahsedilen ama olmayan ek, ton. Taslağı onaylar ya da gerekçesiyle reddeder; reddedilen taslak gönderilemez.

## Model

- **Varsayılan:** `cohere_chat/command-a-03-2025`
- **Neden:** dikkatli denetim; ücretsiz deneme anahtarı
- **Yedekler (sırayla):** `groq/openai/gpt-oss-20b`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

SQLite taslaklar · posta kutusu (kaynak mail) · kişi listesi

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `kalite_karari` | Taslak için kalite kararını kaydeder. Reddedilen taslak gönderilemez. | - |
| `taslak_kontrol` | Bir taslakta otomatik kontrolleri çalıştırır: bilinmeyen/dış alıcı, olmayan ek, kaynakta geçmeyen sayılar, boş konu. | - |
| `taslaklari_getir` | Denetlenecek taslakları getirir. | - |

## Skills (gerektiğinde yüklenir)

- [`mail-uslubu`](../../skills/mail-uslubu/SKILL.md): Kullanıcının mail üslubunu alıcıya göre uygular (hoca, işveren, ekip, arkadaş). Herhangi bir mail TASLAĞI yazmadan önce kullan.

## İzinler

- İnsan onayı gereken eylemler: yok (yalnız geri alınabilir işlemler)
- Günlük bütçe: $0.03; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- olay `yeni_taslak`: Yeni taslak oluşturuldu: {olay}. taslak_kontrol ile denetle ve kalite_karari ile karar ver.

## Örnek görevler

1. Son taslağımı göndermeden önce kontrol et
2. Bekleyen taslaklarda yanlış alıcı ya da uydurma sayı var mı?
3. Murat'ın hariç tutulması gereken taslağı denetle

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- Task 05 test sonuçlarından doldurulacak.
