"""Webkonsol güvenlik yardımcıları (yalnız standart kütüphane).

- Şifre özeti: PBKDF2-HMAC-SHA256 (düz şifre hiçbir yerde durmaz).
- Google Authenticator kodu: TOTP (RFC 6238, SHA1, 6 hane, 30 sn), aynı kod ikinci kez kabul edilmez.
- Gerçek istemci IP'si: ön vekil (Caddy) yalnız 127.0.0.1'den bağlanır ve X-Real-IP'yi TCP eşinden kaydeder.
  CF-Connecting-IP'ye yalnız istek bir Cloudflare adresinden geldiyse güvenilir.
- Hatalı giriş kilidi: IP başına 3 hata → 1 gün engel, engeller.json'da kalıcı.
- Oturumlar: çerezdeki belirtecin yalnız SHA-256 özeti saklanır (oturumlar.json).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import struct
import threading
import time
from pathlib import Path
from urllib.parse import quote

PBKDF2_TUR = 600_000
TOTP_ADIM = 30


# ---------------------------------------------------------------- dosya

def json_oku(yol: Path | None, varsayilan):
    if yol is None:
        return varsayilan
    try:
        veri = json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return varsayilan
    return veri if isinstance(veri, type(varsayilan)) else varsayilan


def json_yaz(yol: Path, veri) -> None:
    """Atomik yazım: geçici dosya (izin 600) + os.replace."""
    yol = Path(yol)
    gecici = yol.with_name(f".{yol.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    fd = os.open(gecici, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(gecici, yol)


# ---------------------------------------------------------------- şifre

def sifre_ozeti(sifre: str, tur: int = PBKDF2_TUR) -> dict:
    tuz = secrets.token_bytes(16)
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), tuz, tur)
    return {"salt": tuz.hex(), "hash": ozet.hex(), "iter": tur}


def sifre_dogru(sifre: str, kayit: dict) -> bool:
    try:
        tuz = bytes.fromhex(kayit["salt"])
        beklenen = bytes.fromhex(kayit["hash"])
        tur = int(kayit["iter"])
    except (KeyError, TypeError, ValueError):
        hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), b"\0" * 16, PBKDF2_TUR)  # süre farkı olmasın
        return False
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), tuz, tur)
    return hmac.compare_digest(ozet, beklenen)


# ---------------------------------------------------------------- Google Authenticator (TOTP)

def totp_yeni_anahtar() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _anahtar_bayt(anahtar: str) -> bytes:
    a = anahtar.replace(" ", "").upper()
    return base64.b32decode(a + "=" * (-len(a) % 8))


def totp_kod(anahtar: str, adim: int, hane: int = 6) -> str:
    mac = hmac.new(_anahtar_bayt(anahtar), struct.pack(">Q", adim), hashlib.sha1).digest()
    o = mac[-1] & 0x0F
    sayi = struct.unpack(">I", mac[o:o + 4])[0] & 0x7FFFFFFF
    return str(sayi % 10 ** hane).zfill(hane)


def totp_dogrula(anahtar: str, kod: str, simdi: float | None = None,
                 son_adim: int = -1, pencere: int = 1) -> int | None:
    """Kod doğruysa kullanılan zaman adımını döner (tekrar kullanımı engellemek için saklanır), değilse None.
    Saat kayması için ±1 adım (±30 sn) kabul edilir; son kullanılan adım ve öncesi kabul edilmez."""
    kod = "".join(ch for ch in (kod or "") if ch.isdigit())
    if len(kod) != 6 or not anahtar:
        return None
    simdiki = int((time.time() if simdi is None else simdi) // TOTP_ADIM)
    for fark in (0, -1, 1)[: 2 * pencere + 1]:
        adim = simdiki + fark
        if adim <= son_adim:
            continue
        if hmac.compare_digest(totp_kod(anahtar, adim), kod):
            return adim
    return None


def otpauth_adresi(anahtar: str, hesap: str, yayinci: str = "Webkonsol") -> str:
    etiket = quote(f"{yayinci}:{hesap}")
    return (f"otpauth://totp/{etiket}?secret={anahtar}&issuer={quote(yayinci)}"
            f"&algorithm=SHA1&digits=6&period={TOTP_ADIM}")


# ---------------------------------------------------------------- gerçek istemci IP'si

CLOUDFLARE_AGLARI = [ipaddress.ip_network(a) for a in (
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18",
    "108.162.192.0/18", "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17",
    "162.158.0.0/15", "104.16.0.0/13", "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22",
    "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32", "2405:b500::/32", "2405:8100::/32",
    "2a06:98c0::/29", "2c0f:f248::/32",
)]


def _ip(deger: str | None):
    try:
        return ipaddress.ip_address((deger or "").strip())
    except ValueError:
        return None


def cloudflare_mi(ip) -> bool:
    return any(ip.version == ag.version and ip in ag for ag in CLOUDFLARE_AGLARI)


def gercek_ip(tcp_ip: str, basliklar) -> str:
    """İstek yerel vekilden (127.0.0.1) geldiyse X-Real-IP; o da Cloudflare adresiyse CF-Connecting-IP.
    Vekilsiz doğrudan bağlantıda (yalnız yerel test) başlıklara hiç bakılmaz."""
    tcp = _ip(tcp_ip)
    if tcp is None or not tcp.is_loopback:
        return tcp_ip
    vekil = _ip(basliklar.get("X-Real-IP"))
    if vekil is None:
        return tcp_ip
    if cloudflare_mi(vekil):
        cf = _ip(basliklar.get("CF-Connecting-IP"))
        if cf is not None:
            return str(cf)
    return str(vekil)


# ---------------------------------------------------------------- hatalı giriş kilidi

class Kilit:
    """IP başına hatalı giriş sayacı: `esik` hata → `sure` saniye engel. Kayıt dosyada kalıcıdır,
    servis yeniden başlayınca engel sürer. Başarılı giriş o IP'nin kaydını siler."""

    def __init__(self, yol: Path | None, esik: int = 3, sure: int = 24 * 3600):
        self.yol, self.esik, self.sure = yol, esik, sure
        self._kilit = threading.Lock()
        self.kayit: dict = json_oku(yol, {})
        self._surum = self._dosya_surumu()

    def _dosya_surumu(self):
        try:
            s = self.yol.stat()
            return s.st_mtime_ns, s.st_ino
        except (OSError, AttributeError):
            return None

    def _tazele(self) -> None:
        """`ayar.py engelleri-sifirla` dosyayı değiştirdiyse yeniden oku (servisi yeniden başlatmak gerekmez)."""
        surum = self._dosya_surumu()
        if surum is not None and surum != self._surum:
            self.kayit, self._surum = json_oku(self.yol, {}), surum

    def _yaz(self) -> None:
        if self.yol is not None:
            json_yaz(self.yol, self.kayit)
            self._surum = self._dosya_surumu()

    def kalan(self, ip: str, simdi: float | None = None) -> int:
        """Engelin bitmesine kalan saniye; 0 = serbest."""
        simdi = time.time() if simdi is None else simdi
        with self._kilit:
            self._tazele()
            bitis = (self.kayit.get(ip) or {}).get("bitis", 0)
        return max(0, int(bitis - simdi + 0.999)) if bitis > simdi else 0

    def hata(self, ip: str, simdi: float | None = None) -> int:
        """Hatalı denemeyi sayar; bu deneme engeli başlattıysa kalan saniyeyi döner."""
        simdi = time.time() if simdi is None else simdi
        with self._kilit:
            self._tazele()
            r = dict(self.kayit.get(ip) or {})
            if simdi - r.get("son", 0) > self.sure:      # eski hatalar unutulur
                r = {}
            r["hata"] = r.get("hata", 0) + 1
            r["son"] = simdi
            if r["hata"] >= self.esik:
                r["bitis"] = simdi + self.sure
                r["hata"] = 0
            self.kayit[ip] = r
            for k in [k for k, v in self.kayit.items()
                      if v.get("bitis", 0) < simdi and simdi - v.get("son", 0) > self.sure]:
                del self.kayit[k]
            self._yaz()
            bitis = r.get("bitis", 0)
        return max(0, int(bitis - simdi + 0.999)) if bitis > simdi else 0

    def basarili(self, ip: str) -> None:
        with self._kilit:
            if self.kayit.pop(ip, None) is not None:
                self._yaz()

    def hepsini_kaldir(self) -> int:
        with self._kilit:
            n = len(self.kayit)
            self.kayit = {}
            self._yaz()
        return n


