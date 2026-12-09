# Ajan kartı: `arastirma`

Bir soruyu alt sorulara bölüp webde arar; kaynaklı rapor yazar; ücretsiz ve sertifikalı eğitim programlarını bulup karşılaştırır; tek kaynağa dayanan iddiaları ve kaynaklar arası çelişkileri işaretler; takip edilen konular için yeni programları izler.

## Model

- **Varsayılan:** `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free`
- **Neden:** ücretsiz; `kns --ping` ile doğrula
- **Yedekler (sırayla):** `gemini/gemini-3.5-flash-lite`, `groq/openai/gpt-oss-120b`

## Entegrasyon

Gerçek web araması (ddgs, anahtarsız) · web sayfası okuma (httpx) · raporlar yerel dosyaya

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `rapor_kaydet` | Araştırma raporunu Markdown dosyası olarak kaydeder. | - |
| `takip_konulari` | Takip edilen konuları listeler. | - |
| `takip_konusu_ekle` | Bir konuyu haftalık takip listesine ekler. | - |
| `web_ara` | Webde arama yapar; başlık, url ve kısa özet döndürür. | - |
| `web_sayfa_oku` | Bir web sayfasının metnini okur (kaynağı doğrulamak için). | - |

## MCP

- `fetch` (tüm tool'lar)

## İzinler

- İnsan onayı gereken eylemler: yok (yalnız geri alınabilir işlemler)
- Günlük bütçe: $0.05; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- zamanlanmış `0 10 * * 1`: Takip konularım için webde yeni ücretsiz ve sertifikalı programları ara. Yalnız gerçekten ücretsiz olanları, sertifika koşuluyla ve kaynak linkiyle kısaca bildir.

## Örnek görevler

1. Python ile veri analizi için ücretsiz ve sertifikalı programları bul
2. Bulut bilişim alanındaki ücretsiz sertifika programlarını karşılaştır, kaynaklarıyla rapor yaz
3. Yapay zeka konusunu takip listeme ekle

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- Task 05 test sonuçlarından doldurulacak.
