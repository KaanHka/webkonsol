#!/usr/bin/env python3
"""Pano — proje/karar panosu (webkonsol).

Tek mantık modülü: veri, kilit, işlemler, özet metni, hafıza dosyası, olay günlüğü ve komut satırı.
giris.py'nin web uçları ve /usr/local/bin/pano aynı modülü kullanır.

Dosyalar (varsayılan /var/lib/webkonsol, izin 600):
  pano.json            sutunlar, projeler, kartlar, kararlar, rev
  pano.json.kilit      fcntl.flock kilidi: web ve komut satırı aynı anda yazınca veri bozulmaz
  pano-olaylar.jsonl   her değişiklik bir satır (karar metni tam)
  <hafıza>/proje-durum-panosu.md   her yazmadan sonra yeniden üretilir; AI oturumları iş başında okur
                                   (hafıza dizini: WEBKONSOL_HAFIZA, varsayılan ~/hafiza)

Sohbet bağı: webkonsol Claude'u WEBKONSOL_SOHBET=<sohbet> ile başlatır; o süreçten verilen `pano ekle/guncelle`
kartı sohbete bağlar (kart["sohbet"]; bir sohbetin çok kartı olabilir). `pano tur-sonu` o süreçlerin Stop kancasıdır:
iş yapılmış ama Pano ya da hafıza güncellenmemişse Claude'u bir kez geri çevirir.

Test için: PANO_DOSYA, PANO_HAFIZA_DOSYA, PANO_OLAY_DOSYA ile kopya üzerinde çalış.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guvenlik as g  # noqa: E402

TSI = timezone(timedelta(hours=3))
SUTUNLAR = [
    {"id": "karar", "ad": "Karar bekliyor"},
    {"id": "yapiliyor", "ad": "Yapılıyor"},
    {"id": "sirada", "ad": "Sırada"},
    {"id": "test", "ad": "Test"},
    {"id": "beklemede", "ad": "Beklemede"},      # başkasını bekleyen ya da kullanıcı kararıyla bekletilen
    {"id": "bitti", "ad": "Bitti"},
]
SUTUN_ADI = {s["id"]: s["ad"] for s in SUTUNLAR}
ONCELIKLER = {"yuksek": "yüksek", "orta": "orta", "dusuk": "düşük"}
ONCELIK_SIRA = {"yuksek": 0, "orta": 1, "dusuk": 2}
VARSAYILAN_PROJELER = [
    {"id": "genel", "ad": "Genel"},
]
ALANLAR = ("proje", "baslik", "ozet", "aciklama", "durum", "oturum", "oncelik", "secenekler", "deneme", "adres")
SINIR = {"baslik": 200, "ozet": 1000, "aciklama": 12000, "oturum": 64, "metin": 8000, "karar": 4000,
         "proje": 60, "secenek": 300, "deneme": 1500, "adres": 500}
# lower() "İ"yi birleşik noktalı "i̇"ye çevirir: kimlik üretmeden önce Türkçe harfler düzleştirilir
TURKCE_HARF = str.maketrans({"İ": "i", "I": "i", "ı": "i", "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ö": "o",
                             "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u", "â": "a", "î": "i", "û": "u"})
OTURUM_BICIMI = re.compile(r"[A-Za-z0-9._-]{0,64}")
SOHBET_BICIMI = re.compile(r"[0-9a-f]{8}")
PROJE_KIMLIGI = re.compile(r"[a-z0-9-]{1,32}")
# Proje renkleri (arayüzde [data-renk]); proje listesi değişkendir, renk adla değil kayıtla taşınır
RENKLER = ("mavi", "yesil", "mor", "turkuaz", "gul", "lacivert", "zeytin", "kiremit", "lila", "gri")


class PanoHatasi(ValueError):
    pass


@dataclass
class Yollar:
    dosya: Path
    olay: Path
    hafiza: Path | None


def yollar() -> Yollar:
    veri = Path(os.environ.get("WEBKONSOL_VERI", "/var/lib/webkonsol"))
    dosya = Path(os.environ.get("PANO_DOSYA", str(veri / "pano.json")))
    olay = Path(os.environ.get("PANO_OLAY_DOSYA", str(dosya.with_name("pano-olaylar.jsonl"))))
    hafiza = os.environ.get("PANO_HAFIZA_DOSYA", str(Path(os.environ.get("WEBKONSOL_HAFIZA") or Path.home() / "hafiza")
                                                     / "proje-durum-panosu.md"))
    return Yollar(dosya, olay, Path(hafiza) if hafiza else None)


def simdi() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def bu_sohbet() -> str:
    """Komut bir webkonsol sohbetinin içinden mi verildi? Sohbet kimliği ya da boş."""
    s = os.environ.get("WEBKONSOL_SOHBET", "")
    return s if SOHBET_BICIMI.fullmatch(s) else ""


def tsi(iso: str | None, bicim: str = "%d.%m.%Y %H:%M") -> str:
    if not iso:
        return ""
    try:
        return datetime.fromisoformat(iso).astimezone(TSI).strftime(bicim)
    except ValueError:
        return iso


# ---------------------------------------------------------------- veri ve kilit

def bos_pano() -> dict:
    return {"rev": 0, "sonraki_id": 1, "sutunlar": [dict(s) for s in SUTUNLAR],
            "projeler": varsayilan_projeler(), "kartlar": [], "kararlar": []}


def varsayilan_projeler() -> list[dict]:
    """Yeni panonun projeleri. PANO_PROJELER="web:Web sitesi,api:API" ile kurulumda verilebilir; sonra
    `pano proje-ekle` ya da web'den eklenir."""
    tanim = os.environ.get("PANO_PROJELER", "").strip()
    if not tanim:
        return [dict(p) for p in VARSAYILAN_PROJELER]
    projeler = []
    for parca in tanim.split(","):
        kimlik, _, ad = parca.strip().partition(":")
        if kimlik:
            projeler.append({"id": kimlik.strip(), "ad": (ad or kimlik).strip()})
    return projeler