# ---------------------------------------------------------------- oturumlar

class Oturumlar:
    """Tarayıcı oturumları. Çerezdeki belirteç diskte yalnız SHA-256 özetiyle durur; servis yeniden
    başlayınca açık oturumlar kapanmaz."""

    def __init__(self, yol: Path | None, sure: int = 12 * 3600):
        self.yol, self.sure = yol, sure
        self._kilit = threading.Lock()
        self.kayit: dict = json_oku(yol, {})

    @staticmethod
    def _ozet(belirtec: str) -> str:
        return hashlib.sha256(belirtec.encode("utf-8")).hexdigest()

    def _yaz(self) -> None:
        if self.yol is not None:
            json_yaz(self.yol, self.kayit)

    def ac(self, kullanici: str, ip: str) -> str:
        belirtec = secrets.token_urlsafe(32)
        simdi = time.time()
        with self._kilit:
            self.kayit = {k: v for k, v in self.kayit.items() if v.get("bitis", 0) > simdi}
            self.kayit[self._ozet(belirtec)] = {"kullanici": kullanici, "ip": ip,
                                                "acilis": simdi, "bitis": simdi + self.sure}
            self._yaz()
        return belirtec

    def gecerli(self, belirtec: str | None) -> dict | None:
        if not belirtec or len(belirtec) > 128:
            return None
        with self._kilit:
            r = self.kayit.get(self._ozet(belirtec))
        return r if r and r.get("bitis", 0) > time.time() else None

    def kapat(self, belirtec: str | None) -> None:
        if not belirtec:
            return
        with self._kilit:
            if self.kayit.pop(self._ozet(belirtec), None) is not None:
                self._yaz()

    def hepsini_kapat(self) -> int:
        with self._kilit:
            n = len(self.kayit)
            self.kayit = {}
            self._yaz()
        return n

    def sayi(self) -> int:
        simdi = time.time()
        with self._kilit:
            return sum(1 for v in self.kayit.values() if v.get("bitis", 0) > simdi)
