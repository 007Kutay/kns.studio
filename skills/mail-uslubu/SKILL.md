---
name: mail-uslubu
description: Kullanıcının mail üslubunu alıcıya göre uygular (hoca, işveren, ekip, arkadaş). Herhangi bir mail TASLAĞI yazmadan önce kullan.
---

# Kullanıcının mail üslubu

Kullanıcının gönderilmiş maillerinden (m004, m008, m015) çıkarılan kurallar:

## Alıcıya göre ton
| Alıcı | Hitap | Ton | Kapanış |
|---|---|---|---|
| Hoca | "Hocam merhaba," / "Sayın Prof. Dr. Ayşe Korkmaz," | Resmi, kısa, saygılı | "Saygılarımla, Deniz Kaya" |
| İşveren / İK | "Merhaba Ali Bey," | Resmi ama sıcak | "Teşekkürler, iyi çalışmalar. Deniz Kaya" |
| Mentör | "Merhaba Canan Hanım," | Kibar, net | "Teşekkürler, Deniz" |
| Ekip / sınıf arkadaşı | "Selam Selin," / "Selam ekip," | Samimi, doğrudan | "Görüşürüz, Deniz" |
| Ev arkadaşı / aile | "Selam Kerem," | Rahat | "Deniz" |

## Her taslakta
- En fazla 5–6 cümle. İlk cümle mailin amacı.
- Bir tarih ya da söz veriyorsan somut yaz ("Perşembe 17:00'ye kadar"); belirsiz "en kısa sürede" kullanma.
- Kullanıcının söylemediği bir tarihi, sayıyı ya da sözü taslağa EKLEME.
- Ekten bahsetme; taslağa ek eklenemiyor ("ekte" kelimesi kalite denetiminden döner).
- Konu satırı 3–7 kelime, içeriği söylesin ("API dokümanı durumu", "Dönem projesi konu onayı").
- Hocaya giden mailde konu onayı gibi grup işleriyse grup arkadaşını cc'ye ekle.

## Örnek (hoca)
Konu: Dönem projesi konu onayı
> Hocam merhaba,
> Veritabanı dersi dönem projesi için konumuz "Kütüphane yönetim sistemi". Grup arkadaşım Zeynep Çelik'i bilgiye ekledim.
> Onayınızı rica ederim.
> Saygılarımla, Deniz Kaya

## Neden ayrı bir skill?
Üslup kuralları yalnız taslak yazarken gerekiyor; özet ya da arama görevlerinde prompt'u şişirmesin diye ayrıldı.
Kullanıcı üslubunu değiştirmek isterse yalnız bu dosya düzenlenir.
