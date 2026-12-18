"""Sunucu durumu: CPU, bellek, disk ve yük. Arka planda örnekler; disk dolmaya yaklaşınca bir kez uyarır.

CPU yüzdesi iki /proc/stat örneği arasındaki farktır (ilk örnekten sonra dolar). Uyarı DISK_UYARI'da bir kez
gider, disk DISK_RAHAT'ın altına inince yeniden kurulur.
"""
from __future__ import annotations

import os
import shutil
import threading
import time

DISK_UYARI = 90
DISK_RAHAT = 85
ARALIK = 10.0


def _cpu_zamanlari() -> tuple[int, int] | None:
    try:
        with open("/proc/stat", encoding="ascii") as f:
            alanlar = [int(x) for x in f.readline().split()[1:]]
    except (OSError, ValueError):
        return None
    bos = alanlar[3] + (alanlar[4] if len(alanlar) > 4 else 0)     # idle + iowait
    return sum(alanlar), bos


def bellek() -> dict | None:
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            d = {a.rstrip(":"): int(b) for a, b, *_ in (s.split() for s in f if s.strip())}
    except (OSError, ValueError):
        return None
    toplam, kullanilabilir = d.get("MemTotal", 0), d.get("MemAvailable", d.get("MemFree", 0))
    if not toplam:
        return None
    return {"toplam": toplam * 1024, "kullanilan": (toplam - kullanilabilir) * 1024,
            "yuzde": round(100 * (toplam - kullanilabilir) / toplam, 1)}


def disk(yol: str = "/") -> dict | None:
    try:
        d = shutil.disk_usage(yol)
    except OSError:
        return None
    return {"toplam": d.total, "kullanilan": d.used, "bos": d.free, "yuzde": round(100 * d.used / d.total, 1)}


class Izleyici:
    def __init__(self, uyar=None, acik=lambda: True, yol: str = "/"):
        """uyar(metin): disk uyarısı (telefon bildirimi); acik(): özellik açık mı."""
        self.uyar, self.acik, self.yol = uyar, acik, yol
        self._onceki = _cpu_zamanlari()
        self.cpu: float | None = None
        self.uyarildi = False
        self._kilit = threading.Lock()

    def ornekle(self) -> None:
        simdi = _cpu_zamanlari()
        with self._kilit:
            if simdi and self._onceki and simdi[0] > self._onceki[0]:
                fark, bos = simdi[0] - self._onceki[0], simdi[1] - self._onceki[1]
                self.cpu = round(100 * (fark - bos) / fark, 1)
            self._onceki = simdi

    def disk_denetle(self) -> str | None:
        """Uyarı metni (gönderilecekse) döner."""
        d = disk(self.yol)
        if not d:
            return None
        if d["yuzde"] >= DISK_UYARI and not self.uyarildi:
            self.uyarildi = True
            return (f"⚠️ Sunucu diski %{d['yuzde']:.0f} dolu ({d['bos'] / 2**30:.1f} GB boş kaldı). "
                    "Eski log, yedek ve önbellekleri temizlemek gerekebilir.")
        if d["yuzde"] < DISK_RAHAT:
            self.uyarildi = False
        return None

    def durum(self) -> dict:
        try:
            yuk = os.getloadavg()
        except OSError:
            yuk = None
        return {"cpu": self.cpu, "cekirdek": os.cpu_count(), "yuk": [round(x, 2) for x in yuk] if yuk else None,
                "bellek": bellek(), "disk": disk(self.yol), "zaman": time.time()}

    def baslat(self) -> None:
        def dongu():
            while True:
                try:
                    self.ornekle()
                    if self.acik():
                        metin = self.disk_denetle()
                        if metin and self.uyar:
                            self.uyar(metin)
                except Exception as hata:  # izleme hiçbir zaman sunucuyu düşürmesin
                    print(f"sunucu durumu: {hata!r}", flush=True)
                time.sleep(ARALIK)
        threading.Thread(target=dongu, daemon=True, name="sunucu-durum").start()
