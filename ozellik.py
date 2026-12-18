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
    ("geri_al", "Turu geri al",
     "Değişiklik kartında \"Bu turu geri al\": ajanın o turda düzenlediği dosyalar eski hâline döner (komutla yapılanlar hariç)."),
    ("plan", "Plan modu",
     "Yazma kutusunda Plan seçimi: ajan yalnız okuyup plan çıkarır, \"Planı uygula\" deyince işe başlar."),
    ("baglam", "Bağlam ve kullanım göstergesi",
     "Yazma kutusunda sohbetin bağlamının ne kadar dolu olduğu, kullanım limiti ve sohbetin maliyeti."),
    ("sunucu", "Sunucu durumu",
     "Üst çubukta CPU, bellek ve disk göstergesi. Disk %90'ı geçince telefona uyarı."),
    ("yorumlar", "Kart yorumları",
     "Pano kartına yorum yazılır; ajan o kartın işine döndüğünde okunmamış yorumları alır."),
    ("rutinler", "Zamanlanmış işler",
     "Belirlediğin gün ve saatte ajana giden görevler; her çalıştırma kendi sohbetini açar."),
    ("hafiza", "Hafıza",
     "Ajanın kalıcı notlarını (proje ve kural notları) listele, oku, düzenle. Sır gibi görünen satırlar gösterilmez."),
    ("profiller", "Ajan profilleri",
     "Kendi talimatı, modeli ve izin düzeyi olan ajanlar (ör. kod gözden geçirici); yeni sohbet açarken seçilir."),
    ("beceriler", "Öğrenen beceriler",
     "Ajan zor bir işi çözünce \"beceri olarak kaydedeyim mi?\" diye önerir; onaylarsan yöntemi Claude Code becerisi olarak kaydeder. Hafıza sayfasında listelenir."),
    ("onizleme", "Zengin önizleme",
     "Ajanın yanıtındaki Mermaid diyagramları ve matematik formülleri çizilir; HTML ve SVG kod bloklarına \"Önizle\" düğmesi gelir."),
    ("karsilastir", "Model karşılaştırma",
     "Aynı soruyu iki modele sorup yanıtları, süreyi ve maliyeti yan yana gör. Her taraf ayrı bir sohbettir."),
    ("once_sonra", "Önce/sonra görseli",
     "Ajan bir arayüzü değiştirince eski ve yeni ekran görüntüsü sohbette kaydırarak karşılaştırılır; \"Olmuş\" ya da \"Geri al\" dersin. Görüntüyü sunucu alır, ajan sen istemedikçe okumaz."),
    ("dal", "Sohbeti dallandırma",
     "Bir mesajdan \"Dallandır\": asıl sohbet bozulmadan o noktadan ikinci bir sohbet açılır. Dal, o ana kadarki konuşmayı taşır; uzun sohbette her mesajı daha çok token harcar."),
    ("calisma", "Çalışma paneli",
     "Sohbetin sağında açılıp kapanan panel: ajanın o anki adımı, dokunduğu dosyalar ve test sonuçları. Ajan çalıştırmaz."),
    ("ozet", "Günlük özet",
     "Sohbetin açılış ekranında cevabını bekleyenler, denemen gerekenler ve sen yokken bitenler. Ajan çalıştırmaz."),
    ("bildirim", "Telefon bildirimi",
     "Yanıt bitince ya da bir kart karar ve deneme bekleyince telefona bildirim. Ayarlar → Telefon'dan her cihazda açılır."),
    ("istemler", "Hazır istemler",
     "Sohbette \"/\" yazınca sık kullandığın istemler çıkar; aşağıdan eklenir ve düzenlenir."),
)
ISTEM_SINIRI = 40
PROFIL_SINIRI = 20
# izin düzeyi → Claude Code'da kapatılan araçlar (--disallowedTools)
IZINLER = {"tam": ("Tam yetki", ()),
           "duzenlemesiz": ("Dosya düzenlemez", ("Edit", "MultiEdit", "Write", "NotebookEdit")),
           "salt_okunur": ("Salt okunur", ("Edit", "MultiEdit", "Write", "NotebookEdit", "Bash"))}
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


def profilleri_temizle(veri, modeller: dict, eforlar: dict) -> list[dict]:
    """[{ad, aciklama, istem, model, efor, izin}]: ad tekil ve dolu. Hatalıda ValueError."""
    if not isinstance(veri, list) or len(veri) > PROFIL_SINIRI:
        raise ValueError(f"En çok {PROFIL_SINIRI} profil olabilir.")
    sonuc, adlar = [], set()
    for x in veri:
        x = x if isinstance(x, dict) else {}
        ad = " ".join(str(x.get("ad") or "").split())
        istem = str(x.get("istem") or "").strip()
        if not ad and not istem:
            continue
        if not ad or len(ad) > 40:
            raise ValueError("Profil adı dolu ve en çok 40 harf olmalı.")
        if ad.casefold() in adlar:
            raise ValueError(f"Aynı adla iki profil var: {ad}")
        if len(istem) > 8000:
            raise ValueError(f"{ad}: talimat en çok 8000 karakter.")
        model, efor, izin = str(x.get("model") or ""), str(x.get("efor") or ""), str(x.get("izin") or "tam")
        if model not in modeller or efor not in eforlar or izin not in IZINLER:
            raise ValueError(f"{ad}: geçersiz model, efor ya da izin.")
        adlar.add(ad.casefold())
        sonuc.append({"ad": ad, "aciklama": " ".join(str(x.get("aciklama") or "").split())[:160], "istem": istem,
                      "model": model, "efor": efor, "izin": izin})
    return sonuc
