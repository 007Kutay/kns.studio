---
ders: BLM301 Veritabanı Sistemleri
hafta: 9
konu: Normalizasyon: 3NF ve BCNF
tarih: 2026-12-01
sure_dk: 65
kaynak: Pusula ders kaydı (sentetik transkript)
---

[00:00] Hoca: Geçen hafta 1NF ve 2NF'yi gördük. Bugün 3NF ve BCNF. Final ağırlığının üçte biri normalizasyon, bunu unutmayın.

[05:20] Hoca: 3NF'nin şartı: tablo 2NF'de olacak ve anahtar olmayan hiçbir sütun başka bir anahtar olmayan sütuna geçişli olarak bağlı olmayacak. Örnek: Öğrenci(no, ad, bölüm_kodu, bölüm_adı). bölüm_adı, bölüm_kodu üzerinden öğrenci numarasına geçişli bağlı. Çözüm: Bölüm tablosunu ayırmak.

[21:40] Hoca: BCNF daha sıkı: her fonksiyonel bağımlılıkta sol taraf bir süper anahtar olmalı. 3NF'de olup BCNF'de olmayan klasik örnek: Ders(öğrenci, ders, hoca); hoca → ders bağımlılığı var ama hoca süper anahtar değil.

[40:15] Öğrenci: Hocam BCNF'ye ayırınca bağımlılık kaybolabilir mi?
Hoca: Evet, kayıpsız birleştirme korunur ama bağımlılık korunmayabilir. Finalde bunu "neden" diye sorabilirim.

[58:00] Hoca: Proje gruplarınız konu onayını Çarşamba 17:00'ye kadar mail ile göndersin. Gönderen grup arkadaşını cc'ye eklesin.
