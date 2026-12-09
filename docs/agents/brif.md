# Ajan kartı: `brif`

Haftalık 1 sayfalık "CEO brifingi" ve günlük özet hazırlar: haftanın 3 önceliği, sınavlar, vardiyalar, toplantılar, riskler (çakışmalar, yaklaşan son tarihler), tutulmamış sözler, cevap bekleyen mailler. Brifingi dosyaya kaydeder.

## Model

- **Varsayılan:** `groq/openai/gpt-oss-20b`
- **Neden:** hızlı ve ücretsiz; özetleme için yeterli
- **Yedekler (sırayla):** `gemini/gemini-3.5-flash-lite`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

SQLite takvim, hatırlatıcı, başvuru, çalışma planı · posta kutuları · brifing yerel dosyaya

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `bekleyen_isler` | Bekleyen hatırlatıcılar, takipteki başvurular ve kaçırılan çalışma bloklarını döndürür. | - |
| `brif_kaydet` | Brifingi Markdown dosyası olarak kaydeder. | - |
| `gonderilen_sozler` | Kullanıcının gönderdiği mailleri döndürür (verilen sözleri bulmak için). | - |
| `hafta_ozeti` | Haftanın etkinliklerini gün gün döndürür ve çakışmaları işaretler. | - |
| `hava_durumu` | Bir günün hava durumu tahmini (Open-Meteo). | - |
| `okunmamis_mailler` | Okunmamış mailleri hesap bazında özetler (gövdenin başıyla). | - |

## MCP

- `git`: `git_log`

## Skills (gerektiğinde yüklenir)

- [`haftalik-brif`](../../skills/haftalik-brif/SKILL.md): Tek sayfalık haftalık "CEO brifingi" şablonu ve yazım kuralları. Haftalık ya da günlük brif, "bu hafta neler var", risk özeti isteklerinde kullan.
- [`oncelik-puani`](../../skills/oncelik-puani/SKILL.md): Mailleri 0-100 arası öncelik puanıyla sıralar (kim, aciliyet, cevap bekleniyor mu, son tarih, şüphe). Mail özetleme, önceliklendirme ve "önemli olanlar hangileri" isteklerinde kullan.

## İzinler

- İnsan onayı gereken eylemler: yok (yalnız geri alınabilir işlemler)
- Günlük bütçe: $0.02; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- zamanlanmış `0 8 * * 1`: Bu haftanın 1 sayfalık CEO brifingini hazırla (3 öncelik, takvim, riskler, kaçan sözler, cevap bekleyen mailler) ve brif_kaydet ile kaydet.

## Örnek görevler

1. Bu haftanın brifingini hazırla
2. Bu hafta en riskli 3 şey ne?
3. Tutmadığım sözler ve cevap bekleyen mailler neler?

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- Task 05 test sonuçlarından doldurulacak.
