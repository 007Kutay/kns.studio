### Hangi model nerede iyi?
- **Sekreter için Gemini 3.5 Flash-Lite.** Doğru yönlendirmede %79 (v2) ile en iyisi, p50 gecikmesi 0,7 sn. Liste fiyatıyla 1000 görev 0,84 $, ücretsiz katmanda 0 $. Model rehberi: [`docs/MODEL_GUIDE.md`](docs/MODEL_GUIDE.md).
- **Yerel qwen3 4B (Ollama), 20B bulut modeline neredeyse yetişiyor** (%55 ve %58). İnternetsiz ve bedava; bu yüzden yedek sekreter olarak yeterli. Dağınık Türkçede ise en zayıf model (%37).
- **Küçük modeller fazla soru soruyor.** gpt-oss-20b 62, qwen3 4B 69 görevde plan yapabilecekken "hangisini kastediyorsun?" diye sordu. Bu, belirsiz görevlerde onları güvenli gösteriyor (%91 / %70), ama diğer türlerde puanlarını düşürüyor.
- **Elle yazılmış görevler sentetiklerden belirgin biçimde zor.** Gemini v2 sentetiklerde %81, altın sette %63 aldı. Sentetik set gerçek kullanımı olduğundan kolay gösteriyor; altın seti her zaman ayrı raporluyoruz.

### Ne beklenmedikti?
- **Hataların çoğu modelden değil uygulamadan çıktı.** Uçtan uca testte başarısız 25 görevin 12'si kod ya da prompt kusuruydu:
  - Yerel model, bir tool açıklamasındaki örnek mail numarasını (`i008`) kopyaladı; o mail test anında henüz yoktu. 3 görev.
  - Mail ajanı "ekibe yaz" denince alıcıları sordu; "ekip" grubunu `kisi_bul` ile kendisi bulabiliyordu. 4 görev. Bir görevde de taslağı `taslak_yaz` ile kaydetmeden yalnız metin olarak gösterdi. Toplam 5 görev.
  - Mail araması "annem'in" gibi ekli kelimeleri ve çok kelimeli aramaları kaçırdı. 2 görev.
  - "Okul bildirimleri" ifadesi, kargo mailleri için kullandığımız `bildirim` etiketiyle çakıştı. 1 görev.
  - Vardiya ajanı onay isterken sekreter işi takvim ajanına da verdi; takvim ajanı vardiyaları **onaysız** ekledi. 1 görev. Bu, onay mekanizmasında bir açıktı.
- **Prompt düzeltmesi hatanın türünü değiştirdi.** v2'deki "en az ajan" kuralı gereksiz ajan hatalarını 40'tan 14'e indirdi. Aynı sürümdeki belirsizlik kuralı ise sekreteri gereğinden temkinli yaptı (gereksiz soru 4 → 16). Injection görevlerinde talimat yine uygulanmadı, ama sekreter maili hiç açmadan soru sorduğu için kullanıcıyı uyaramadı (uyarı oranı %56).
- **Ücretsiz katman limitleri ölçümün kendisini etkiledi.** Groq'un günlük kotası iki gün üst üste test ortasında doldu (85 görev ölçülemedi). Ollama, bilgisayar yeniden başlayınca açılmadığı için ilk turda 98 görevin hepsini "bağlantı hatası" olarak kaydetti. Hatalı satırlar ayrı sayıldı ve yeniden koşuldu (`--tekrar-hata`).

### Neyi değiştirdik?
| Sürüm | Değişiklik | Etki |
|---|---|---|
| Prompt v1 → v2 | "Gereken en az ajan" kuralı, belirsiz göndermelerde soru, "iptal için hatırlat" ret değildir | Gemini %74 → %79, gereksiz ajan 40 → 14 |
| Prompt v2 → v3 | Belirsizlik kuralı daraltıldı (konu ya da kaynak adı varsa sorma, ajan baksın); vardiya ekleme yalnız vardiya ajanında | ölçülecek |
| Kod | Vardiya: örnek id kaldırıldı, id'siz "en son program"; mail araması kelime kelime ve eklere dayanıklı; "ekip" grubu; etiket adı `kargo`; takvim ajanı vardiya eklemiyor | ölçülecek (`uctan_uca_onceki.csv` ile karşılaştırma) |
| Yöntem | Sonuçlara `surum` sütunu, hatalı satırları yeniden koşma, "kabul edilebilir" ikinci metrik | v1 ve v2 aynı görevlerde kıyaslanabiliyor |

### Sınırlar
- Testler sentetik veriyle ve sabit bir "şimdi" (07.12.2026 21:00) ile koşuldu. Gerçek bir posta kutusunda sonuçlar farklı olabilir.
- Uçtan uca test yalnız iki ajanı (mail, vardiya) kapsıyor. Diğer ajanlar yalnız yönlendirme testinde ve birkaç elle denemede ölçüldü.
- "Kabul edilebilir" metrik sonuçlar görüldükten sonra eklendi. Bu yüzden katı metrik her tabloda ayrıca veriliyor.
