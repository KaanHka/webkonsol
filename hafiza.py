"""Hafıza paneli: ajanın kalıcı notlarını (WEBKONSOL_HAFIZA, varsayılan ~/hafiza) arayüzden okuma ve düzenleme.

Yalnız yönetici. Yalnız dizinin hemen altındaki düz .md dosyaları (alt dizin, sembolik bağ, gizli dosya yok).
Sır gibi görünen satır gösterilmez (maskelenir) ve kayda izin verilmez; hafızaya sır yazılmaz kuralının arayüzdeki karşılığı.
Otomatik üretilen dosyalar (Pano özeti) salt okunur. Her kayıttan önce eski hâl yedeklenir, dosya başına son YEDEK_SAYISI.
Eşzamanlı düzenleme: istemci okuduğu sürümü (içerik özeti) geri yollar; dosya o arada değiştiyse kayıt reddedilir.
"""
from __future__ import annotations

import hashlib
import os
import re
import time
from pathlib import Path

DIZIN = Path(os.environ.get("WEBKONSOL_HAFIZA") or Path.home() / "hafiza")
SALT_OKUNUR = {"proje-durum-panosu.md": "Pano'dan otomatik üretilir; değiştirmek için Pano'yu kullan."}
AZAMI_BOYUT = 512 * 1024
YEDEK_SAYISI = 20
_AD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.md$")

# Sır gibi görünenler: bilinen anahtar biçimleri, özel anahtar bloğu, "şifre/token = değer" atamaları
_SIR = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|github_pat)_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bxox[abpr]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"),
    re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}"),                      # Telegram bot anahtarı
    re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}"),   # JWT
    re.compile(r"(?i)\b(?:password|passwd|parola|şifre|sifre|secret|api[_-]?key|token)\s*[:=]\s*"
               r"[`'\"]?(?=[A-Za-z0-9_+/=!@#%^&*-]*\d)[A-Za-z0-9_+/=!@#%^&*-]{10,}(?![A-Za-z0-9_.])"),
]


class HafizaHatasi(Exception):
    pass


class Cakisma(HafizaHatasi):
    """Not, istemci okuduktan sonra değişti."""


def surum(metin: str) -> str:
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()[:16]


def sir_satirlari(metin: str) -> list[int]:
    """Sır gibi görünen satırların numaraları (1'den)."""
    return [i for i, satir in enumerate(metin.splitlines(), 1) if any(d.search(satir) for d in _SIR)]


def maskele(metin: str) -> str:
    satirlar = metin.splitlines(keepends=True)
    for i in sir_satirlari(metin):
        son = "\n" if satirlar[i - 1].endswith("\n") else ""
        satirlar[i - 1] = "[webkonsol: bu satır sır gibi göründüğü için gösterilmiyor]" + son
    return "".join(satirlar)


def _yol(ad: str, dizin: Path | None = None) -> Path:
    dizin = dizin or DIZIN
    if not isinstance(ad, str) or not _AD.match(ad):
        raise HafizaHatasi("Geçersiz not adı.")
    yol = dizin / ad
    if yol.is_symlink() or (yol.exists() and not yol.is_file()):
        raise HafizaHatasi("Bu not açılamaz.")
    return yol


def _baslik(metin: str) -> str:
    for satir in metin.splitlines()[:15]:
        if satir.startswith("# "):
            return satir[2:].strip()[:120]
    return ""


def liste(dizin: Path | None = None) -> list[dict]:
    dizin = dizin or DIZIN
    sonuc = []
    if not dizin.is_dir():
        return sonuc
    for yol in sorted(dizin.iterdir(), key=lambda p: p.name.lower()):
        if not _AD.match(yol.name) or yol.is_symlink() or not yol.is_file():
            continue
        st = yol.stat()
        try:
            bas = yol.read_text("utf-8", errors="replace")[:4000] if st.st_size <= AZAMI_BOYUT else ""
        except OSError:
            continue
        sonuc.append({"ad": yol.name, "baslik": _baslik(bas), "boyut": st.st_size, "degisme": int(st.st_mtime),
                      "salt_okunur": yol.name in SALT_OKUNUR})
    return sonuc


def oku(ad: str, dizin: Path | None = None) -> dict:
    yol = _yol(ad, dizin)
    if not yol.exists():
        raise HafizaHatasi("Not bulunamadı.")
    if yol.stat().st_size > AZAMI_BOYUT:
        raise HafizaHatasi("Not panelde açılamayacak kadar büyük.")
    metin = yol.read_text("utf-8", errors="replace")
    sir = sir_satirlari(metin)
    return {"ad": ad, "metin": maskele(metin), "surum": surum(metin), "degisme": int(yol.stat().st_mtime),
            "sir_satiri": len(sir), "salt_okunur": ad in SALT_OKUNUR or bool(sir),
            "neden": SALT_OKUNUR.get(ad) or ("Notta sır gibi görünen satır var; panelden düzenlenemez." if sir else "")}


