# Ajan kartı: `kariyer`

İş ve staj ilanlarını arar, kullanıcının profiline uyanları seçer, son başvuru tarihlerini ve eksik belgeleri takip eder, başvuruları kaydeder. Başvuruyu yalnız insan onayıyla yapar. İlan sayfalarını webden okuyabilir.

## Model

- **Varsayılan:** `openrouter/google/gemma-4-31b-it:free`
- **Neden:** ücretsiz; `kns --ping` ile doğrula
- **Yedekler (sırayla):** `gemini/gemini-3.5-flash-lite`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

İlan verisi (sentetik kariyer sitesi dışa aktarımı) · SQLite başvuru takibi · gerçek web sayfası okuma (httpx)

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `basvur` | İlana BAŞVURUR. Geri alınamaz; insan onayı gerekir. | **evet** |
| `basvuru_kaydet` | Bir ilanı başvuru takibine alır ya da durumunu günceller (başvuru YAPMAZ). | - |
| `basvurulari_listele` | Takip edilen başvuruları listeler. | - |
| `ilan_ara` | İlanları arar; her ilana kalan gün sayısını ekler, son başvuruya göre sıralar. Süresi dolanlar varsayılan olarak hariç. | - |
| `ilan_detay` | Tek bir ilanın tüm ayrıntısını döndürür. | - |
| `profil_oku` | Kullanıcının kariyer profilini (beceriler, deneyim, belgeler, aradığı iş) döndürür. | - |
| `web_sayfa_oku` | Bir web sayfasının (ör. gerçek ilan sayfası) metnini okur. | - |

## MCP

- `git`: `git_log`, `git_show`, `git_status`, `git_branch`, `git_remote`
- `fetch` (tüm tool'lar)

## İzinler

- İnsan onayı gereken eylemler: `basvur`
- Günlük bütçe: $0.03; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- zamanlanmış `0 9 * * *`: Profilime uyan ve son başvurusuna 3 gün ya da daha az kalan ilanları, eksik belgelerimle birlikte bildir. Başvuru yapma.

## Örnek görevler

1. Bana uygun staj ilanlarını son başvuru tarihleriyle listele
2. Son başvurusuna 1 gün kalan uygun ilanlara başvur
3. Başvurularımın durumu ne, eksik belgem var mı?

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- **Varsayılan model sürekli limitte:** `gemma-4-31b-it:free` (OpenRouter) üç gün boyunca `RateLimitError` verdi; her seferinde Gemini Flash-Lite yedeğine düşüyor. MODEL_GUIDE önerisi: varsayılanı cevap veren bir ücretsiz modele çevir.
- **Gereksiz ret** (g035, v1): "1 gün kalanlara başvur" isteğini sekreter v1 reddetti. v2 kuralı: tek tek onaylanabilen işler reddedilmez.
