"""Zamanlanmış işler (rutinler): belirlenen gün ve saatte Claude'a giden görevler.

Kayıt VERI/rutinler.json. Her çalıştırma yeni bir sohbet açar ("⏰ ad · tarih"); sonuç telefona bildirim olarak da gelir.
Saat Türkiye saatidir. Sunucu kapalıyken kaçırılan çalıştırma sonradan yapılmaz (birikip birden başlamasın).
Rutinleri yalnız yönetici tanımlar; Claude kendiliğinden rutin açmaz.
"""
from __future__ import annotations

import re
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import guvenlik as g

SAAT_DILIMI = ZoneInfo("Europe/Istanbul")
SAAT = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
GUNLER = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")
EN_COK = 30
_kilit = threading.Lock()


class RutinHatasi(Exception):
    pass


SORUN_YOK = "SORUN YOK"


def simdi() -> datetime:
    return datetime.now(SAAT_DILIMI)


def oku(yol: Path) -> dict:
    veri = g.json_oku(yol, {})
    veri.setdefault("rutinler", [])
    veri.setdefault("sonraki", max([r["id"] for r in veri["rutinler"]] + [0]) + 1)
    return veri


def _metin(deger, ad: str, sinir: int) -> str:
    deger = str(deger or "").strip()
    if not deger:
        raise RutinHatasi(f"{ad} boş olamaz.")
    if len(deger) > sinir:
        raise RutinHatasi(f"{ad} en çok {sinir} karakter.")
    return deger


def kaydet(yol: Path, alanlar: dict) -> dict:
    """Yeni rutin (id yoksa) ya da güncelleme. Dönen: kaydedilen rutin."""
    r = {"ad": " ".join(_metin(alanlar.get("ad"), "Ad", 80).split()),
         "metin": _metin(alanlar.get("metin"), "Görev", 8000),
         "saat": str(alanlar.get("saat") or "").strip(),
         "dizin": str(alanlar.get("dizin") or "").strip() or "/root",
         "acik": alanlar.get("acik") is not False,
         "sessiz": alanlar.get("sessiz") is True}   # yalnız sorun bulursa bildirim gider
    if not SAAT.fullmatch(r["saat"]):
        raise RutinHatasi("Saat SS:DD biçiminde olmalı (ör. 09:00).")
    gunler = alanlar.get("gunler")
    if not isinstance(gunler, list) or not gunler or not all(isinstance(x, int) and 0 <= x <= 6 for x in gunler):
        raise RutinHatasi("En az bir gün seç.")
    r["gunler"] = sorted(set(gunler))
    dizin = Path(r["dizin"])
    if not dizin.is_absolute() or not dizin.is_dir():
        raise RutinHatasi(f"Dizin yok: {dizin}")
    with _kilit:
        veri = oku(yol)
        kimlik = alanlar.get("id")
        if kimlik is None:
            if len(veri["rutinler"]) >= EN_COK:
                raise RutinHatasi(f"En çok {EN_COK} rutin olabilir.")
            r.update(id=veri["sonraki"], olusturma=simdi().isoformat(timespec="seconds"))
            veri["sonraki"] += 1
            veri["rutinler"].append(r)
        else:
            eski = bul(veri, kimlik)
            eski.update(r)
            r = eski
        g.json_yaz(yol, veri)
    return r


def bul(veri: dict, kimlik) -> dict:
    try:
        return next(r for r in veri["rutinler"] if r["id"] == int(kimlik))
    except (StopIteration, TypeError, ValueError):
        raise RutinHatasi("Böyle bir rutin yok.") from None


def sil(yol: Path, kimlik) -> None:
    with _kilit:
        veri = oku(yol)
        veri["rutinler"].remove(bul(veri, kimlik))
        g.json_yaz(yol, veri)


def isaretle(yol: Path, kimlik: int, anahtar: str, sid: str | None, hata: str = "") -> None:
    with _kilit:
        veri = oku(yol)
        try:
            r = bul(veri, kimlik)
        except RutinHatasi:
            return
        r.update(son=anahtar, son_zaman=simdi().isoformat(timespec="seconds"), son_sohbet=sid, son_hata=hata)
        g.json_yaz(yol, veri)


def anahtar(an: datetime) -> str:
    return an.strftime("%Y-%m-%d %H:%M")


def zamani_gelenler(veri: dict, an: datetime) -> list[dict]:
    """Bu dakikada çalışacak, bu dakika için henüz çalışmamış açık rutinler."""
    saat, gun, k = an.strftime("%H:%M"), an.weekday(), anahtar(an)
    return [r for r in veri["rutinler"] if r.get("acik") and r["saat"] == saat and gun in r["gunler"]
            and r.get("son") != k]


def gorev_metni(r: dict) -> str:
    return (f"[Zamanlanmış iş: {r['ad']}]\nBu mesajı webkonsol'daki bir rutin gönderdi; kullanıcı şu an başında "
            "olmayabilir. İşi yap, sonunda kısa bir özet yaz (ilk satırları telefona bildirim olarak gider). Pano kartı açma. Riskli ya da "
            "geri alınamaz bir adım gerekiyorsa yapma, özetinde kullanıcıya sor.\n\n"
            + (f"Kullanıcı yalnız sorun olunca haber almak istiyor: bildirilecek bir sorun yoksa son yanıtının ilk satırı "
               f"tam olarak \"{SORUN_YOK}\" olsun, ardından tek cümlelik özet yaz.\n\n" if r.get("sessiz") else "")
            + r["metin"])


def gun_metni(gunler: list[int]) -> str:
    if len(gunler) == 7:
        return "Her gün"
    if gunler == [0, 1, 2, 3, 4]:
        return "Hafta içi"
    if gunler == [5, 6]:
        return "Hafta sonu"
    return ", ".join(GUNLER[i] for i in gunler)
