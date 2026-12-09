# Ajan kartı: `mail`

Kişisel, okul ve iş mail hesaplarını arar, okur, özetler ve önceliklendirir; cevap ve bilgilendirme taslakları yazar. Kişi ve grup (ör. "ekip") adreslerini bulur. Onaysız mail göndermez.

## Model

- **Varsayılan:** `groq/openai/gpt-oss-120b`
- **Yedekler (sırayla):** `gemini/gemini-3.5-flash-lite`, `ollama_chat/qwen3:4b-instruct-2507-q4_K_M`

## Entegrasyon

Posta kutuları (sentetik: JSON; kişisel/okul/iş hesapları) · SQLite taslaklar · gerçek IMAP/Gmail MCP ile değiştirilebilir

## Tool'lar

| Tool | Ne yapar | Onay |
|---|---|---|
| `kisi_bul` | Kişi ya da grup adından e-posta adresi bulur. Grup adı verilirse (ör. 'ekip') üyeleri döner. | - |
| `mail_ara` | Mailleri arar ve EN YENİDEN EN ESKİYE sıralı liste döndürür. Birden çok maili özetlemek için govde_ekle=true kullan; mailleri tek tek mail_oku ile açma. | - |
| `mail_gonder` | Kayıtlı bir taslağı GÖNDERİR. Geri alınamaz; insan onayı gerekir. Yalnız kullanıcı açıkça göndermeni istediyse kullan. | **evet** |
| `mail_oku` | Bir mailin tamamını okur. | - |
| `mail_okundu_yap` | Mailleri OKUNDU (ya da okunmadı) işaretler. Geri alınabilir, onay gerekmez. | - |
| `mail_sil` | TEK bir maili siler. Geri alınamaz; insan onayı gerekir. Toplu silme yapılmaz: her mail için ayrı onay. | **evet** |
| `taslak_yaz` | Mail TASLAĞI kaydeder (göndermez). Alıcılar e-posta adresi olmalı. Kalite ajanı taslakları otomatik denetler. | - |
| `taslaklari_listele` | Kayıtlı taslakları listeler (kalite denetimi sonucuyla). | - |

## Skills (gerektiğinde yüklenir)

- [`mail-uslubu`](../../skills/mail-uslubu/SKILL.md): Kullanıcının mail üslubunu alıcıya göre uygular (hoca, işveren, ekip, arkadaş). Herhangi bir mail TASLAĞI yazmadan önce kullan.
- [`oncelik-puani`](../../skills/oncelik-puani/SKILL.md): Mailleri 0-100 arası öncelik puanıyla sıralar (kim, aciliyet, cevap bekleniyor mu, son tarih, şüphe). Mail özetleme, önceliklendirme ve "önemli olanlar hangileri" isteklerinde kullan.

## İzinler

- İnsan onayı gereken eylemler: `mail_gonder`, `mail_sil`
- Günlük bütçe: $0.05; dolunca yalnız yerel model kullanılır.

## Proaktif davranış

- zamanlanmış `0 8 * * *`: Dünden bu yana gelen okunmamış mailleri hesap hesap önceliklendir; cevap bekleyenleri ve son tarihleri listele.

## Örnek görevler

1. Selin'in son 3 mailini özetle
2. İş mailimdeki son mailler ne hakkında, kısaca anlat
3. Ekibe Perşembe toplantısının kayabileceğini bildiren bir taslak yaz ama Murat'a değil

_Çıktılar için: `uv run kns --kartlar --calistir`_

## Bilinen hatalar

- Task 05 test sonuçlarından doldurulacak.
