"""Screen oturumları: listeleme, oluşturma, kapatma (webkonsol).

Ad kuralı screen-baglan ile aynı: [A-Za-z0-9._-]{1,64}. Kapatma (`screen -X quit`) oturumdaki bütün
pencereleri ve süreçleri sonlandırır; arayüz ikinci tıkla onay ister.
"""
from __future__ import annotations

import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

OTURUM_ADI = re.compile(r"[A-Za-z0-9._-]{1,64}")
CLAUDE = os.environ.get("WEBKONSOL_CLAUDE", "/usr/local/bin/claude")
VARSAYILAN_DIZIN = "/root"
SCREEN_SATIRI = re.compile(
    r"^\t(\d+)\.(\S+)\t(?:\(([^)\t]*)\)\t)?\((Attached|Detached|Multi, attached|Multi, detached)\)", re.M)
# LC_ALL=C'de "11/27/26 14:35:56", İngilizce yerelde "11/27/2026 02:35:56 PM"
TARIH_BICIMLERI = ("%m/%d/%y %H:%M:%S", "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %H:%M:%S")


class OturumHatasi(ValueError):
    pass


def screen_ayristir(cikti: str) -> list[dict]:
    oturumlar = []
    for pid, ad, tarih, durum in SCREEN_SATIRI.findall(cikti):
        acilis = None
        for bicim in TARIH_BICIMLERI if tarih else ():
            try:
                acilis = int(datetime.strptime(tarih, bicim).timestamp())
                break
            except ValueError:
                pass
        oturumlar.append({"pid": int(pid), "ad": ad, "acilis": acilis, "bagli": "attached" in durum.lower()})
    sayim: dict[str, int] = {}
    for o in oturumlar:
        sayim[o["ad"]] = sayim.get(o["ad"], 0) + 1
    for o in oturumlar:     # aynı adla birden çok oturum varsa pid.ad ile ayırt edilir
        o["hedef"] = o["ad"] if sayim[o["ad"]] == 1 else f"{o['pid']}.{o['ad']}"
    oturumlar.sort(key=lambda o: o["hedef"].lower())
    return oturumlar


def screen_oturumlari() -> list[dict]:
    try:
        cikti = subprocess.run(["screen", "-ls"], capture_output=True, text=True, timeout=5,
                               env={**os.environ, "LC_ALL": "C", "LANG": "C"}).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return screen_ayristir(cikti)


def bul(ad: str) -> dict | None:
    """Adı (ya da pid.ad) tam eşleşen tek oturum."""
    if not OTURUM_ADI.fullmatch(ad or ""):
        return None
    for o in screen_oturumlari():
        if ad in (o["hedef"], f"{o['pid']}.{o['ad']}"):
            return o
    return None


def _ortam() -> dict:
    ortam = {k: v for k, v in os.environ.items() if not k.startswith("WEBKONSOL_") and k != "PYTHONUNBUFFERED"}
    ortam.update({"HOME": "/root", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "SHELL": "/bin/bash",
                  "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"})
    return ortam


def ac(ad: str, *, claude: bool = False, dizin: str | None = None, istem: str | None = None,
       komut: list[str] | None = None) -> dict:
    """Yeni screen oturumu: kabuk ya da Claude (istem verilirse ilk mesaj olarak). Claude çıkınca pencere
    kabuk olarak açık kalır. Oluşan oturumun bilgisini döner."""
    ad = (ad or "").strip()
    if not OTURUM_ADI.fullmatch(ad):
        raise OturumHatasi("Oturum adı 1–64 karakter olmalı: harf, rakam, nokta, alt çizgi, tire.")
    if any(o["ad"] == ad for o in screen_oturumlari()):
        raise OturumHatasi(f"“{ad}” adında bir oturum zaten var.")
    yol = Path(dizin or VARSAYILAN_DIZIN).expanduser()
    if not yol.is_absolute() or not yol.is_dir():
        raise OturumHatasi(f"Dizin yok: {yol}")
    if komut:
        arg = ["screen", "-dmS", ad, *komut]
    elif claude:
        komut = [CLAUDE] + ([istem] if istem else [])
        kabuk = " ".join(_tirnak(p) for p in komut) + "; exec bash -l"
        arg = ["screen", "-dmS", ad, "bash", "-lc", kabuk]
    else:
        arg = ["screen", "-dmS", ad, "bash", "-l"]
    if os.path.isdir("/run/systemd/system"):      # kendi scope'unda: giris servisi yeniden başlayınca oturum ölmesin
        arg = ["systemd-run", "--scope", "--quiet", "--collect", "--"] + arg
    try:
        subprocess.run(arg, cwd=str(yol), env=_ortam(), check=True, timeout=10, capture_output=True)
    except (OSError, subprocess.SubprocessError) as hata:
        raise OturumHatasi(f"Oturum açılamadı: {hata}") from None
    for _ in range(20):                     # screen -dmS hemen döner; oturum soketi birkaç ms içinde oluşur
        o = bul(ad)
        if o:
            return o
        time.sleep(0.05)
    raise OturumHatasi("Oturum açıldı ama listede görünmedi (hemen kapanmış olabilir).")


def pencere_ac(o: dict, baslik: str, komut: list[str]) -> None:
    """Açık oturumda yeni pencere (öteki pencerelere dokunmaz)."""
    _ekrana(f"{o['pid']}.{o['ad']}", "screen", "-t", baslik, *komut)


def pencere_sec(sty: str, pencere: str) -> None:
    _ekrana(sty, "select", pencere)


def _ekrana(hedef: str, *komut: str) -> None:
    try:
        subprocess.run(["screen", "-S", hedef, "-X", *komut], check=True, timeout=10, capture_output=True, env=_ortam())
    except (OSError, subprocess.SubprocessError) as hata:
        raise OturumHatasi(f"Screen komutu çalışmadı: {hata}") from None


def kapat(ad: str) -> dict:
    """Oturumu bütün pencereleriyle kapatır (`screen -X quit`)."""
    o = bul(ad)
    if not o:
        raise OturumHatasi("Bu adla açık bir oturum yok.")
    hedef = f"{o['pid']}.{o['ad']}"
    try:
        subprocess.run(["screen", "-S", hedef, "-X", "quit"], check=True, timeout=10, capture_output=True,
                       env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError) as hata:
        raise OturumHatasi(f"Oturum kapatılamadı: {hata}") from None
    for _ in range(40):
        if not any(x["pid"] == o["pid"] for x in screen_oturumlari()):
            return o
        time.sleep(0.05)
    raise OturumHatasi("Kapatma komutu gitti ama oturum hâlâ listede.")


def dizin_onerileri() -> list[str]:
    """Yeni oturum formu için: ev dizini ve çalışma klasöründeki (WEBKONSOL_CALISMA, varsayılan /root/work)
    klasörler; git deposu olmayan klasörlerin bir alt düzeyi de (depoları gruplayan klasörler)."""
    oneriler = [VARSAYILAN_DIZIN]
    kok = Path(os.environ.get("WEBKONSOL_CALISMA", "/root/work"))
    try:
        for d in sorted(kok.iterdir()):
            if d.is_dir() and not d.name.startswith((".", "wt")):
                oneriler.append(str(d))
                if not (d / ".git").exists():
                    oneriler += [str(a) for a in sorted(d.iterdir()) if a.is_dir() and not a.name.startswith(".")]
    except OSError:
        pass
    return oneriler


def _tirnak(metin: str) -> str:
    return "'" + metin.replace("'", "'\"'\"'") + "'"
