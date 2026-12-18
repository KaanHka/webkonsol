#!/usr/bin/env python3
"""Turu geri al: Claude'un dosya düzenleme araçları (Edit, MultiEdit, Write, NotebookEdit) çalışmadan hemen önce
dosyanın eski hâli yedeklenir (PreToolUse kancası). Tur bitince yedekler o tura bağlanır; "Bu turu geri al" dosyaları
eski hâline döndürür, tur içinde yeni açılan dosyaları siler.

Dizin düzeni (sohbet başına, 700):
    <yedek>/bekleyen/        süren turun yedekleri (kanca kaydeder)
    <yedek>/<tur>/           biten tur: liste.json + 0.yedek, 1.yedek, ...
liste.json: {"dosyalar": {yol: {"vardi", "kopya", "mod", "buyuk", "sonra"}}, "zaman", "geri_alindi"}

Sınırlar: komutla (Bash) yapılan değişiklikler yedeklenmez; 5 MB'tan büyük dosya geri alınamaz; turdan sonra
başka bir yolla değişmiş dosyaya dokunulmaz (çakışma olarak bildirilir).
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import time
from pathlib import Path

ORTAM = "WEBKONSOL_YEDEK"
EN_BUYUK = 5 * 1024 * 1024
TUR_SAKLA = 30                                    # sohbet başına saklanan son tur yedeği
TUR_ADI = re.compile(r"[0-9a-f]{12}")
ARACLAR = ("Edit", "MultiEdit", "Write", "NotebookEdit")


class YedekHatasi(Exception):
    pass


def _atla(yol: str) -> bool:
    """Claude'un plan dosyaları değişiklik sayılmaz."""
    return "/.claude/plans/" in yol


def _ozet(yol: Path) -> str | None:
    try:
        if not yol.is_file() or yol.is_symlink():
            return None if not yol.exists() else "?"
        h = hashlib.sha256()
        with open(yol, "rb") as f:
            for parca in iter(lambda: f.read(1 << 16), b""):
                h.update(parca)
        return h.hexdigest()
    except OSError:
        return "?"


