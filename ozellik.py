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
)
ADLAR = tuple(ad for ad, _, _ in LISTE)


def oku(ayar: dict) -> dict[str, bool]:
    kayit = ayar.get("ozellikler") or {}
    return {ad: kayit.get(ad) is not False for ad in ADLAR}


def temizle(veri) -> dict[str, bool]:
    """İstemciden gelen {ad: bool}: bilinmeyen ad ve bool olmayan değer atılır."""
    if not isinstance(veri, dict):
        return {}
    return {ad: deger for ad, deger in veri.items() if ad in ADLAR and isinstance(deger, bool)}
