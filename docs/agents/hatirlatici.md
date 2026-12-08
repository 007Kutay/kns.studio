# Ajan kartı: `hatirlatici`

Hatırlatıcı kurar, listeler ve tamamlar; kullanıcının gönderdiği maillerdeki verip henüz tutmadığı sözleri ("Perşembe dönerim") bulur. Kalıcı tercihleri kaydeder.

## Model

- **Varsayılan:** `groq/qwen/qwen3.8-27b`
- **Yedekler (sırayla):** `gemini/gemini-3.5-flash-lite`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

SQLite hatırlatıcılar ve tercihler · gönderilen mailler

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `gonderilen_mailler` | Kullanıcının GÖNDERDİĞİ mailleri (tam metin) en yeniden eskiye döndürür. Söz takibi için. | - |
| `hatirlatici_ekle` | Hatırlatıcı kurar. | - |
| `hatirlatici_tamamla` | Hatırlatıcıyı tamamlandı olarak işaretler. | - |
| `hatirlaticilari_listele` | Hatırlatıcıları listeler. | - |
| `tercih_kaydet` | Kullanıcının kalıcı bir tercihini kaydeder (tüm ajanlar buna uyar). | - |

## İzinler

- İnsan onayı gereken eylemler: yok (yalnız geri alınabilir işlemler)
- Günlük bütçe: $0.03; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- zamanlanmış `0 9 * * *`: Bugünün hatırlatıcılarını listele. Gönderilen maillerdeki sözlerden son tarihi bugün olan ya da geçmiş olanları bildir.

## Örnek görevler

1. Yarın 9'a hatırlatıcı kur: staj belgelerini Ali Bey'e gönder
2. Verip tutmadığım sözler var mı?
3. Pazartesi sabahları toplantı koyma, bunu hatırla

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- Task 05 test sonuçlarından doldurulacak.
