"""Sohbete eklenen belgelerin denetimi (webkonsol).

Uzantıya güvenilmez, içerik türüyle uyuşmalı. Makro, çalıştırılabilir içerik ve aşırı açılan arşiv reddedilir. Dosya
600 izniyle saklanır, sunucuda çalıştırılmaz; web'e yalnız indirme olarak verilir (tarayıcıda açılmaz)."""
from __future__ import annotations

import gzip
import io
import re
import tarfile
import zipfile

BOYUT = 20_000_000
ACILMIS_BOYUT = 300_000_000
OFFICE = {"docx": "word/", "xlsx": "xl/", "pptx": "ppt/"}
ODF = {"odt": b"application/vnd.oasis.opendocument.text", "ods": b"application/vnd.oasis.opendocument.spreadsheet",
       "odp": b"application/vnd.oasis.opendocument.presentation"}
ESKI_OFFICE = ("doc", "xls", "ppt")
METIN = ("txt", "md", "csv", "tsv", "json", "xml", "yaml", "yml", "log", "sql", "ini", "srt")
ARSIV = ("zip", "tar", "tgz", "gz")
UZANTILAR = ("pdf", "rtf", *OFFICE, *ODF, *ESKI_OFFICE, *METIN, *ARSIV)
AD = re.compile(r"[0-9a-f]{16}-[\w ()-][\w .()-]{0,79}\.(?:%s)" % "|".join(UZANTILAR))


class DosyaHatasi(ValueError):
    pass


def temiz_ad(ad: str) -> tuple[str, str]:
    """(uzantısız temiz ad, uzantı). Yol, denetim karakteri ve yön değiştiren karakterler atılır."""
    ad = re.sub(r"[^\w .()-]+", "_", re.split(r"[/\\]", ad or "")[-1])
    govde, _, uzanti = ad.rpartition(".")
    uzanti = uzanti.lower()
    if uzanti not in UZANTILAR:
        raise DosyaHatasi("Bu dosya türü eklenemez. Eklenebilenler: PDF, Word, Excel, PowerPoint, OpenDocument, RTF ve "
                          "metin dosyaları (txt, md, csv, json, xml, yaml, log, sql).")
    return re.sub(r"\s+", " ", govde).strip(" .")[:80].strip(" .") or "dosya", uzanti


def _arsiv(veri: bytes) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(io.BytesIO(veri))
        bilgiler = z.infolist()
    except (zipfile.BadZipFile, ValueError, OSError, NotImplementedError):
        raise DosyaHatasi("Dosya bozuk ya da uzantısıyla uyuşmuyor.") from None
    if len(bilgiler) > 10_000 or sum(b.file_size for b in bilgiler) > ACILMIS_BOYUT:
        raise DosyaHatasi("Dosyanın açılmış hâli çok büyük.")
    if any(_guvensiz_yol(b.filename) for b in bilgiler):
        raise DosyaHatasi("Dosyanın içinde güvensiz yollar var.")
    return z


def _guvensiz_yol(ad: str) -> bool:
    return ad.startswith(("/", "\\")) or ".." in re.split(r"[/\\]", ad)


def _tar(veri: bytes, kip: str) -> None:
    try:
        with tarfile.open(fileobj=io.BytesIO(veri), mode=kip) as t:
            uyeler, toplam = [], 0
            for u in t:                                        # tek tek: açılmış boyut sınırı aşılınca durur
                uyeler.append(u)
                toplam += u.size
                if len(uyeler) > 10_000 or toplam > ACILMIS_BOYUT:
                    raise DosyaHatasi("Arşivin açılmış hâli çok büyük.")
    except (tarfile.TarError, OSError, EOFError, ValueError) as h:
        if isinstance(h, DosyaHatasi):
            raise
        raise DosyaHatasi("Dosya bozuk ya da uzantısıyla uyuşmuyor.") from None
    if not uyeler:
        raise DosyaHatasi("Arşiv boş.")
    if any(_guvensiz_yol(u.name) or not (u.isfile() or u.isdir()) for u in uyeler):
        raise DosyaHatasi("Arşivde güvensiz yol ya da bağlantı var.")


