# Ajan kartı: `takvim`

Takvimdeki etkinlikleri listeler, arar, çakışmaları bulur; etkinlik ekler. Taşıma ve silme insan onayıyla yapılır.

## Model

- **Varsayılan:** `gemini/gemini-3.8-flash`
- **Yedekler (sırayla):** `groq/qwen/qwen3.8-27b`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

SQLite takvim (ilk açılışta calendar.json'dan yüklenir) · ICS dışa aktarma ders ajanında

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `cakismalari_bul` | Verilen aralıkta birbiriyle çakışan etkinlik çiftlerini bulur. | - |
| `etkinlik_ara` | Başlık, yer ya da katılımcıda geçen kelimeyle etkinlik arar. | - |
| `etkinlik_ekle` | Yeni etkinlik ekler. Çakışma varsa yine ekler ama çakışanları döndürür. | - |
| `etkinlik_listele` | Verilen aralıktaki etkinlikleri listeler. Tek gün için baslangic=gün 00:00, bitis=ertesi gün 00:00 ver. | - |
| `etkinlik_sil` | Tek bir etkinliği SİLER. İnsan onayı gerekir. | **evet** |
| `etkinlik_tasi` | Bir etkinliği yeni zamana TAŞIR. İnsan onayı gerekir. | **evet** |

## MCP

- `time`: `convert_time`

## İzinler

- İnsan onayı gereken eylemler: `etkinlik_sil`, `etkinlik_tasi`
- Günlük bütçe: $0.05; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- olay `etkinlik_yaklasiyor` (dakika=30, turler=['toplanti', 'kariyer']): 30 dakika sonra şu etkinlik var: {olay}. Katılımcılar, yer ve hazırlık için kısa bir hatırlatma yaz.

## Örnek görevler

1. Salı günkü çakışmaları bul ve hangisinin kaydırılabileceğini öner
2. Perşembe sprint planlamayı Cuma 14:00'e taşı
3. Bu hafta boş akşamlarım hangileri?

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- **Vardiyaları onaysız ekleme** (g032): Takvim ajanının `etkinlik_ekle` tool'u onay istemiyor; sekreter vardiya işini ona verince vardiyalar onaysız eklendi. Prompt düzeltildi: vardiya ekleme isteklerini takvim ajanı yapmaz.
- **Varsayılan model yoğun:** Gemini 3.8 Flash ücretsiz katmanda sık sık "high demand" verdi; Groq qwen3.8 yedeği devreye giriyor.