def yaz(ad: str, metin: str, eski_surum: str | None, yedek_dizini: Path, dizin: Path | None = None) -> dict:
    """eski_surum None: yeni not (dosya varsa hata). Dönen: oku() sonucu."""
    yol = _yol(ad, dizin)
    if ad in SALT_OKUNUR:
        raise HafizaHatasi(SALT_OKUNUR[ad])
    if not isinstance(metin, str):
        raise HafizaHatasi("Metin gerekli.")
    metin = metin.replace("\r\n", "\n")
    if len(metin.encode("utf-8")) > AZAMI_BOYUT:
        raise HafizaHatasi("Not çok büyük (en çok 512 KB).")
    if "[webkonsol: bu satır sır gibi" in metin:
        raise HafizaHatasi("Maskelenmiş satır kaydedilemez.")
    if sir_satirlari(metin):
        raise HafizaHatasi(f"Sır gibi görünen satır var (satır {', '.join(map(str, sir_satirlari(metin)[:5]))}). "
                           "Hafızaya sır yazılmaz; sırları ayrı, erişimi kısıtlı bir yerde tut.")
    if eski_surum is None:
        if yol.exists():
            raise HafizaHatasi("Bu adla bir not zaten var.")
        mod = 0o644
    else:
        if not yol.exists():
            raise HafizaHatasi("Not bulunamadı (silinmiş olabilir).")
        simdiki = yol.read_text("utf-8", errors="replace")
        if surum(simdiki) != eski_surum:
            raise Cakisma("Not sen düzenlerken değişti (ajan yazmış olabilir). Yeniden yükleyip tekrar dene.")
        if sir_satirlari(simdiki):
            raise HafizaHatasi("Notta sır gibi görünen satır var; panelden düzenlenemez.")
        if simdiki == metin:
            return oku(ad, dizin)
        mod = yol.stat().st_mode & 0o777
        _yedekle(yol, simdiki, yedek_dizini)
    gecici = yol.with_name(f".{ad}.{os.getpid()}.yeni")
    with open(gecici, "w", encoding="utf-8") as f:
        f.write(metin)
    os.chmod(gecici, mod)
    os.replace(gecici, yol)
    return oku(ad, dizin)


def _yedekle(yol: Path, metin: str, yedek_dizini: Path) -> None:
    yedek_dizini.mkdir(parents=True, exist_ok=True, mode=0o700)
    (yedek_dizini / f"{yol.name}.{time.strftime('%Y%m%d-%H%M%S')}").write_text(metin, "utf-8")
    eskiler = sorted(yedek_dizini.glob(f"{yol.name}.*"))
    for fazla in eskiler[:-YEDEK_SAYISI]:
        fazla.unlink(missing_ok=True)


# ---------------------------------------------------------------- beceriler (Claude Code skills)

BECERI_DIZINI = Path(os.environ.get("WEBKONSOL_BECERI") or str(Path.home() / ".claude" / "skills"))
_BECERI_AD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _on_bilgi(metin: str) -> dict:
    """SKILL.md başındaki --- ... --- bloğundan name ve description."""
    bilgi = {}
    if metin.startswith("---"):
        for satir in metin.split("\n")[1:40]:
            if satir.strip() == "---":
                break
            k, _, v = satir.partition(":")
            if k.strip() in ("name", "description") and v.strip():
                bilgi[k.strip()] = v.strip().strip("\"'")[:300]
    return bilgi


def _beceri_yolu(ad: str, dizin: Path | None = None) -> Path:
    dizin = dizin or BECERI_DIZINI
    if not isinstance(ad, str) or not _BECERI_AD.match(ad):
        raise HafizaHatasi("Geçersiz beceri adı.")
    yol = dizin / ad
    if yol.is_symlink() or not yol.is_dir() or (yol / "SKILL.md").is_symlink() or not (yol / "SKILL.md").is_file():
        raise HafizaHatasi("Beceri bulunamadı.")
    return yol


def beceri_liste(dizin: Path | None = None) -> list[dict]:
    dizin = dizin or BECERI_DIZINI
    sonuc = []
    if not dizin.is_dir():
        return sonuc
    for yol in sorted(dizin.iterdir(), key=lambda p: p.name.lower()):
        try:
            _beceri_yolu(yol.name, dizin)
            dosya = yol / "SKILL.md"
            bilgi = _on_bilgi(dosya.read_text("utf-8", errors="replace")[:6000])
            sonuc.append({"ad": yol.name, "aciklama": bilgi.get("description", ""), "degisme": int(dosya.stat().st_mtime)})
        except (HafizaHatasi, OSError):
            continue
    return sonuc


def beceri_oku(ad: str, dizin: Path | None = None) -> dict:
    yol = _beceri_yolu(ad, dizin)
    dosya = yol / "SKILL.md"
    if dosya.stat().st_size > AZAMI_BOYUT:
        raise HafizaHatasi("Beceri panelde açılamayacak kadar büyük.")
    metin = dosya.read_text("utf-8", errors="replace")
    ekler = sorted(str(p.relative_to(yol)) for p in yol.rglob("*") if p.is_file() and p.name != "SKILL.md")[:50]
    return {"ad": ad, "metin": maskele(metin), "degisme": int(dosya.stat().st_mtime), "ekler": ekler,
            "aciklama": _on_bilgi(metin).get("description", "")}


def beceri_sil(ad: str, yedek_dizini: Path, dizin: Path | None = None) -> None:
    """Beceri klasörünü yedeğe taşır (silmez); geri getirmek için klasörü geri taşımak yeter."""
    import shutil
    yol = _beceri_yolu(ad, dizin)
    yedek_dizini.mkdir(parents=True, exist_ok=True, mode=0o700)
    shutil.move(str(yol), str(yedek_dizini / f"{ad}.{time.strftime('%Y%m%d-%H%M%S')}"))
