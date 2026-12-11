# Ajan kartı: `mail`

Kişisel, okul ve iş mail hesaplarını arar, okur, özetler ve önceliklendirir; mailleri okundu işaretler; tanıtım/bülten klasörlerini listeler; tek tek ve onaylı siler; cevap ve bilgilendirme taslakları yazar. Kişi ve grup (ör. "ekip") adreslerini bulur. Onaysız mail göndermez.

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

- **"Ekibe yaz" denince alıcı soruyordu** (4 görev, s056, s060, s067, s072). "Ekip" grubunu `kisi_bul` ile kendisi bulabiliyordu. Prompt'a eklendi: grup ya da isim verilmişse alıcı sorma. Düzeltildi, yeniden ölçülecek.
- **Taslağı kaydetmeden gösterme** (s059). Prompt'a "her zaman taslak_yaz ile kaydet" kuralı eklendi.
- **Ekli kelimelerle arama** ("annem'in", "Selin'den") ve çok kelimeli aramalar ("Kerem doğum günü") sonuç vermiyordu (s009, s208). Arama artık kelime kelime yapılıyor, kesme işaretinden sonraki ekleri atıyor ve kişinin rolüne de bakıyor. Testli.
- **"Okul bildirimleri"** ifadesi `bildirim` etiketiyle çakışıyordu (g006). Etiketin adı `kargo` yapıldı.
- **Önceliklendirme:** İlk gerçek denemede bütün mailler "Yüksek" etiketlenmişti. `oncelik-puani` skill'i bunun için yazıldı.
- **Tarih ve gün adı karışıklığı:** Model bir kez "Perşembe 14.12" yazdı (doğrusu 10.12) ve bir kez Ece'nin müsait olmadığı saati karıştırdı. Bunlar model hatası; kalite ajanı tarih ve gün tutarlılığını denetliyor.
