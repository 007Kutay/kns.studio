---
ders: MAT305 Mühendislikte Matematiksel Yöntemler
hafta: 11
konu: Laplace dönüşümü ile başlangıç değer problemleri
tarih: 2026-12-03
sure_dk: 78
kaynak: Pusula ders kaydı (sentetik transkript)
---

[00:00] Hoca: Arkadaşlar, bugün Laplace dönüşümünü kullanarak başlangıç değer problemlerini çözeceğiz. Finalde bu konudan en az bir soru kesin geliyor, onu baştan söyleyeyim.

[03:10] Hoca: Ana fikir şu: türevin Laplace dönüşümü. L{y'} eşittir s çarpı Y(s) eksi y(0). İkinci türev için L{y''} eşittir s kare Y(s) eksi s y(0) eksi y'(0). Bu iki formülü formül kağıdınıza mutlaka yazın.

[11:45] Hoca: Örnek: y'' + 3y' + 2y = 0, y(0) = 1, y'(0) = 0. Her iki tarafın dönüşümünü alıyoruz. s kare Y eksi s, artı 3 s Y eksi 3, artı 2Y eşittir sıfır. Y'yi yalnız bırakırsak Y(s) = (s + 3) / ((s + 1)(s + 2)).

[24:30] Hoca: Şimdi kısmi kesirlere ayırıyoruz. A bölü (s+1) artı B bölü (s+2). A = 2, B = -1 çıkıyor. Ters dönüşümle y(t) = 2e^(-t) − e^(-2t).

[38:00] Öğrenci: Hocam sağ taraf sıfır değilse?
Hoca: Güzel soru. O zaman sağ tarafın da dönüşümünü alırsınız; tabloyu kullanacaksınız. Mesela sağ taraf e^(-3t) ise dönüşümü 1/(s+3).

[52:20] Hoca: En sık yapılan hata: y(0) ve y'(0) terimlerinin işaretini unutmak. Geçen yılın finalinde sınıfın yarısı burada puan kaybetti.

[70:05] Hoca: Ödev: kitaptaki 6.2 bölümünden 4, 7 ve 12. sorular. Gelecek hafta Fourier serilerine başlıyoruz.