def _gz(veri: bytes) -> None:
    """Tek dosyalık .gz: açılmış boyut sınırını aşmadan sonuna kadar okunabilmeli."""
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(veri)) as g:
            toplam = 0
            while parca := g.read(1 << 20):
                toplam += len(parca)
                if toplam > ACILMIS_BOYUT:
                    raise DosyaHatasi("Dosyanın açılmış hâli çok büyük.")
    except (OSError, EOFError, gzip.BadGzipFile):
        raise DosyaHatasi("Dosya bozuk ya da uzantısıyla uyuşmuyor.") from None


def denetle(ad: str, veri: bytes) -> tuple[str, str]:
    """Uygunsa (temiz ad, uzantı); değilse DosyaHatasi."""
    govde, uzanti = temiz_ad(ad)
    if not veri:
        raise DosyaHatasi("Dosya boş.")
    if len(veri) > BOYUT:
        raise DosyaHatasi("Dosya çok büyük (en çok 20 MB).")
    uyusmuyor = DosyaHatasi(f"Dosyanın içeriği .{uzanti} türüyle uyuşmuyor.")
    if uzanti == "pdf":
        if b"%PDF-" not in veri[:1024]:
            raise uyusmuyor
    elif uzanti == "rtf":
        if not veri.startswith(b"{\\rtf"):
            raise uyusmuyor
    elif uzanti in ESKI_OFFICE:
        if not veri.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
            raise uyusmuyor
        if "_VBA_PROJECT".encode("utf-16-le") in veri:
            raise DosyaHatasi("Makro içeren Office dosyası eklenemez.")
    elif uzanti in OFFICE:
        if veri.startswith(b"\xd0\xcf\x11\xe0"):
            raise DosyaHatasi("Parolalı Office dosyası okunamaz; parolasını kaldırıp ekle.")
        adlar = _arsiv(veri).namelist()
        if "[Content_Types].xml" not in adlar or not any(a.startswith(OFFICE[uzanti]) for a in adlar):
            raise uyusmuyor
        if any(a.lower().endswith("vbaproject.bin") for a in adlar):
            raise DosyaHatasi("Makro içeren Office dosyası eklenemez.")
    elif uzanti in ODF:
        z = _arsiv(veri)
        if "mimetype" not in z.namelist() or z.getinfo("mimetype").file_size > 200 or not z.read("mimetype").startswith(ODF[uzanti]):
            raise uyusmuyor
        if any(a.startswith(("Basic/", "Scripts/")) for a in z.namelist()):
            raise DosyaHatasi("Makro içeren belge eklenemez.")
    elif uzanti == "zip":
        if not veri.startswith(b"PK"):
            raise uyusmuyor
        bilgiler = _arsiv(veri).infolist()
        if not bilgiler:
            raise DosyaHatasi("Arşiv boş.")
        if any(b.flag_bits & 1 for b in bilgiler):
            raise DosyaHatasi("Parolalı arşiv açılamaz; parolasız olarak ekle.")
        if any((b.external_attr >> 16) & 0o170000 == 0o120000 for b in bilgiler):
            raise DosyaHatasi("Arşivde güvensiz yol ya da bağlantı var.")
    elif uzanti == "tar":
        if veri[257:262] != b"ustar":
            raise uyusmuyor
        _tar(veri, "r:")
    elif uzanti in ("tgz", "gz"):
        if not veri.startswith(b"\x1f\x8b"):
            raise uyusmuyor
        if uzanti == "tgz" or govde.lower().endswith(".tar"):
            _tar(veri, "r:gz")
        else:
            _gz(veri)
    elif veri[:2] not in (b"\xff\xfe", b"\xfe\xff") and b"\0" in veri:
        raise uyusmuyor
    return govde, uzanti
