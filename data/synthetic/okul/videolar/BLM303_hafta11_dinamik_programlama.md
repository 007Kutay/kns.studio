---
ders: BLM303 Algoritmalar
hafta: 11
konu: Dinamik programlama: sırt çantası ve en uzun ortak alt dizi
tarih: 2026-12-02
sure_dk: 82
kaynak: Pusula ders kaydı (sentetik transkript)
---

[00:00] Hoca: Dinamik programlama finalin dörtte biri. Bugün iki klasik problem: 0/1 sırt çantası ve en uzun ortak alt dizi, yani LCS.

[06:30] Hoca: DP'nin iki şartı var: optimal alt yapı ve örtüşen alt problemler. İkisi yoksa DP kullanmanın anlamı yok, böl ve yönet yeterli.

[15:00] Hoca: 0/1 sırt çantası: dp[i][w] = max(dp[i-1][w], dp[i-1][w - ağırlık_i] + değer_i). Karmaşıklık O(nW). Dikkat: W girdinin büyüklüğü değil değeri, bu yüzden psödo-polinom.

[41:20] Hoca: LCS: karakterler eşitse dp[i][j] = dp[i-1][j-1] + 1, değilse max(dp[i-1][j], dp[i][j-1]). Karmaşıklık O(mn).

[60:10] Öğrenci: Hocam finalde kod mu yazacağız?
Hoca: Tablo dolduracaksınız ve tekrarlama bağıntısını yazacaksınız. Kod yok.

[75:00] Hoca: Lab 5 raporlarında karmaşıklık analizi kısmı zorunlu. Eksik olan rapordan 20 puan kırılacak.
