---
name: haftalik-brif
description: Tek sayfalık haftalık "CEO brifingi" şablonu ve yazım kuralları. Haftalık ya da günlük brif, "bu hafta neler var", risk özeti isteklerinde kullan.
---

# Haftalık brif şablonu

Brif en fazla 1 sayfa (≈350 kelime). Aşağıdaki başlıkları bu sırayla kullan; boş kalan bölümü "—" ile geç.

```
# Haftalık brif · <hafta aralığı>

## Bu haftanın 3 önceliği
1. <iş> — <son tarih> — <neden öncelikli, tek cümle>
2. ...
3. ...

## Takvim
| Gün | Önemli olaylar |
|---|---|
(sınav, teslim, vardiya, toplantı, mülakat; rutin dersleri yazma)

## Riskler
- Çakışmalar: <etkinlik A ↔ etkinlik B, gün saat>
- 48 saatten az kalan işler
- Eksik belgeler / şüpheli mailler

## Kaçan sözler
- <kime> · <ne söz verildi> · <ne zamana> · <durum>

## Cevap bekleyenler
- <kimden> · <konu> · <ne bekleniyor>

## Bu hafta ne yaptım (proje)
- <son commit mesajları, en fazla 5>
```

## Öncelik seçimi
Puan = etki (sınav/iş/başvuru = 3, ekip işi = 2, kişisel = 1) × aciliyet (≤48 sa = 3, ≤7 gün = 2, sonrası = 1).
En yüksek 3 puanı seç. Eşitlikte son tarihi yakın olan önce.

## Neden ayrı bir skill?
Brif formatı haftada bir kullanılıyor ve uzun; brif ajanının her çağrısında prompt'ta durması gereksiz.
Format değişince yalnız bu dosya güncelleniyor.
