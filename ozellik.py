"""Açılıp kapanabilen özellikler (Ayarlar sayfası). Ayar dosyasında "ozellikler": {ad: bool}; yazılmamış olan açıktır.

Ayarı yalnız yönetici değiştirir; bütün hesaplar için geçerlidir. Kapalı özelliğin sayfası ve API'si 404 döner,
menüde görünmez.
"""
from __future__ import annotations

# (ad, başlık, açıklama)
LISTE = (
    ("oturumlar", "Oturumlar ve terminal",
     "Screen oturumları, tarayıcıdaki terminal ve sohbeti screen'de açma."),
    ("pano", "Pano",
     "Proje ve karar panosu. Kapalıyken ajan kart açmaz, tur sonunda yalnız hafızayı denetler."),
    ("notlar", "Notlar", "Üst menüdeki not defteri; bütün cihazlarda aynı."),
    ("arama", "Sohbetlerde arama", "Sohbet listesinin üstünde arama kutusu; başlık ve mesajlarda arar."),
    ("degisiklik", "Değişiklik özeti",
     "Ajan dosya değiştirdiğinde turun sonunda \"N dosya değişti\" kartı; dokununca farkı gösterir."),
    ("sunucu", "Sunucu durumu",
     "Üst çubukta CPU, bellek ve disk göstergesi. Disk %90'ı geçince Telegram'a uyarı."),
    ("yorumlar", "Kart yorumları",
     "Pano kartına yorum yazılır; ajan o kartın işine döndüğünde okunmamış yorumları alır."),
    ("rutinler", "Zamanlanmış işler",
     "Belirlediğin gün ve saatte ajana giden görevler; her çalıştırma kendi sohbetini açar."),
    ("istemler", "Hazır istemler",
     "Sohbette \"/\" yazınca sık kullandığın istemler çıkar; aşağıdan eklenir ve düzenlenir."),
)
ISTEM_SINIRI = 40
ADLAR = tuple(ad for ad, _, _ in LISTE)


def oku(ayar: dict) -> dict[str, bool]:
    kayit = ayar.get("ozellikler") or {}
    return {ad: kayit.get(ad) is not False for ad in ADLAR}


def temizle(veri) -> dict[str, bool]:
    """İstemciden gelen {ad: bool}: bilinmeyen ad ve bool olmayan değer atılır."""
    if not isinstance(veri, dict):
        return {}
    return {ad: deger for ad, deger in veri.items() if ad in ADLAR and isinstance(deger, bool)}


def istemleri_temizle(veri) -> list[dict]:
    """[{ad, metin}]: ad kısa ve boşluksuz (sohbette "/ad"), metin boş olamaz. Hatalıda ValueError."""
    if not isinstance(veri, list) or len(veri) > ISTEM_SINIRI:
        raise ValueError(f"En çok {ISTEM_SINIRI} istem olabilir.")
    sonuc, adlar = [], set()
    for x in veri:
        ad = str((x or {}).get("ad") or "").strip().lstrip("/")
        metin = str((x or {}).get("metin") or "").strip()
        if not ad and not metin:
            continue
        if not ad or len(ad) > 32 or any(c.isspace() for c in ad):
            raise ValueError(f"İstem adı boşluksuz ve en çok 32 harf olmalı: {ad or '(boş)'}")
        if not metin or len(metin) > 8000:
            raise ValueError(f"/{ad}: metin boş ya da çok uzun.")
        if ad.lower() in adlar:
            raise ValueError(f"/{ad} iki kez yazılmış.")
        adlar.add(ad.lower())
        sonuc.append({"ad": ad, "metin": metin})
    return sonuc
