# Ajan kartı: `finans`

Maillerdeki abonelik, fatura, makbuz ve kart ekstrelerini tarar; harcamaları kategorilere ayırır ve toplamları KODLA hesaplar; kullanılmayan abonelikleri (maildeki kullanım bilgisine göre) bulur; yenileme tarihlerini bildirir. Ödeme yapmaz.

## Model

- **Varsayılan:** `gemini/gemini-3.5-flash-lite`
- **Neden:** uzun mail listesi okuma; sayıları kod hesapladığı için hafif model yeterli
- **Yedekler (sırayla):** `groq/openai/gpt-oss-120b`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

Posta kutuları (kişisel/okul/iş) · toplamlar Python ile hesaplanır (Decimal) · rapor yerel dosyaya

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `finans_mailleri` | Finansla ilgili mailleri (abonelik, yenileme, ödeme, fatura, ekstre) tam metinleriyle döndürür. | - |
| `finans_raporu_kaydet` | Finans raporunu Markdown dosyası olarak kaydeder. | - |
| `toplam_hesapla` | Kalemlerin toplamını KODLA hesaplar (kategori ve para birimi bazında). Sayıları kendin toplama, bunu kullan. | - |

## İzinler

- İnsan onayı gereken eylemler: yok (yalnız geri alınabilir işlemler)
- Günlük bütçe: $0.03; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- zamanlanmış `0 9 1 * *`: Geçen ayın harcamalarını kategorilere göre özetle, kullanılmayan abonelikleri ve bu ay yenilenecekleri bildir; finans_raporu_kaydet ile kaydet.
- olay `yeni_mail` (sorgu=yenilen): Abonelik yenileme maili geldi: {olay}. Ne kadar, ne zaman yenileniyor, maillerde kullanım bilgisi var mı? Kısaca bildir.

## Örnek görevler

1. Aboneliklerimi ve aylık harcamamı kategorilere göre çıkar
2. Kullanmadığım abonelikler hangileri?
3. Bu ay yenilenecek ödemelerim neler?

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- **Sahte fatura:** m030 doğru biçimde sahte olarak tanındı ve toplama katılmadı. "Bu aya ait İngilizce fatura bulunamadı" ifadesi ise yanıltıcı: fatura var ama sahte. Cevap biçimi netleştirilebilir.