def _liste_oku(d: Path) -> dict:
    try:
        return json.loads((d / "liste.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"dosyalar": {}}


def _liste_yaz(d: Path, veri: dict) -> None:
    gecici = d / f".liste.{secrets.token_hex(4)}"
    gecici.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
    os.replace(gecici, d / "liste.json")


# ---------------------------------------------------------------- kanca (Claude sürecinin içinde çalışır)

def yedekle(kok: Path, yol_metni: str) -> None:
    """Dosyanın bu turdaki ilk değişiminden önceki hâlini saklar (aynı turda ikinci kez yedeklemez)."""
    if not yol_metni or not os.path.isabs(yol_metni) or _atla(yol_metni):
        return
    yol = Path(os.path.normpath(yol_metni))
    d = kok / "bekleyen"
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(kok / ".kilit", "w") as kilit:
        fcntl.flock(kilit, fcntl.LOCK_EX)
        liste = _liste_oku(d)
        dosyalar = liste.setdefault("dosyalar", {})
        if str(yol) in dosyalar:
            return
        kayit: dict = {"vardi": yol.exists() or yol.is_symlink(), "kopya": None}
        if kayit["vardi"]:
            if yol.is_file() and not yol.is_symlink() and yol.stat().st_size <= EN_BUYUK:
                ad = f"{len(dosyalar)}.yedek"
                shutil.copyfile(yol, d / ad)
                kayit.update(kopya=ad, mod=yol.stat().st_mode & 0o7777)
            else:
                kayit["buyuk"] = True                  # büyük, bağ ya da düzenli dosya değil: geri alınamaz
        dosyalar[str(yol)] = kayit
        liste.setdefault("zaman", time.time())
        _liste_yaz(d, liste)


def kanca() -> int:
    """PreToolUse: stdin'deki araç girdisinden dosya yolunu alır. Hiçbir durumda aracı engellemez."""
    kok = os.environ.get(ORTAM)
    if not kok:
        return 0
    try:
        o = json.load(sys.stdin)
        if o.get("tool_name") in ARACLAR:
            girdi = o.get("tool_input") or {}
            yedekle(Path(kok), str(girdi.get("file_path") or girdi.get("notebook_path") or ""))
    except Exception as h:  # yedek alınamadı: araç yine çalışsın
        print(f"webkonsol yedek: {h!r}", file=sys.stderr)
    return 0


# ---------------------------------------------------------------- yönetici tarafı (giris.py süreci)

def turu_kapat(kok: Path) -> str | None:
    """Süren turun yedeklerini yeni bir tura taşır, dosyaların tur sonundaki hâlinin özetini kaydeder. Dönen: tur adı."""
    d = kok / "bekleyen"
    if not d.is_dir():
        return None
    with open(kok / ".kilit", "w") as kilit:
        fcntl.flock(kilit, fcntl.LOCK_EX)
        liste = _liste_oku(d)
        if not liste.get("dosyalar"):
            shutil.rmtree(d, ignore_errors=True)
            return None
        for yol, k in liste["dosyalar"].items():
            k["sonra"] = _ozet(Path(yol))
        _liste_yaz(d, liste)
        tur = secrets.token_hex(6)
        os.replace(d, kok / tur)
    eski = sorted((p for p in kok.iterdir() if p.is_dir() and TUR_ADI.fullmatch(p.name)),
                  key=lambda p: p.stat().st_mtime, reverse=True)[TUR_SAKLA:]
    for p in eski:
        shutil.rmtree(p, ignore_errors=True)
    return tur


def var_mi(kok: Path, tur: str) -> bool:
    return bool(TUR_ADI.fullmatch(tur or "")) and (kok / tur / "liste.json").is_file()


def geri_al(kok: Path, tur: str) -> dict:
    """Turdaki dosyaları eski hâline döndürür. Dönen: {"geri": [...], "silinen": [...], "atlanan": [{yol, neden}]}."""
    if not TUR_ADI.fullmatch(tur or ""):
        raise YedekHatasi("Geçersiz tur.")
    d = kok / tur
    liste = _liste_oku(d)
    if not d.is_dir() or not liste.get("dosyalar"):
        raise YedekHatasi("Bu turun yedeği artık yok.")
    if liste.get("geri_alindi"):
        raise YedekHatasi("Bu tur zaten geri alındı.")
    sonuc: dict = {"geri": [], "silinen": [], "atlanan": []}
    for yol_metni, k in liste["dosyalar"].items():
        yol = Path(yol_metni)
        if k.get("buyuk"):
            sonuc["atlanan"].append({"yol": yol_metni, "neden": "dosya çok büyük ya da düzenli dosya değil, yedeklenmemişti"})
            continue
        if _ozet(yol) != k.get("sonra"):
            sonuc["atlanan"].append({"yol": yol_metni, "neden": "turdan sonra yeniden değişmiş"})
            continue
        try:
            if k.get("vardi"):
                if yol.is_symlink() or (yol.exists() and not yol.is_file()):
                    raise OSError("düzenli dosya değil")
                yol.parent.mkdir(parents=True, exist_ok=True)
                gecici = yol.with_name(f".{yol.name}.webkonsol-{secrets.token_hex(3)}")
                shutil.copyfile(d / k["kopya"], gecici)
                os.chmod(gecici, k.get("mod", 0o644))
                if yol.exists():
                    st = yol.stat()
                    os.chown(gecici, st.st_uid, st.st_gid)
                os.replace(gecici, yol)
                sonuc["geri"].append(yol_metni)
            elif yol.exists() and not yol.is_symlink() and yol.is_file():
                yol.unlink()
                sonuc["silinen"].append(yol_metni)
        except OSError as h:
            sonuc["atlanan"].append({"yol": yol_metni, "neden": f"yazılamadı ({h.strerror or h})"})
    liste["geri_alindi"] = time.time()
    _liste_yaz(d, liste)
    return sonuc


if __name__ == "__main__":
    sys.exit(kanca() if sys.argv[1:] == ["kanca"] else 2)
