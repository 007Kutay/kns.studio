# Ajan kartı: `ders`

PDF ders notlarını ve soru belgelerini okur (konu özeti, soru zorluk etiketi, mini test); sınav programını ve derslerin konu dağılımını okur; takvimdeki boşluklara konu ağırlığına göre aralıklı tekrar planı yerleştirir; kaçırılan blokları kalan günlere dağıtır; sınavları takvime işler ve .ics olarak dışa aktarır.

## Model

- **Varsayılan:** `groq/openai/gpt-oss-120b`
- **Neden:** planlama ve araç çağırma: hızlı ve ücretsiz
- **Yedekler (sırayla):** `gemini/gemini-3.5-flash-lite`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

Yerel dosya sistemi (sınav programı, ders konu dosyaları, PDF belgeler: pypdf) · SQLite takvim · ICS dosyası dışa aktarma

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `belgeleri_listele` | Belgeler klasöründeki dosyaları EN YENİDEN eskiye listeler. 'Attığım PDF' = en yeni PDF. | - |
| `blok_kacirildi` | Bir çalışma bloğunu 'kaçırıldı' olarak işaretler ve takvimden kaldırır (yeniden planlamak için). | - |
| `bos_zamanlar` | Takvimde verilen aralıktaki BOŞ zamanları bulur (her gün gun_bas–gun_bit saatleri arasında). | - |
| `calisma_blogu_ekle` | Takvime bir çalışma bloğu ekler ve çalışma planına kaydeder. Çakışma varsa EKLEMEZ. | - |
| `calisma_planini_listele` | Çalışma planını listeler. | - |
| `ics_disa_aktar` | Sınav ve çalışma bloklarını .ics dosyası olarak dışa aktarır (Google/Outlook takvimine içe aktarılabilir). | - |
| `konu_dagilimi` | Dersin final konu dağılımını (konular, haftalar, ağırlıklar, hocanın notları) döndürür. | - |
| `pdf_oku` | Bir PDF (ya da .md/.txt) belgesinin metnini sayfa sayfa okur. Not: PDF'teki altı çizili/kalın biçim metne geçmez. | - |
| `sinav_programi` | Sınav programını döndürür (okul sistemi dışa aktarımı). | - |
| `sinavlari_takvime_isle` | Sınav programındaki sınavlardan takvimde OLMAYANLARI takvime ekler. | - |

## Skills (gerektiğinde yüklenir)

- [`sinav-calisma-plani`](../../skills/sinav-calisma-plani/SKILL.md): Sınav için aralıklı tekrar (spaced repetition) planı kurma kuralları ve konu ağırlığına göre süre dağıtımı. Çalışma planı, sınav hazırlığı, kaçırılan blokları yeniden dağıtma isteklerinde kullan.

## İzinler

- İnsan onayı gereken eylemler: yok (yalnız geri alınabilir işlemler)
- Günlük bütçe: $0.05; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- zamanlanmış `0 21 * * *`: Yarının çalışma bloklarını ve 7 gün içindeki sınavları kısaca listele. Bugün kaçırılan blok varsa kalan günlere nasıl dağıtılacağını öner.

## Örnek görevler

1. MMY finali için takvimimdeki boşluklara konu ağırlığına göre çalışma planı yap
2. Sınav takvimimi kontrol et, takvimde olmayan sınavları ekle
3. Bugünkü çalışma bloğunu kaçırdım, kalan günlere dağıt

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- **Kapsam dışı konunun adını anma:** "Haricindeki konulara değinme" denince Laplace ve Fourier'yi doğru özetledi, ama sonuna "Kompleks sayılar finalde çıkmayacak" notunu ekledi. Prompt'ta kural var; model buna her zaman uymuyor (model hatası).
- **PDF biçimi:** Altı çizili ya da kalın yerler PDF metnine geçmiyor. Ajan "Dikkat" ve "Not" cümlelerini ayrıca belirterek bunu telafi ediyor.
- **Yanlış ajana gitme** (s214): "lab 5 ne zman teslim" sorusu ders ajanına gitti, oysa cevap okul mailinde (m023). Bu bir yönlendirme hatası.