def proje_simgesi(ad: str) -> str:
    """İki kelimenin baş harfleri ("Web sitesi" → "WS") ya da tek kelimenin ilk iki harfi ("Mağaza" → "Ma")."""
    kelimeler = re.findall(r"\w+", ad)
    if not kelimeler:
        return "?"
    buyuk = lambda h: h.replace("i", "İ").upper()
    return buyuk(kelimeler[0][0]) + (buyuk(kelimeler[1][0]) if len(kelimeler) > 1 else kelimeler[0][1:2])


def _bos_renk(projeler: list[dict]) -> str:
    sayim = {r: sum(1 for p in projeler if p.get("renk") == r) for r in RENKLER}
    return min(RENKLER, key=lambda r: sayim[r])         # en az kullanılan; eşitlikte sıradaki


def projeleri_tamamla(projeler: list[dict]) -> None:
    """Rengi olmayan projeye renk verir; ilk yazmada kalıcı olur. Simge boşsa addan üretilir."""
    for p in projeler:
        if p.get("renk") not in RENKLER:
            p["renk"] = _bos_renk(projeler)
        if not p.get("simge_elle"):
            p["simge"] = proje_simgesi(p["ad"])


def oku(y: Yollar | None = None) -> dict:
    y = y or yollar()
    veri = g.json_oku(y.dosya, {})
    if not veri:
        veri = bos_pano()
    for anahtar, deger in bos_pano().items():
        veri.setdefault(anahtar, deger)
    projeleri_tamamla(veri["projeler"])
    return veri


@contextmanager
def _kilit(y: Yollar):
    y.dosya.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(str(y.dosya) + ".kilit", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def degistir(islem, yazan: str, y: Yollar | None = None):
    """Kilit altında oku → işlem(veri) → rev+1 → atomik yaz → olay günlüğü → hafıza dosyası.
    işlem (sonuç, [olay, ...]) döner; hata için PanoHatasi atar (o zaman hiçbir şey yazılmaz)."""
    y = y or yollar()
    with _kilit(y):
        veri = oku(y)
        sonuc, olaylar = islem(veri)
        veri["rev"] = int(veri.get("rev", 0)) + 1
        g.json_yaz(y.dosya, veri)
        if olaylar:
            zaman = simdi()
            fd = os.open(y.olay, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                iz = {"sohbet": bu_sohbet()} if bu_sohbet() else {}
                for olay in olaylar:
                    f.write(json.dumps({"zaman": zaman, "yazan": yazan, **iz, **olay}, ensure_ascii=False) + "\n")
        hafizayi_yaz(veri, y)
        _sahibine_ver(y)
    return veri, sonuc


def _sahibine_ver(y: Yollar) -> None:
    """Üye panosu kendi evinde durur: sunucu (root) yazınca dosyalar yine üyenin olsun ki `pano` komutu okuyabilsin."""
    if os.geteuid() != 0:
        return
    for yol in (y.dosya, y.olay, Path(str(y.dosya) + ".kilit"), y.hafiza):
        try:
            if yol is not None and yol.exists():
                st = yol.parent.stat()
                if st.st_uid != 0 and yol.stat().st_uid != st.st_uid:
                    os.chown(yol, st.st_uid, st.st_gid)
        except OSError:
            pass


# ---------------------------------------------------------------- doğrulama

def _metin(deger, alan: str, gerekli: bool = False) -> str:
    if deger is None:
        deger = ""
    if not isinstance(deger, str):
        raise PanoHatasi(f"{alan} metin olmalı")
    deger = deger.strip()
    if gerekli and not deger:
        raise PanoHatasi(f"{alan} gerekli")
    if len(deger) > SINIR.get(alan, 4000):
        raise PanoHatasi(f"{alan} çok uzun (en çok {SINIR.get(alan, 4000)} karakter)")
    return deger


def proje_bul(veri: dict, deger) -> str:
    if not isinstance(deger, str) or not deger.strip():
        raise PanoHatasi("proje gerekli")
    aranan = deger.strip().lower()
    for p in veri["projeler"]:
        if aranan in (p["id"], p["ad"].lower()):
            return p["id"]
    raise PanoHatasi(f"proje yok: {deger} (projeler: {', '.join(p['id'] for p in veri['projeler'])})")


def _alanlari_temizle(veri: dict, alanlar: dict, yeni: bool) -> dict:
    bilinmeyen = set(alanlar) - set(ALANLAR)
    if bilinmeyen:
        raise PanoHatasi(f"bilinmeyen alan: {', '.join(sorted(bilinmeyen))}")
    temiz = {}
    for alan, deger in alanlar.items():
        if deger is None:
            continue
        if alan == "proje":
            temiz[alan] = proje_bul(veri, deger)
        elif alan == "durum":
            if deger not in SUTUN_ADI:
                raise PanoHatasi(f"durum şunlardan biri olmalı: {', '.join(SUTUN_ADI)}")
            temiz[alan] = deger
        elif alan == "oncelik":
            if deger not in ONCELIKLER:
                raise PanoHatasi(f"öncelik şunlardan biri olmalı: {', '.join(ONCELIKLER)}")
            temiz[alan] = deger
        elif alan == "oturum":
            deger = _metin(deger, "oturum")
            if not OTURUM_BICIMI.fullmatch(deger):
                raise PanoHatasi("oturum adı yalnız harf, rakam, nokta, alt çizgi, tire")
            temiz[alan] = deger
        elif alan == "adres":                           # tam adres ya da webkonsol içi yol ("/pano")
            deger = _metin(deger, "adres")
            if deger and not re.fullmatch(r"(https?://|/(?!/))[^\s<>\"\\]*", deger):
                raise PanoHatasi("adres https://… ya da /sayfa biçiminde olmalı")
            temiz[alan] = deger
        elif alan == "secenekler":
            if not isinstance(deger, list) or len(deger) > 8:
                raise PanoHatasi("seçenekler en çok 8 maddelik liste olmalı")
            temiz[alan] = [s for s in (_metin(x, "secenek") for x in deger) if s]
        else:
            temiz[alan] = _metin(deger, alan, gerekli=(alan == "baslik"))
    if yeni:
        if "baslik" not in temiz:
            raise PanoHatasi("baslik gerekli")
        if "proje" not in temiz:
            raise PanoHatasi("proje gerekli")
    return temiz


def _kart(veri: dict, kimlik) -> dict:
    try:
        kimlik = int(kimlik)
    except (TypeError, ValueError):
        raise PanoHatasi(f"geçersiz kart: {kimlik}") from None
    for k in veri["kartlar"]:
        if k["id"] == kimlik:
            return k
    raise PanoHatasi(f"kart yok: #{kimlik}")


def _olay(tur: str, kart: dict | None = None, **ek) -> dict:
    olay = {"tur": tur}
    if kart:
        olay.update({"kart": kart["id"], "proje": kart.get("proje", ""), "oturum": kart.get("oturum", ""),
                     "baslik": kart.get("baslik", "")})
    olay.update(ek)
    return olay


# ---------------------------------------------------------------- işlemler

def yeni_kart(veri: dict, alanlar: dict, yazan: str) -> tuple[dict, dict]:
    """Doğrulayıp kartı veriye ekler; (kart, olay) döner. degistir() içinde çağrılır (toplu aktarım da kullanır)."""
    temiz = _alanlari_temizle(veri, alanlar, yeni=True)
    zaman = simdi()
    kart = {"id": int(veri.get("sonraki_id", 1)), "proje": temiz["proje"], "baslik": temiz["baslik"],
            "ozet": temiz.get("ozet", ""), "aciklama": temiz.get("aciklama", ""),
            "durum": temiz.get("durum", "sirada"), "oturum": temiz.get("oturum", ""),
            "oncelik": temiz.get("oncelik", "orta"), "secenekler": temiz.get("secenekler", []),
            "deneme": temiz.get("deneme", ""), "adres": temiz.get("adres", ""),
            "sohbet": bu_sohbet(), "karar": "", "notlar": [], "olusturma": zaman, "guncelleme": zaman, "yazan": yazan}
    veri["sonraki_id"] = kart["id"] + 1
    veri["kartlar"].append(kart)
    return kart, _olay("ekle", kart, metin=SUTUN_ADI[kart["durum"]])


def kart_ekle(alanlar: dict, yazan: str, y: Yollar | None = None):
    def islem(veri):
        kart, olay = yeni_kart(veri, alanlar, yazan)
        return kart, [olay]
    return degistir(islem, yazan, y)


def kart_guncelle(kimlik, alanlar: dict, yazan: str, y: Yollar | None = None):
    def islem(veri):
        kart = _kart(veri, kimlik)
        temiz = _alanlari_temizle(veri, alanlar, yeni=False)
        sid = bu_sohbet()
        if sid and (not kart.get("sohbet") or temiz.get("durum") == "yapiliyor"):
            kart["sohbet"] = sid                        # işi üstlenen sohbet
        if "durum" in temiz:
            kart.pop("ara", None)
        degisen = {k: v for k, v in temiz.items() if kart.get(k) != v}
        if not degisen:
            return kart, []
        eski_durum = kart["durum"]
        kart.update(degisen)
        kart["guncelleme"] = simdi()
        if "durum" in degisen:
            return kart, [_olay("durum", kart, metin=f"{SUTUN_ADI[eski_durum]} → {SUTUN_ADI[kart['durum']]}")]
        return kart, [_olay("guncelle", kart, metin=", ".join(sorted(degisen)))]
    return degistir(islem, yazan, y)


def deneme_sonucu(kimlik, calisiyor: bool, metin: str, yazan: str, y: Yollar | None = None):
    """Kullanıcı Test'teki kartı denedi: çalışıyorsa kart biter, sorun varsa notuyla Sırada'ya döner."""
    def islem(veri):
        kart = _kart(veri, kimlik)
        if kart["durum"] != "test":
            raise PanoHatasi("kart Test'te değil")
        temiz = _metin(metin, "metin", gerekli=not calisiyor)
        kart["notlar"].append({"zaman": simdi(), "yazan": yazan,
                               "metin": ("Denendi, çalışıyor." if calisiyor else "Denendi, sorun var:") + (f" {temiz}" if temiz else "")})
        kart.pop("ara", None)
        kart.update(durum="bitti" if calisiyor else "sirada", guncelleme=simdi())
        return kart, [_olay("durum", kart, metin=f"{SUTUN_ADI['test']} → {SUTUN_ADI[kart['durum']]}")]
    return degistir(islem, yazan, y)


def sohbete_bagla(kimlik, sid: str, yazan: str, y: Yollar | None = None):
    def islem(veri):
        kart = _kart(veri, kimlik)
        kart["sohbet"] = sid
        return kart, []
    return degistir(islem, yazan, y)


def sohbet_kartlari(veri: dict, sid: str, ana_kart: int | None = None) -> list[dict]:
    """Sohbetin görevleri: ona bağlı kartlar ve (başka sohbet üstlenmediyse) açıldığı kart. Açıklar önce, yeni olan üstte."""
    kartlar = [k for k in veri["kartlar"] if k.get("sohbet") == sid or (k["id"] == ana_kart and not k.get("sohbet"))]
    kartlar.sort(key=lambda k: k.get("guncelleme") or "", reverse=True)
    sira = {d: i for i, d in enumerate(("yapiliyor", "karar", "test", "sirada", "beklemede", "bitti"))}
    return sorted(kartlar, key=lambda k: sira.get(k["durum"], 9))


def _sohbet_tasi(sid: str, uygun, durum: str, ara: bool, neden: str, y: Yollar | None) -> None:
    if not any(uygun(k) for k in oku(y)["kartlar"] if k.get("sohbet") == sid):
        return                                          # çoğu turda değişiklik yok: rev artmasın

    def islem(veri):
        olaylar = []
        for k in veri["kartlar"]:
            if k.get("sohbet") == sid and uygun(k):
                eski = k["durum"]
                k.update({"durum": durum, "guncelleme": simdi()})
                k.pop("ara", None)
                if ara:
                    k["ara"] = True
                olaylar.append(_olay("durum", k, metin=f"{SUTUN_ADI[eski]} → {SUTUN_ADI[durum]} ({neden})"))
        return None, olaylar
    degistir(islem, "webkonsol", y)


def ara_ver(sid: str, neden: str, y: Yollar | None = None) -> None:
    """Yanıt durduruldu ya da hata verdi: üzerinde çalışılmayan kart "yapılıyor"da kalmasın."""
    _sohbet_tasi(sid, lambda k: k["durum"] == "yapiliyor", "sirada", True, neden, y)


def surdur(sid: str, y: Yollar | None = None) -> None:
    """Sohbet yeniden çalışıyor: yarıda kalan kartlar (elle taşınmadıysa) geri döner."""
    _sohbet_tasi(sid, lambda k: k.get("ara") and k["durum"] == "sirada", "yapiliyor", False, "sohbet sürüyor", y)


def kart_sil(kimlik, yazan: str, y: Yollar | None = None):
    def islem(veri):
        kart = _kart(veri, kimlik)
        veri["kartlar"].remove(kart)
        return kart, [_olay("sil", kart)]
    return degistir(islem, yazan, y)


def karar_ver(kimlik, karar: str, yazan: str, y: Yollar | None = None):
    """Karar kararlar[]'a yazılır, kart 'sırada'ya geçer (karar verildi, iş yapılmayı bekliyor)."""
    def islem(veri):
        kart = _kart(veri, kimlik)
        metin = _metin(karar, "karar", gerekli=True)
        zaman = simdi()
        kart.update({"karar": metin, "durum": "sirada", "guncelleme": zaman})
        kart.pop("ara", None)
        veri["kararlar"].append({"zaman": zaman, "kart": kart["id"], "proje": kart["proje"],
                                 "baslik": kart["baslik"], "karar": metin, "yazan": yazan})
        return kart, [_olay("karar", kart, metin=metin)]
    return degistir(islem, yazan, y)


def not_ekle(kimlik, metin: str, yazan: str, y: Yollar | None = None):
    def islem(veri):
        kart = _kart(veri, kimlik)
        temiz = _metin(metin, "metin", gerekli=True)
        kart["notlar"].append({"zaman": simdi(), "yazan": yazan, "metin": temiz})
        kart["guncelleme"] = simdi()
        return kart, [_olay("not", kart, metin=temiz)]
    return degistir(islem, yazan, y)


def yorum_ekle(kimlik, metin: str, yazan: str, y: Yollar | None = None):
    """Kullanıcının Claude'a yorumu: Claude o kartın sohbetine bir sonraki mesajda okunmamış yorumları alır."""
    def islem(veri):
        kart = _kart(veri, kimlik)
        temiz = _metin(metin, "metin", gerekli=True)
        kart.setdefault("yorumlar", []).append({"zaman": simdi(), "yazan": yazan, "metin": temiz, "okundu": None})
        kart["yorumlar"] = kart["yorumlar"][-100:]
        kart["guncelleme"] = simdi()
        return kart, [_olay("yorum", kart, metin=temiz)]
    return degistir(islem, yazan, y)


def yorum_sil(kimlik, sira, zaman: str, yazan: str, y: Yollar | None = None):
    def islem(veri):
        kart = _kart(veri, kimlik)
        try:
            n = kart.get("yorumlar", [])[int(sira)]
        except (IndexError, TypeError, ValueError):
            raise PanoHatasi("yorum yok") from None
        if n.get("zaman") != zaman:
            raise PanoHatasi("yorum değişmiş; sayfayı yenile")
        del kart["yorumlar"][int(sira)]
        return kart, [_olay("yorum-sil", kart, metin=n.get("metin", ""))]
    return degistir(islem, yazan, y)


def yorumlari_teslim(sid: str, ana_kart: int | None = None, y: Yollar | None = None) -> list[tuple[dict, dict]]:
    """Sohbetin kartlarındaki okunmamış yorumlar [(kart, yorum)]; okundu olarak işaretlenir. Yoksa hiçbir şey yazılmaz."""
    if not any(not n.get("okundu") for k in sohbet_kartlari(oku(y), sid, ana_kart) for n in k.get("yorumlar", [])):
        return []

    def islem(veri):
        teslim = []
        for k in sohbet_kartlari(veri, sid, ana_kart):
            for n in k.get("yorumlar", []):
                if not n.get("okundu"):
                    n["okundu"] = simdi()
                    teslim.append(({"id": k["id"], "baslik": k["baslik"]}, dict(n)))
        return teslim, [_olay("yorum-okundu", None, adet=len(teslim), sohbet_id=sid)]
    return degistir(islem, "webkonsol", y)[1]


def not_sil(kimlik, sira, zaman: str, yazan: str, y: Yollar | None = None):
    """Sıra + zaman birlikte doğrulanır: başka biri arada not eklediyse yanlış not silinmez."""
    def islem(veri):
        kart = _kart(veri, kimlik)
        try:
            n = kart["notlar"][int(sira)]
        except (IndexError, TypeError, ValueError):
            raise PanoHatasi("not yok") from None
        if n.get("zaman") != zaman:
            raise PanoHatasi("not değişmiş; sayfayı yenile")
        del kart["notlar"][int(sira)]
        kart["guncelleme"] = simdi()
        return kart, [_olay("not-sil", kart, metin=n.get("metin", ""))]
    return degistir(islem, yazan, y)


def proje_ekle(ad: str, yazan: str, kimlik: str | None = None, y: Yollar | None = None, *,
               renk: str | None = None, simge: str | None = None):
    """Yeni proje ya da (kimlik varsa) düzenleme. renk/simge None: olduğu gibi kalır; simge "": addan üretilir."""
    def gorunus(p, projeler):
        if renk is not None:
            if renk not in RENKLER:
                raise PanoHatasi(f"renk yok: {renk} (renkler: {', '.join(RENKLER)})")
            p["renk"] = renk
        if simge is not None:
            harf = _metin(simge, "simge")
            if len(harf) > 2:
                raise PanoHatasi("simge en çok 2 karakter")
            p.pop("simge_elle", None)
            if harf:
                p.update(simge=harf, simge_elle=True)
        projeleri_tamamla(projeler)

    def islem(veri):
        temiz = _metin(ad, "proje", gerekli=True)
        if kimlik:
            for p in veri["projeler"]:
                if p["id"] == kimlik:
                    eski = p["ad"]
                    if any(d is not p and d["ad"].lower() == temiz.lower() for d in veri["projeler"]):
                        raise PanoHatasi(f"proje zaten var: {temiz}")
                    p["ad"] = temiz
                    gorunus(p, veri["projeler"])
                    return p, [_olay("proje", proje=p["id"], metin=f"{eski} → {temiz}" if eski != temiz else "görünüş")]
            raise PanoHatasi(f"proje yok: {kimlik}")
        yeni_kimlik = re.sub(r"[^a-z0-9]+", "-", temiz.translate(TURKCE_HARF).lower()).strip("-")[:32]
        if not PROJE_KIMLIGI.fullmatch(yeni_kimlik or ""):
            raise PanoHatasi("proje adından kimlik üretilemedi")
        if any(p["id"] == yeni_kimlik or p["ad"].lower() == temiz.lower() for p in veri["projeler"]):
            raise PanoHatasi(f"proje zaten var: {temiz}")
        p = {"id": yeni_kimlik, "ad": temiz}
        veri["projeler"].append(p)
        gorunus(p, veri["projeler"])
        return p, [_olay("proje", proje=p["id"], metin=f"eklendi: {temiz}")]
    return degistir(islem, yazan, y)


# ---------------------------------------------------------------- özet ve hafıza

def _proje_adi(veri: dict, kimlik: str) -> str:
    return next((p["ad"] for p in veri["projeler"] if p["id"] == kimlik), kimlik)


def _sirali(kartlar: list[dict]) -> list[dict]:
    return sorted(kartlar, key=lambda k: (ONCELIK_SIRA.get(k.get("oncelik"), 1), k["id"]))


def _gruplar(veri: dict, proje: str | None = None) -> dict[str, list[dict]]:
    gruplar = {s["id"]: [] for s in SUTUNLAR}
    for k in veri["kartlar"]:
        if proje and k["proje"] != proje:
            continue
        gruplar.setdefault(k["durum"], []).append(k)
    return {d: _sirali(v) for d, v in gruplar.items()}


def ozet_metni(veri: dict, proje: str | None = None) -> str:
    gruplar = _gruplar(veri, proje)
    satirlar = [f"Pano — {datetime.now(TSI).strftime('%d.%m.%Y %H:%M')} TSİ · rev {veri.get('rev', 0)}"]
    for durum in ("karar", "yapiliyor", "sirada", "test", "beklemede"):
        kartlar = gruplar.get(durum, [])
        satirlar.append(f"\n{SUTUN_ADI[durum]} ({len(kartlar)})")
        for k in kartlar:
            ek = [ONCELIKLER.get(k["oncelik"], k["oncelik"])]
            if k.get("oturum"):
                ek.append(f"oturum: {k['oturum']}")
            satirlar.append(f"  #{k['id']} [{_proje_adi(veri, k['proje'])}] {k['baslik']} · {' · '.join(ek)}")
    son = [c for c in veri["kararlar"] if not proje or c["proje"] == proje][-5:]
    if son:
        satirlar.append("\nSon kararlar")
        for c in reversed(son):
            satirlar.append(f"  {tsi(c['zaman'])} #{c['kart']} [{_proje_adi(veri, c['proje'])}] {c['baslik']} → {c['karar']}")
    satirlar.append(f"\nBitti: {len(gruplar.get('bitti', []))} kart")
    return "\n".join(satirlar) + "\n"


def _tek_satir(metin: str, uzunluk: int = 220) -> str:
    metin = " ".join((metin or "").split())
    return metin if len(metin) <= uzunluk else metin[: uzunluk - 1] + "…"


def hafiza_metni(veri: dict) -> str:
    gruplar = _gruplar(veri)
    s = ["# Proje durum panosu (otomatik)", "",
         "> Bu dosya webkonsol Pano'sundan her değişiklikte yeniden üretilir; **elle düzenleme** (ezilir).",
         "> Değiştirmek için webkonsol'daki Pano ya da `pano` komutu (`pano --help`). Kullanıcıya sorulacak karar →",
         "> `pano ekle --durum karar ...`; iş başında `pano ozet`; iş durumu değişince kartı güncelle.",
         f"> Son güncelleme: {datetime.now(TSI).strftime('%d.%m.%Y %H:%M')} TSİ · rev {veri.get('rev', 0)}", ""]
    basliklar = {"karar": "Karar bekleyenler (kullanıcıdan)", "yapiliyor": "Yapılıyor", "sirada": "Sırada",
                 "test": "Test", "beklemede": "Beklemede (başkasında ya da kullanıcı kararıyla bekletilen)"}
    for durum, baslik in basliklar.items():
        kartlar = gruplar.get(durum, [])
        s.append(f"## {baslik} ({len(kartlar)})")
        if not kartlar:
            s.append("- (yok)")
        for k in kartlar:
            satir = f"- **#{k['id']} {_proje_adi(veri, k['proje'])} — {k['baslik']}** ({ONCELIKLER.get(k['oncelik'], '')})"
            if k.get("ozet"):
                satir += f": {_tek_satir(k['ozet'])}"
            if durum == "karar" and k.get("secenekler"):
                satir += f" · seçenekler: {' / '.join(k['secenekler'])}"
            if k.get("karar"):
                satir += f" · karar: {_tek_satir(k['karar'], 160)}"
            if k.get("oturum"):
                satir += f" · oturum `{k['oturum']}`"
            s.append(satir)
        s.append("")
    s.append("## Projeler")
    for p in veri["projeler"]:
        sayim = {d: sum(1 for k in veri["kartlar"] if k["proje"] == p["id"] and k["durum"] == d) for d in SUTUN_ADI}
        s.append(f"- {p['ad']}: " + " · ".join(f"{sayim[d]} {SUTUN_ADI[d].lower()}" for d in SUTUN_ADI))
    s.append("")
    s.append("## Son kararlar")
    if not veri["kararlar"]:
        s.append("- (yok)")
    for c in reversed(veri["kararlar"][-10:]):
        s.append(f"- {tsi(c['zaman'])} · #{c['kart']} {_proje_adi(veri, c['proje'])} — {c['baslik']}: "
                 f"{_tek_satir(c['karar'], 300)} ({c.get('yazan', '')})")
    s.append("")
    bitenler = sorted(gruplar.get("bitti", []), key=lambda k: k.get("guncelleme", ""), reverse=True)[:20]
    s.append(f"## Son tamamlananlar ({len(bitenler)})")
    if not bitenler:
        s.append("- (yok)")
    for k in bitenler:
        s.append(f"- #{k['id']} {_proje_adi(veri, k['proje'])} — {k['baslik']} ({tsi(k.get('guncelleme'), '%d.%m.%Y')})")
    return "\n".join(s) + "\n"


def hafizayi_yaz(veri: dict, y: Yollar | None = None) -> None:
    y = y or yollar()
    if y.hafiza is None:
        return
    try:
        y.hafiza.parent.mkdir(parents=True, exist_ok=True)
        gecici = y.hafiza.with_name(f".{y.hafiza.name}.{os.getpid()}.tmp")
        gecici.write_text(hafiza_metni(veri), encoding="utf-8")
        os.replace(gecici, y.hafiza)
    except OSError as hata:
        print(f"pano: hafıza dosyası yazılamadı: {hata}", file=sys.stderr)


def olaylar(son: int = 30, tur: str | None = None, y: Yollar | None = None) -> list[dict]:
    y = y or yollar()
    try:
        satirlar = y.olay.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    kayitlar = []
    for satir in satirlar:
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        if tur is None or o.get("tur") == tur:
            kayitlar.append(o)
    return kayitlar[-son:]


# ---------------------------------------------------------------- tur sonu denetimi (Claude Code Stop kancası)

DEGISTIREN_ARACLAR = ("Edit", "Write", "NotebookEdit")
# Kabuktan yapılan değişiklik: dosyaya yazma (2>&1 ve /dev/null sayılmaz) ya da bir şeyi değiştiren komut. ssh'ın içindekini de yakalar.
DEGISTIREN_KOMUT = re.compile(
    r"(?:^|\s)>{1,2}\s*(?!&|/dev/null|\s|=)[\w\"'$/.~]"
    r"|\b(?:sed|perl)\s+(?:-\w+\s+)*-\w*i|\b(?:tee|cp|mv|rm|mkdir|install|ln|chmod|chown|rsync|scp|crontab|patch|truncate)\s"
    r"|\bgit\s+(?:-C\s+\S+\s+)?(?:commit|push|merge|rebase|reset|checkout|pull|apply)\b"
    r"|\bsystemctl\s+(?:re)?(?:start|load|stop|enable|disable)|\b(?:apt|apt-get|npm|pnpm|pip3?)\s+(?:install|remove|ci|run|purge)"
    r"|\bdocker\s+(?:compose\s+)?(?:up|down|restart|run|rm|build)|\b(?:INSERT\s+INTO|UPDATE\s+\S+\s+SET|DELETE\s+FROM|ALTER\s+TABLE)\b")
COK_ARAC = 8                                            # dosya aracı kullanmadan da bu kadar çağrı "iş" sayılır


def _degistirdi(a: dict) -> bool:
    if a.get("name") in DEGISTIREN_ARACLAR:
        return True
    komut = str((a.get("input") or {}).get("command") or "") if a.get("name") == "Bash" else ""
    return bool(DEGISTIREN_KOMUT.search(komut)) and not re.match(r"\s*pano\s[^;&|]*$", komut)


def _tur_oku(yol: str, en_cok: int = 16_000_000) -> tuple[str, list[dict]]:
    """Konuşma kaydının sonundan kullanıcının son mesajına kadar: (başlangıç zamanı, araç çağrıları)."""
    with open(yol, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - en_cok))
        satirlar = f.read().decode("utf-8", "replace").splitlines()
    bas, araclar = "", []
    for satir in reversed(satirlar):
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        if o.get("type") not in ("user", "assistant") or o.get("isSidechain"):
            continue
        icerik = (o.get("message") or {}).get("content")
        bloklar = [b for b in icerik if isinstance(b, dict)] if isinstance(icerik, list) else []
        if o["type"] == "assistant":
            araclar += [b for b in bloklar if b.get("type") == "tool_use"]
            bas = o.get("timestamp") or bas
        elif not (o.get("isMeta") or o.get("isCompactSummary") or any(b.get("type") == "tool_result" for b in bloklar)):
            return o.get("timestamp") or bas, araclar
    return bas, araclar


def tur_sonu(girdi: dict, y: Yollar | None = None, hafiza_dizini: Path | None = None) -> str:
    """Claude yanıtı bitirirken eksik kalan Pano/hafıza işi; yoksa boş metin. Bir turda en çok bir kez uyarır."""
    sid = bu_sohbet()
    if not sid or girdi.get("stop_hook_active"):
        return ""
    hafiza_dizini = hafiza_dizini or Path(os.environ.get("WEBKONSOL_HAFIZA") or Path.home() / "hafiza")
    eksik = []
    panosuz = os.environ.get("WEBKONSOL_PANOSUZ") == "1"      # Pano kapalı ya da rutin: yalnız hafıza
    suren = [] if panosuz else [k for k in oku(y)["kartlar"] if k.get("sohbet") == sid and k["durum"] == "yapiliyor"]
    if suren and not girdi.get("background_tasks"):
        eksik.append("Hâlâ \"yapılıyor\" görünen kartlar: " + ", ".join(f"#{k['id']} {k['baslik']}" for k in suren)
                     + ". Her birini gerçek durumuna al: bitti (doğrulandı), test (kullanıcı denemeli), karar (kullanıcıdan "
                     "yanıt gerekiyor, --secenek ile), sirada (sonra yapılacak), beklemede (dış engel). "
                     "Arka planda gerçekten sürüyorsa öyle bırak.")
    bas, araclar = _tur_oku(girdi["transcript_path"])
    if bas and (any(_degistirdi(a) for a in araclar) or len(araclar) >= COK_ARAC):
        an = datetime.fromisoformat(bas.replace("Z", "+00:00")).timestamp()
        if not panosuz and not any(o.get("sohbet") == sid and datetime.fromisoformat(o["zaman"]).timestamp() >= int(an)
                   for o in olaylar(500, y=y)):
            eksik.append("Bu turda iş yapıldı ama Pano'ya işlenmedi: ilgili kartı güncelle, kartı yoksa her ayrı iş için "
                         "`pano ekle` ile aç ve doğru duruma koy (biten: bitti, kullanıcıya sorduğun: karar ve --secenek).")
        yazildi = any(str(hafiza_dizini) in json.dumps(a.get("input") or {}) for a in araclar) and any(
            d.stat().st_mtime >= an for d in hafiza_dizini.glob("*.md") if d.name != "proje-durum-panosu.md")
        if not yazildi:
            eksik.append(f"Bu turda yapılanlar hafızaya yazılmadı: ilgili {hafiza_dizini}/proje-*.md (ya da sunucu) notuna ne "
                         "istendi, ne yapıldı, ne kaldı diye kısaca işle.")
    if not eksik:
        return ""
    return ("Tur sonu denetimi (webkonsol):\n- " + "\n- ".join(eksik) + "\nKüçük de olsa dosya, ayar ya da sunucu "
            "değişikliği iştir ve kartı olur; kullanıcıya sorduğun seçim de ayrı karttır (karar). Yalnız hiçbir şey "
            "değişmediyse (soru yanıtı, inceleme) bir şey yapma. Kullanıcı açıkça istemediği adımı atla, kalanını yap. Yanıtını "
            "tekrarlama; sonunda yalnız tek satır yaz, örneğin \"Pano: #12 bitti, #13 karar bekliyor\" ya da \"Pano: değişiklik yok\".")


# ---------------------------------------------------------------- komut satırı

def _kart_yaz(veri: dict, k: dict) -> str:
    s = [f"#{k['id']} {k['baslik']}",
         f"  proje: {_proje_adi(veri, k['proje'])} · durum: {SUTUN_ADI.get(k['durum'], k['durum'])} · "
         f"öncelik: {ONCELIKLER.get(k['oncelik'], k['oncelik'])}" + (f" · oturum: {k['oturum']}" if k.get("oturum") else ""),
         f"  oluşturma: {tsi(k.get('olusturma'))} · güncelleme: {tsi(k.get('guncelleme'))} · yazan: {k.get('yazan', '')}"]
    if k.get("ozet"):
        s.append(f"  özet: {k['ozet']}")
    if k.get("aciklama"):
        s.append("  açıklama:\n" + "\n".join("    " + x for x in k["aciklama"].splitlines()))
    if k.get("secenekler"):
        s.append("  seçenekler: " + " / ".join(k["secenekler"]))
    if k.get("deneme"):
        s.append("  nasıl denenir:\n" + "\n".join("    " + x for x in k["deneme"].splitlines()))
    if k.get("adres"):
        s.append(f"  adres: {k['adres']}")
    for n in k.get("yorumlar", []):
        s.append(f"  yorum ({tsi(n.get('zaman'))}, {n.get('yazan', '')}{', okundu' if n.get('okundu') else ''}): {n['metin']}")
    if k.get("karar"):
        s.append(f"  karar: {k['karar']}")
    for i, n in enumerate(k.get("notlar", [])):
        s.append(f"  not {i} · {tsi(n['zaman'])} · {n.get('yazan', '')}: {n['metin']}")
    return "\n".join(s)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pano", description="Proje/karar panosu (webkonsol)")
    p.add_argument("--yazan", default=os.environ.get("PANO_YAZAN") or "Claude", help="değişikliği yapan (ör. Claude-2)")
    alt = p.add_subparsers(dest="komut", required=True)
    alt.add_parser("ozet", help="karar → yapılıyor → sırada → test özeti").add_argument("--proje")
    alt.add_parser("kararlar", help="son kararlar").add_argument("--son", type=int, default=10)
    alt.add_parser("bekleyen", help="karar bekleyen kartlar").add_argument("--proje")
    ls = alt.add_parser("liste", help="kartları listele")
    ls.add_argument("--proje")
    ls.add_argument("--durum", choices=list(SUTUN_ADI))
    ls.add_argument("--json", action="store_true")

    def kart_secenekleri(a, yeni: bool):
        a.add_argument("--proje", required=yeni)
        a.add_argument("--baslik", required=yeni)
        a.add_argument("--ozet")
        a.add_argument("--aciklama", help="Ne: / Neden önemli: / Şu anki durum: / Senden beklenen: / Teknik not:")
        a.add_argument("--durum", choices=list(SUTUN_ADI))
        a.add_argument("--oturum", help="screen oturumu (ör. api)")
        a.add_argument("--oncelik", choices=list(ONCELIKLER))
        a.add_argument("--secenek", action="append", help="karar seçeneği (tekrarlanabilir)")
        a.add_argument("--deneme", help="Test kartında kullanıcının izleyeceği 2-3 kısa adım (her satıra bir adım)")
        a.add_argument("--adres", help="denenecek sayfa: https://… ya da webkonsol içinde /sayfa")

    kart_secenekleri(alt.add_parser("ekle", help="yeni kart"), True)
    gu = alt.add_parser("guncelle", help="kartı güncelle (yalnız verilen alanlar)")
    gu.add_argument("id")
    kart_secenekleri(gu, False)
    nt = alt.add_parser("not", help="karta not ekle")
    nt.add_argument("id")
    nt.add_argument("metin")
    alt.add_parser("goster", help="kartı göster").add_argument("id")
    kv = alt.add_parser("kararver", help="karar ver (kart sıraya geçer)")
    kv.add_argument("id")
    kv.add_argument("metin")
    sl = alt.add_parser("sil", help="kartı sil")
    sl.add_argument("id")
    sl.add_argument("--evet", action="store_true", help="silmeyi onayla")
    pr = alt.add_parser("proje", help="proje ekle ya da --id ile yeniden adlandır")
    pr.add_argument("ad")
    pr.add_argument("--id")
    pr.add_argument("--renk", choices=RENKLER)
    pr.add_argument("--simge", help="en çok 2 karakter; boş verilirse addan üretilir")
    alt.add_parser("sohbet", help="bu sohbetin kartları (yalnız webkonsol sohbetinde)")
    alt.add_parser("tur-sonu", help="Claude Code Stop kancası (webkonsol kullanır)")
    alt.add_parser("projeler", help="projeleri listele")
    alt.add_parser("hafiza", help="hafıza dosyasını yeniden üret")
    ol = alt.add_parser("olaylar", help="değişiklik günlüğü")
    ol.add_argument("--son", type=int, default=20)
    ol.add_argument("--tur", choices=["ekle", "durum", "guncelle", "not", "not-sil", "karar", "sil", "proje"])
    a = p.parse_args(argv)

    if a.komut == "tur-sonu":
        try:
            uyari = tur_sonu(json.load(sys.stdin))
        except Exception as hata:                       # denetim bozulsa da sohbet takılmasın
            print(f"pano tur-sonu: {hata!r}", file=sys.stderr)
            return 0
        if uyari:
            print(json.dumps({"decision": "block", "reason": uyari}, ensure_ascii=False))
        return 0
    try:
        veri = oku()
        if a.komut == "sohbet":
            for k in sohbet_kartlari(veri, bu_sohbet()) if bu_sohbet() else []:
                print(f"#{k['id']} [{_proje_adi(veri, k['proje'])}] {SUTUN_ADI[k['durum']]} · {k['baslik']}")
        elif a.komut == "ozet":
            print(ozet_metni(veri, proje_bul(veri, a.proje) if a.proje else None), end="")
        elif a.komut == "kararlar":
            for c in reversed(veri["kararlar"][-a.son:]):
                print(f"{tsi(c['zaman'])} #{c['kart']} [{_proje_adi(veri, c['proje'])}] {c['baslik']} → {c['karar']} ({c.get('yazan', '')})")
        elif a.komut in ("bekleyen", "liste"):
            proje = proje_bul(veri, a.proje) if a.proje else None
            durum = "karar" if a.komut == "bekleyen" else a.durum
            kartlar = _sirali([k for k in veri["kartlar"] if (not proje or k["proje"] == proje)
                               and (not durum or k["durum"] == durum)])
            if getattr(a, "json", False):
                print(json.dumps(kartlar, ensure_ascii=False, indent=1))
            else:
                for k in kartlar:
                    print(f"#{k['id']} [{_proje_adi(veri, k['proje'])}] {SUTUN_ADI[k['durum']]} · "
                          f"{ONCELIKLER.get(k['oncelik'], '')} · {k['baslik']}")
                if not kartlar:
                    print("(kart yok)")
        elif a.komut in ("ekle", "guncelle"):
            alanlar = {"proje": a.proje, "baslik": a.baslik, "ozet": a.ozet, "aciklama": a.aciklama,
                       "durum": a.durum, "oturum": a.oturum, "oncelik": a.oncelik, "secenekler": a.secenek,
                       "deneme": a.deneme, "adres": a.adres}
            if a.komut == "ekle":
                veri, kart = kart_ekle(alanlar, a.yazan)
                print(f"eklendi: #{kart['id']} {kart['baslik']}")
            else:
                veri, kart = kart_guncelle(a.id, alanlar, a.yazan)
                print(f"güncellendi: #{kart['id']} {kart['baslik']}")
        elif a.komut == "not":
            not_ekle(a.id, a.metin, a.yazan)
            print("not eklendi")
        elif a.komut == "goster":
            print(_kart_yaz(veri, _kart(veri, a.id)))
        elif a.komut == "kararver":
            veri, kart = karar_ver(a.id, a.metin, a.yazan)
            print(f"karar yazıldı, #{kart['id']} sıraya geçti")
        elif a.komut == "sil":
            if not a.evet:
                raise PanoHatasi("silmek için --evet ekle")
            veri, kart = kart_sil(a.id, a.yazan)
            print(f"silindi: #{kart['id']} {kart['baslik']}")
        elif a.komut == "proje":
            veri, p = proje_ekle(a.ad, a.yazan, a.id, renk=a.renk, simge=a.simge)
            print(f"proje: {p['id']} = {p['ad']}")
        elif a.komut == "projeler":
            for p in veri["projeler"]:
                print(f"{p['id']}\t{p['ad']}\t{sum(1 for k in veri['kartlar'] if k['proje'] == p['id'])} kart")
        elif a.komut == "hafiza":
            hafizayi_yaz(veri)
            print(f"yazıldı: {yollar().hafiza}")
        elif a.komut == "olaylar":
            for o in olaylar(a.son, a.tur):
                kart = f" #{o['kart']}" if o.get("kart") else ""
                print(f"{tsi(o['zaman'])} {o['tur']}{kart} [{o.get('proje', '')}] {o.get('baslik', '')} "
                      f"{('· ' + o['metin']) if o.get('metin') else ''} ({o.get('yazan', '')})")
    except PanoHatasi as hata:
        print(f"pano: {hata}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
