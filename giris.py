#!/usr/bin/env python3
"""Webkonsol — GNU screen oturumlarına tarayıcıdan bağlanan şifreli web konsolu.

Kimlik denetimi (şifre + Google Authenticator), oturum listesi, not defteri ve ttyd aktarımı.
Yalnız standart kütüphane. 127.0.0.1:7682'de dinler; önünde Caddy (443, alan adı ayar.json'da) vardır.
ttyd'ye Unix soketinden bağlanır (/run/webkonsol/ttyd.sock, yalnız root).

    Tarayıcı ─HTTPS─> Caddy :443 ─> giris.py 127.0.0.1:7682 ─(oturum geçerliyse /t/)─> ttyd (unix soket)
                                                                              └─> screen-baglan <ad> → screen -x
"""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arayuz  # noqa: E402
import bildirim
import cihaz  # noqa: E402
import dosya  # noqa: E402
import guvenlik as g  # noqa: E402
import hafiza  # noqa: E402
import ajan  # noqa: E402
import hesap  # noqa: E402
import oturum  # noqa: E402
import passkey  # noqa: E402
import ozellik  # noqa: E402
import pano  # noqa: E402
import rutin  # noqa: E402
import sunucu_durum  # noqa: E402
import sohbet  # noqa: E402

PANO_ARAYUZ = Path(__file__).resolve().parent / "pano_arayuz.html"
VENDOR = Path(__file__).resolve().parent / "vendor"     # zengin önizleme kütüphaneleri (Mermaid, KaTeX)
VENDOR_DOSYA = re.compile(r"^/vendor/(mermaid\.min\.js|katex/(?:katex\.min\.js|katex\.min\.css|auto-render\.min\.js|fonts/[A-Za-z0-9_-]+\.woff2))$")
VENDOR_TUR = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".woff2": "font/woff2"}
SIMGE = re.compile(r"/simge-(?:180|192|512)\.png")          # vendor/uygulama/ (ana ekran simgesi)
SOHBET_ARAYUZ = Path(__file__).resolve().parent / "sohbet_arayuz.html"

AYAR_YOLU = Path(os.environ.get("WEBKONSOL_AYAR", "/etc/webkonsol/ayar.json"))
VERI = Path(os.environ.get("WEBKONSOL_VERI", "/var/lib/webkonsol"))
TTYD_SOKET = os.environ.get("WEBKONSOL_TTYD", "/run/webkonsol/ttyd.sock")
ADRES = os.environ.get("WEBKONSOL_ADRES", "127.0.0.1")
PORT = int(os.environ.get("WEBKONSOL_PORT", "7682"))

CEREZ = "wk_oturum"
OTURUM_SURESI = 12 * 3600
KOK_BICIMI = re.compile(r"/[a-z0-9-]{8,64}")
OTURUM_ADI = re.compile(r"[A-Za-z0-9._-]{1,64}")
KULLANICI_ADI = re.compile(r"[a-z0-9._-]{3,32}")
EN_KISA_SIFRE = 12
FORM_SINIRI = 8 * 1024
JSON_SINIRI = 64 * 1024
CIHAZ_JSON_SINIRI = 8 * 1024 * 1024    # senkron dosyası (5 MB) base64 ile
NOT_SINIRI = 500
NOT_UZUNLUK = 4000
GUNLUK_SINIRI = 5 * 1024 * 1024
ORTAK_BASLIKLAR = (
    ("X-Robots-Tag", "noindex, nofollow, noarchive"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "same-origin"),   # no-referrer olursa Chrome form POST'unda Origin: null yollar
    ("X-Frame-Options", "SAMEORIGIN"),
    ("Strict-Transport-Security", "max-age=31536000"),   # tarayıcı bir kez https görünce hep https kullanır
)
AKTARILMAYAN = {"connection", "keep-alive", "proxy-connection", "transfer-encoding", "te", "trailer",
                "upgrade", "cookie", "content-length"}


# ---------------------------------------------------------------- yardımcılar

def simdi_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def gunluge_yaz(ad: str, satir: str) -> None:
    yol = VERI / ad
    try:
        if yol.exists() and yol.stat().st_size > GUNLUK_SINIRI:
            os.replace(yol, yol.with_name(ad + ".1"))
        fd = os.open(yol, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(satir.rstrip("\n") + "\n")
    except OSError as hata:
        print(f"günlük yazılamadı ({ad}): {hata}", file=sys.stderr, flush=True)


from oturum import screen_ayristir, screen_oturumlari  # noqa: E402,F401  (testler buradan çağırır)


def qr_svg(metin: str) -> str:
    """Google Authenticator QR kodu (qrencode, metin stdin'den: anahtar süreç listesinde görünmez)."""
    try:
        p = subprocess.run(["qrencode", "-t", "SVG", "--rle", "-m", "2", "-o", "-"], input=metin.encode(),
                           capture_output=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError):
        return ""
    svg = p.stdout.decode("utf-8", "replace")
    i = svg.find("<svg")
    if i < 0:
        return ""
    return re.sub(r'\swidth="[^"]*" height="[^"]*"', ' role="img" aria-label="Google Authenticator QR kodu"',
                  svg[i:], count=1)


class AyarDosyasi:
    """ayar.json (/etc/webkonsol, 600): kok, kullanici, salt/hash/iter, totp, kurulum."""

    def __init__(self, yol: Path):
        self.yol = yol
        self._kilit = threading.Lock()

    def oku(self) -> dict:
        return g.json_oku(self.yol, {})

    def degistir(self, islem) -> dict:
        with self._kilit:
            veri = self.oku()
            islem(veri)
            g.json_yaz(self.yol, veri)
            return veri


class UnixHTTPBaglantisi(http.client.HTTPConnection):
    def __init__(self, yol: str, timeout: float = 30):
        super().__init__("localhost", timeout=timeout)
        self.yol = yol

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(self.yol)
        self.sock = s


def _kapat(s: socket.socket, tamamen: bool = True) -> None:
    try:
        s.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    if tamamen:
        try:
            s.close()
        except OSError:
            pass


# ---------------------------------------------------------------- sunucu

class Sunucu(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, adres, kok: str):
        super().__init__(adres, Istek)
        self.kok = kok
        self.ayar = AyarDosyasi(AYAR_YOLU)
        self.kilit = g.Kilit(VERI / "engeller.json")
        self.oturumlar = g.Oturumlar(VERI / "oturumlar.json", OTURUM_SURESI)
        self.meydanlar = passkey.Meydanlar()
        self.notlar_kilit = threading.Lock()
        self.ws = 0
        self.ws_kilit = threading.Lock()
        self.sohbet = sohbet.Yonetici(VERI / "sohbetler", bildir=self._sohbet_bitti, izle=self._kartlari_esle)
        self.sohbet.ozellik = self.acik
        self.sohbet.profil_bul = lambda ad: next((p for p in self.ayar.oku().get("profiller") or [] if p["ad"] == ad), None)
        self.sohbet.hesap_panosuz = self.hesap_panosuz
        self.sohbet.baglam = self.yorum_baglami
        self.cihazlar = cihaz.Cihazlar(VERI / "cihazlar.json", cevrimici_oldu=self.sohbet.cihaz_baglandi)
        self.sohbet.cihazlar = self.cihazlar
        self.izleyici = sunucu_durum.Izleyici(uyar=self._uyar, acik=lambda: self.acik("sunucu"))
        self.rutin_yolu = VERI / "rutinler.json"
        self.bildirim = bildirim.Bildirim(VERI / "bildirim.json", self.ayar.oku().get("alan") or "localhost",
                                          lambda: self.acik("bildirim"))

    def yorum_baglami(self, sid: str) -> str:
        """Sohbetin kartlarına yazılmış okunmamış yorumlar (Claude'a giden mesajın başına eklenir)."""
        if not (self.acik("yorumlar") and self.acik("pano")):
            return ""
        s = self.sohbet.sohbetler.get(sid) or {}
        teslim = pano.yorumlari_teslim(sid, s.get("kart"), self.pano_y(s.get("hesap")))
        if not teslim:
            return ""
        return ("[webkonsol: kullanıcı Pano kartlarına senin için yorum yazdı; bunları dikkate al]\n"
                + "\n".join(f"- #{k['id']} {k['baslik']}: {n['metin']}" for k, n in teslim))

    def _uyar(self, metin: str) -> None:
        self.bildirim.gonder("Webkonsol", metin, "/sohbet")

    # ---- zamanlanmış işler
    def rutin_calistir(self, r: dict, an=None) -> dict:
        """Rutini şimdi çalıştırır: yeni sohbet açar, görevi gönderir. Dönen: sohbet özeti."""
        an = an or rutin.simdi()
        try:
            s = self.sohbet.olustur(f"⏰ {r['ad']} · {an.strftime('%d.%m %H:%M')}", r["dizin"], kaynak="rutin",
                                    ek={"sessiz": True} if r.get("sessiz") else None)
            self.sohbet.gonder(s["id"], rutin.gorev_metni(r), kaynak="rutin")
        except sohbet.SohbetHatasi as hata:
            rutin.isaretle(self.rutin_yolu, r["id"], rutin.anahtar(an), None, str(hata))
            self._uyar(f"⏰ {r['ad']} başlatılamadı: {hata}")
            raise
        rutin.isaretle(self.rutin_yolu, r["id"], rutin.anahtar(an), s["id"])
        return self.sohbet.ozet(self.sohbet.getir(s["id"]))

    def rutin_dongusu(self) -> None:
        while True:
            try:
                if self.acik("rutinler"):
                    an = rutin.simdi()
                    for r in rutin.zamani_gelenler(rutin.oku(self.rutin_yolu), an):
                        try:
                            self.rutin_calistir(r, an)
                        except sohbet.SohbetHatasi:
                            pass
            except Exception as hata:  # döngü ölmesin
                print(f"rutin döngüsü: {hata!r}", file=sys.stderr, flush=True)
            time.sleep(20)

    def acik(self, ad: str) -> bool:
        """Ayarlar'da açık mı (yazılmamış özellik açıktır)."""
        return ozellik.oku(self.ayar.oku()).get(ad, True)

    def hesap_panosuz(self, linux: str) -> bool:
        """Üye hesabında "pano_otomatik": false ise ajan sohbetlerde kendiliğinden kart açmaz (ayar.py hesap-pano)."""
        return any(h.get("linux") == linux and h.get("pano_otomatik") is False
                   for h in (self.ayar.oku().get("hesaplar") or {}).values())

    # ---- hesaplar: yönetici (hesap=None) ve üyeler (Linux adı "wk-…"); her üyenin kendi panosu, sohbeti, screen'i
    def uyeler(self) -> dict[str, str]:
        """{linux adı: görünen ad}"""
        return {h["linux"]: ad for ad, h in (self.ayar.oku().get("hesaplar") or {}).items() if h.get("linux")}

    @staticmethod
    def pano_y(uye: str | None):
        return hesap.yollar(uye) if uye else None

    def liste(self, uye: str | None = None) -> list[dict]:
        return [s for s in self.sohbet.liste() if s.get("hesap") == uye]

    def screenler(self, uye: str | None = None, hepsi: bool = False) -> list[dict]:
        """Hesabın screen'leri; yönetici `hepsi` ile üyelerinkini de görür (hedef "wk-x:ad")."""
        if uye:
            return hesap.screenler(uye)
        sonuc = screen_oturumlari()
        if hepsi:
            for linux, ad in self.uyeler().items():
                sonuc += [{**o, "hesap_ad": ad} for o in hesap.screenler(linux)]
        return sonuc

    def _kartlari_esle(self, sid: str, ne: str) -> None:
        """Sohbetin kartları Claude'un gerçekten çalışıp çalışmadığını göstersin (öteki geçişleri Claude yapar)."""
        try:
            y = self.pano_y((self.sohbet.sohbetler.get(sid) or {}).get("hesap"))
        except hesap.HesapHatasi:
            return
        if ne == "basladi":
            pano.surdur(sid, y)
        elif ne in ("durdu", "hata"):
            pano.ara_ver(sid, "yanıt durduruldu" if ne == "durdu" else "yanıt yarıda kaldı", y)

    def kart_sohbeti(self, kart: dict, liste: list | None = None, uye: str | None = None) -> dict | None:
        """Kartı yürüten sohbet: bağlı olan, yoksa kart için açılmış en yeni sohbet (kart numaraları hesaba özel)."""
        liste = self.liste(uye) if liste is None else liste
        return next((s for s in liste if s["id"] == kart.get("sohbet")), None) or \
            next((s for s in liste if s.get("kart") == kart["id"]), None)

    def pano_canli(self, rev: int, kart_id: int, uye: str | None = None) -> dict:
        """Pano'nun kısa aralıklı yoklaması: pano yalnız değiştiyse, sohbetlerin durumu ve açık kartın konuşması."""
        veri = pano.oku(self.pano_y(uye))
        kartlar, liste = {}, self.liste(uye)
        for k in veri["kartlar"]:
            s = self.kart_sohbeti(k, liste)
            if s:
                kartlar[k["id"]] = {a: s[a] for a in ("id", "ad", "durum", "calisma_basi", "sira", "screende")}
        acik = kartlar.get(kart_id)
        return {"simdi": time.time(), "rev": veri["rev"], "veri": veri if veri["rev"] != rev else None,
                "sohbetler": kartlar, "acik": self.sohbet.kisa(acik["id"]) if acik else None}

    def _sohbet_bitti(self, s: dict, kaynak: str, olay: dict) -> None:
        self.bildirim.sohbet_bitti(s, kaynak, olay)

    def sohbet_listesi(self, uye: str | None = None) -> list[dict]:
        """Hesabın sohbetleri; proje, kart ve screen bilgisiyle (web listesi)."""
        liste = sohbet.zenginlestir(self.liste(uye), pano.oku(self.pano_y(uye)), [o["hedef"] for o in self.screenler(uye)])
        if not uye and any(s.get("cihaz") for s in liste):
            adlar = {c["id"]: c["ad"] for c in self.cihazlar.liste()}
            for s in liste:
                if s.get("cihaz"):
                    s["cihaz_ad"] = adlar.get(s["cihaz"], "kaldırılan cihaz")
        return liste

    def tum_sohbetler(self) -> list[dict]:
        """Yöneticinin listesi: kendi sohbetleri ve üyelerinki (her biri kendi panosuyla, hesap adı etiketli)."""
        sonuc = self.sohbet_listesi()
        for linux, ad in self.uyeler().items():
            try:
                sonuc += [{**s, "hesap_ad": ad} for s in self.sohbet_listesi(linux)]
            except hesap.HesapHatasi:
                continue
        return sorted(sonuc, key=lambda x: x.get("guncelleme") or "", reverse=True)

    def sohbeti_screende_ac(self, sid: str) -> str:
        """Sohbetin konuşmasını screen'de açar (ya da açıksa o pencereyi seçer); bağlanılacak oturumu döner.
        Sohbetin screen'i açıksa orada yeni pencere, değilse yeni screen."""
        yon = self.sohbet
        yon.screene_hazirla(sid)
        s = next(x for x in self.sohbet_listesi() if x["id"] == sid)
        p = yon.screen_penceresi(sid)
        if p and p["sty"]:
            o = oturum.bul(p["sty"])
            if o:
                oturum.pencere_sec(p["sty"], str(p["pencere"]))
                return o["hedef"]
        ortam = [f"{k}={os.environ[k]}" for k in ("WEBKONSOL_VERI", "WEBKONSOL_CLAUDE", "WEBKONSOL_CLAUDE_KAYITLARI",
                                                 "SAHTE_CLAUDE_KONUSMA") if os.environ.get(k)]
        komut = ["/usr/bin/env", *ortam, "/usr/bin/python3", str(Path(__file__).resolve().with_name("sohbet_screen.py")),
                 str(yon.dizin), sid]
        o = oturum.bul(s["screen"]) if s["screen"] else None
        if o:
            oturum.pencere_ac(o, "sohbet", komut)
        else:
            ad = s["screen"] or re.sub(r"[^a-z0-9]+", "-", s["ad"].translate(pano.TURKCE_HARF).lower()).strip("-")[:28].strip("-") or "sohbet"
            if any(x["ad"] == ad for x in screen_oturumlari()):
                ad = f"{ad}-{sid[:4]}"
            o = oturum.ac(ad, dizin=s["dizin"], komut=komut)
        if s["screen"] != o["ad"]:
            yon.duzenle(sid, {"screen": o["ad"]})
        for _ in range(60):                             # pencere kendini kaydetsin: çift tıklama ikinci pencere açmasın
            if yon.screen_penceresi(sid):
                break
            time.sleep(0.05)
        return o["hedef"]

    def karti_gonder(self, kart_id, yazan: str, kaynak: str, metin: str = "", hemen: bool = False,
                     uye: str | None = None) -> dict:
        """Kartı Claude'a görev olarak gönderir ya da (metin varsa) karta ait mesajı iletir; kartın sohbetini
        sürdürür, yoksa yenisini açar. Sohbet başka bir işle meşgulse mesaj sıraya girer."""
        y = self.pano_y(uye)
        veri = pano.oku(y)
        try:
            kart = next(k for k in veri["kartlar"] if k["id"] == int(kart_id))
        except (StopIteration, TypeError, ValueError):
            raise pano.PanoHatasi(f"kart yok: #{kart_id}") from None
        metin = (metin or "").strip()
        proje_adi = next((p["ad"] for p in veri["projeler"] if p["id"] == kart["proje"]), kart["proje"])
        s = self.kart_sohbeti(kart, uye=uye)
        mesgul = bool(s and (s["durum"] == "calisiyor" or s["sira"]))
        if mesgul and not metin:
            bas = sohbet.gorev_metni(kart, proje_adi).split("\n", 1)[0]
            if kart["durum"] == "yapiliyor" or any(m["metin"].startswith(bas) for m in self.sohbet.getir(s["id"])["sira"]):
                raise pano.PanoHatasi("Bu kart için ajan zaten çalışıyor.")
        if s and metin:
            gidecek = sohbet.kart_mesaji(kart, metin)
        else:
            gidecek = sohbet.gorev_metni(kart, proje_adi) + (f"\nKullanıcının mesajı: {metin}" if metin else "")
            if uye:
                gidecek = sohbet.uye_notu(gidecek)
        if not s:
            s = self.sohbet.olustur(f"#{kart['id']} {kart['baslik']}",
                                    str(hesap.ev(uye)) if uye else sohbet.proje_dizini(kart["proje"]),
                                    kart=kart["id"], kaynak=kaynak, hesap=uye)
        # Kart önce taşınır: Claude hızlı bitirip "bitti" derse üzerine yazılmasın
        if kart.get("sohbet") != s["id"]:
            pano.sohbete_bagla(kart["id"], s["id"], yazan, y)
        eski = kart["durum"]
        tasi = eski != "yapiliyor" and not (metin and eski == "bitti") and (not mesgul or hemen)
        if tasi:
            pano.kart_guncelle(kart["id"], {"durum": "yapiliyor"}, yazan, y)
        try:
            self.sohbet.gonder(s["id"], gidecek, kaynak=kaynak, hemen=hemen)
        except sohbet.SohbetHatasi:
            if tasi:
                pano.kart_guncelle(kart["id"], {"durum": eski}, yazan, y)
            raise
        if not metin:
            pano.not_ekle(kart["id"], f"Ajana gönderildi (sohbet {s['id']}).", yazan, y)
        return self.sohbet.ozet(self.sohbet.getir(s["id"]))


class Istek(BaseHTTPRequestHandler):
    server_version = "webkonsol"
    sys_version = ""
    server: Sunucu

    def log_message(self, format, *args):  # istek günlüğü kapalı
        pass

    def do_GET(self):
        self._karsila("GET")

    def do_HEAD(self):
        self._karsila("HEAD")

    def do_POST(self):
        self._karsila("POST")

    # ------------------------------------------------ yanıt yardımcıları

    def _gonder(self, kod: int, veri: bytes, tur: str, basliklar=()) -> None:
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(veri)))
        if not any(ad == "Cache-Control" for ad, _ in basliklar):
            self.send_header("Cache-Control", "no-store")
        for ad, deger in (*ORTAK_BASLIKLAR, *basliklar):
            self.send_header(ad, deger)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(veri)

    def _html(self, kod: int, sayfa: str, nonce: str, basliklar=()) -> None:
        csp = (f"default-src 'self'; script-src 'nonce-{nonce}'; worker-src 'self'; style-src 'self' 'unsafe-inline'; "
               "img-src 'self' data: blob:; frame-src 'self'; connect-src 'self'; base-uri 'none'; "
               "form-action 'self'; frame-ancestors 'self'; object-src 'none'")
        sayfa = sayfa.replace('<link rel="icon" href="data:,">', arayuz.uygulama_basligi(self.server.kok), 1)
        self._gonder(kod, sayfa.encode("utf-8"), "text/html; charset=utf-8",
                     (("Content-Security-Policy", csp), *basliklar))

    def _json(self, kod: int, veri) -> None:
        self._gonder(kod, json.dumps(veri, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _duz(self, kod: int, metin: str) -> None:
        self._gonder(kod, (metin + "\n").encode("utf-8"), "text/plain; charset=utf-8")

    def _git(self, adres: str, basliklar=()) -> None:
        self.send_response(303)
        self.send_header("Location", adres)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        for ad, deger in (*ORTAK_BASLIKLAR, *basliklar):
            self.send_header(ad, deger)
        self.end_headers()

    def _cerez(self, deger: str, sure: int) -> tuple[str, str]:
        return ("Set-Cookie", f"{CEREZ}={deger}; Path={self.server.kok}; Max-Age={sure}; Secure; HttpOnly; "
                              "SameSite=Strict")

    def _mesaj(self, kod: int, baslik: str, metin: str, oturumlu: bool = False) -> None:
        nonce = os.urandom(12).hex()
        self._html(kod, arayuz.mesaj_sayfasi(self.server.kok, nonce, baslik, metin, oturumlu=oturumlu,
                                             oz=getattr(self, "oz", None), yonetici=not getattr(self, "uye", True),
                                             dar=self._kenar_dar()), nonce)

    def _ust(self, liste: bool = True) -> str:
        return arayuz.ust_cubuk(self.server.kok, notlar=True, oz=self.oz, yonetici=not self.uye, dar=self._kenar_dar(), liste=liste)

    def _kenar_dar(self) -> bool:
        """Masaüstünde kenar çubuğu daraltılmış mı (tarayıcının wk_kenar çerezi, yalnız görünüm tercihi)."""
        return "wk_kenar=dar" in (self.headers.get("Cookie") or "").replace(" ", "")

    # ------------------------------------------------ istek okuma

    def _govde(self, sinir: int) -> bytes | None:
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None
        if n < 0 or n > sinir:
            return None
        return self.rfile.read(n) if n else b""

    def _form(self) -> dict | None:
        govde = self._govde(FORM_SINIRI)
        if govde is None:
            return None
        alanlar = parse_qs(govde.decode("utf-8", "replace"), keep_blank_values=True)
        return {k: v[0] for k, v in alanlar.items()}

    def _json_govde(self) -> dict | None:
        if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
            return None
        govde = self._govde(JSON_SINIRI)
        if govde is None:
            return None
        try:
            veri = json.loads(govde or b"{}")
        except ValueError:
            return None
        return veri if isinstance(veri, dict) else None

    def _koken_uygun(self) -> bool:
        koken = self.headers.get("Origin")
        if not koken:
            return True     # JSON uçları ayrıca application/json ister; çerez SameSite=Strict
        host = self.headers.get("Host", "")
        return koken in (f"https://{host}", f"http://{host}")

    def _belirtec(self) -> str | None:
        try:
            cerez = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        m = cerez.get(CEREZ)
        return m.value if m else None

    def _oturum(self) -> dict | None:
        return self.server.oturumlar.gecerli(self._belirtec())

    # ------------------------------------------------ yönlendirme

    def _karsila(self, yontem: str) -> None:
        try:
            self._isle(yontem)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as hata:  # ayrıntı istemciye gitmez
            print(f"hata {yontem} {self.path.split('?')[0]}: {hata!r}", file=sys.stderr, flush=True)
            try:
                self._duz(500, "Sunucu hatası")
            except OSError:
                pass

    def _isle(self, yontem: str) -> None:
        kok = self.server.kok
        yol, _, sorgu = self.path.partition("?")
        if yol != kok and not yol.startswith(kok + "/"):
            return self._duz(404, "Bulunamadı")
        alt = yol[len(kok):] or "/"
        self.ip = g.gercek_ip(self.client_address[0], self.headers)

        if alt == "/t" or alt.startswith("/t/"):                 # ttyd aktarımı: oturum şart
            if not self._hesabi_belirle(self._oturum()):
                return self._duz(401, "Giriş gerekli")
            if not self.server.acik("oturumlar"):
                return self._duz(404, "Bulunamadı")
            if not self._terminal_izni(sorgu):
                return self._duz(403, "Bu oturuma erişimin yok")
            return self._aktar()
        if yontem == "POST" and not self._koken_uygun():
            return self._duz(403, "Yasak köken")
        if alt == "/giris":
            return self._giris_post() if yontem == "POST" else self._giris_sayfasi()
        if alt == "/kurulum":
            return self._kurulum_post() if yontem == "POST" else self._kurulum_sayfasi(sorgu)
        if alt == "/kayit":
            return self._kayit_post() if yontem == "POST" else self._kurulum_sayfasi(sorgu, davet=True)
        if alt == "/passkey/giris-secenek" and yontem == "POST":
            return self._passkey_giris_secenek()
        if alt == "/passkey/giris" and yontem == "POST":
            return self._passkey_giris()
        if alt == "/cikis":
            self.server.oturumlar.kapat(self._belirtec())
            return self._git(f"{kok}/giris", (self._cerez("", 0),))

        if alt.startswith("/cihaz/api/") and yontem == "POST":
            return self._cihaz_api(alt[len("/cihaz/api/"):])
        if yontem in ("GET", "HEAD") and (alt in ("/uygulama.webmanifest", "/sw.js") or SIMGE.fullmatch(alt)):
            return self._uygulama(alt)          # telefon bunları çerezsiz ister; gizli içerik yok

        girisli = self._oturum()            # (oturum modülüyle karışmasın)
        if not self._hesabi_belirle(girisli):
            if yontem in ("GET", "HEAD") and alt in ("/", "/oturumlar", "/k", "/sohbet", "/pano", "/ayarlar", "/rutinler", "/guvenlik", "/hafiza", "/karsilastir", "/karar", "/cihaz/onay"):
                return self._git(f"{kok}/giris", self._donus_cerezi(alt, sorgu))
            return self._json(401, {"tamam": False, "hata": "giriş gerekli"})
        self.oz = oz = ozellik.oku(self.server.ayar.oku())
        if alt in ("/", "/sohbet") and yontem == "GET":   # bildirimden gelip önce giriş yapmak zorunda kaldıysa karara dön
            m = re.search(r"(?:^|;\s*)wk_donus=([0-9]{1,9})(?:;|$)", self.headers.get("Cookie") or "")
            if m:
                return self._git(f"{kok}/karar?k={m[1]}", (("Set-Cookie", f"wk_donus=; Path={kok}; Max-Age=0; Secure; HttpOnly; SameSite=Strict"),))
            m = re.search(r"(?:^|;\s*)wk_cihaz=([A-Z2-9]{4}-[A-Z2-9]{4})(?:;|$)", self.headers.get("Cookie") or "")
            if m and not self.uye:
                return self._git(f"{kok}/cihaz/onay?kod={m[1]}", (("Set-Cookie", f"wk_cihaz=; Path={kok}; Max-Age=0; Secure; HttpOnly; SameSite=Strict"),))
        if alt == "/" and yontem in ("GET", "HEAD"):       # giriş sonrası ilk sayfa: Sohbet
            return self._git(f"{kok}/sohbet")
        if alt == "/oturumlar" and not oz["oturumlar"] and yontem in ("GET", "HEAD"):
            return self._git(f"{kok}/sohbet")
        if not oz["oturumlar"] and (alt in ("/oturumlar.json", "/k") or alt.startswith("/oturum/")):
            return self._duz(404, "Bulunamadı")
        if not oz["notlar"] and alt.startswith("/notlar"):
            return self._duz(404, "Bulunamadı")
        if not oz["pano"] and (alt == "/pano" or alt.startswith("/pano/")):
            return self._git(f"{kok}/sohbet") if alt == "/pano" and yontem == "GET" else self._duz(404, "Bulunamadı")
        if alt == "/cihaz/onay" or alt.startswith("/cihaz/"):
            return self._cihaz_yonetim(yontem, alt, sorgu)
        if alt == "/ayarlar" or alt.startswith("/ayarlar/") or alt.startswith("/rutin") or alt.startswith("/sunucu/") \
                or alt == "/hafiza" or alt.startswith("/hafiza/") or alt == "/karsilastir" or alt.startswith("/bildirim/"):
            return self._yonetici_istek(yontem, alt, sorgu)
        if alt == "/oturumlar" and yontem in ("GET", "HEAD"):
            nonce = os.urandom(12).hex()
            return self._html(200, arayuz.liste_sayfasi(kok, nonce, self._screenler(), self._dizinler(),
                                                        oz=oz, yonetici=not self.uye, dar=self._kenar_dar()), nonce)
        if alt == "/guvenlik" or alt.startswith("/passkey/"):
            return self._passkey_istek(yontem, alt)
        if alt.startswith("/vendor/") and yontem in ("GET", "HEAD"):
            return self._vendor(alt)
        if alt == "/oturumlar.json":
            return self._json(200, {"oturumlar": self._screenler()})
        if alt == "/k":
            return self._terminal(sorgu)
        if alt == "/notlar":
            return self._not_ekle() if yontem == "POST" else self._json(200, {"notlar": self._notlar()})
        if alt == "/notlar/temizle" and yontem == "POST":
            return self._notlari_temizle()
        if alt == "/olcum" and yontem == "POST":
            return self._olcum()
        if alt in ("/oturum/ac", "/oturum/kapat") and yontem == "POST":
            return self._oturum_islem(alt.rsplit("/", 1)[1])
        if alt == "/durum" and not self.uye:
            with self.server.ws_kilit:
                ws = self.server.ws
            return self._json(200, {"ws": ws, "is_parcacigi": threading.active_count(),
                                    "oturum": self.server.oturumlar.sayi()})
        if alt == "/sohbet" or alt.startswith("/sohbet/"):
            return self._sohbet_istek(yontem, alt, sorgu)
        if alt == "/karar" and yontem in ("GET", "HEAD"):
            return self._karar_sayfasi(sorgu) if oz["pano"] else self._git(f"{kok}/sohbet")
        if alt == "/pano" or alt.startswith("/pano/"):
            try:
                self.pano_hesap = self._bakilan_hesap(sorgu)
                self.y = self.server.pano_y(self.pano_hesap)
            except hesap.HesapHatasi as hata:
                return self._json(400, {"tamam": False, "hata": str(hata)})
        if alt == "/pano" and yontem in ("GET", "HEAD"):
            return self._pano_sayfasi()
        if alt == "/pano/veri":
            return self._json(200, pano.oku(self.y))
        if alt == "/pano/canli":
            q = parse_qs(sorgu)
            sayi = lambda ad: int(q[ad][0]) if q.get(ad, [""])[0].isdecimal() else -1
            return self._json(200, self.server.pano_canli(sayi("rev"), sayi("kart"), self.pano_hesap))
        if alt == "/pano/ozet.txt":
            return self._gonder(200, pano.ozet_metni(pano.oku(self.y)).encode("utf-8"), "text/plain; charset=utf-8")
        if alt.startswith("/pano/") and yontem == "POST":
            return self._pano_islem(alt[len("/pano/"):])
        return self._duz(404, "Bulunamadı")

    # ------------------------------------------------ yönetici: Ayarlar, Rutinler, sunucu durumu

    def _yonetici_istek(self, yontem: str, alt: str, sorgu: str) -> None:
        if self.uye:
            return self._duz(404, "Bulunamadı")
        kok, sv = self.server.kok, self.server
        if alt == "/ayarlar":
            if yontem == "POST":
                veri = self._json_govde()
                if veri is None:
                    return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
                degisen = ozellik.temizle(veri.get("ozellikler"))
                sv.ayar.degistir(lambda a: a.setdefault("ozellikler", {}).update(degisen))
                gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} ayarlar "
                            + " ".join(f"{k}={'açık' if v else 'kapalı'}" for k, v in degisen.items()))
                return self._json(200, {"tamam": True, "ozellikler": ozellik.oku(sv.ayar.oku())})
            nonce = os.urandom(12).hex()
            return self._html(200, arayuz.ayarlar_sayfasi(kok, nonce, self._ust(), self.oz,
                                                          sv.ayar.oku().get("istemler") or [],
                                                          sv.ayar.oku().get("profiller") or [],
                                                          pano.oku()["projeler"]), nonce)
        if alt.startswith("/bildirim/") and self.oz["bildirim"]:
            return self._bildirim_istek(yontem, alt[len("/bildirim/"):])
        if alt == "/ayarlar/istemler" and yontem == "POST" and self.oz["istemler"]:
            veri = self._json_govde()
            if veri is None:
                return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
            try:
                istemler = ozellik.istemleri_temizle(veri.get("istemler"))
            except ValueError as hata:
                return self._json(400, {"tamam": False, "hata": str(hata)})
            sv.ayar.degistir(lambda a: a.update(istemler=istemler))
            return self._json(200, {"tamam": True, "istemler": istemler})
        if alt == "/karsilastir" and yontem in ("GET", "HEAD") and self.oz["karsilastir"]:
            nonce = os.urandom(12).hex()
            return self._html(200, arayuz.karsilastir_sayfasi(kok, nonce, self._ust(), oturum.dizin_onerileri()), nonce)
        if (alt == "/hafiza" or alt.startswith("/hafiza/")) and self.oz["hafiza"]:
            return self._hafiza_istek(yontem, alt, sorgu)
        if alt == "/ayarlar/profiller" and yontem == "POST" and self.oz["profiller"]:
            veri = self._json_govde()
            if veri is None:
                return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
            try:
                profiller = ozellik.profilleri_temizle(veri.get("profiller"), sohbet.MODELLER, sohbet.EFORLAR)
            except ValueError as hata:
                return self._json(400, {"tamam": False, "hata": str(hata)})
            sv.ayar.degistir(lambda a: a.update(profiller=profiller))
            gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} profiller {len(profiller)}")
            return self._json(200, {"tamam": True, "profiller": profiller})
        if alt == "/sunucu/durum" and self.oz["sunucu"]:
            return self._json(200, sv.izleyici.durum())
        if (alt == "/rutinler" or alt.startswith("/rutinler/")) and self.oz["rutinler"]:
            if alt == "/rutinler" and yontem in ("GET", "HEAD"):
                nonce = os.urandom(12).hex()
                return self._html(200, arayuz.rutinler_sayfasi(kok, nonce, self._ust(), oturum.dizin_onerileri()), nonce)
            if alt == "/rutinler/liste":
                return self._json(200, {"rutinler": rutin.oku(sv.rutin_yolu)["rutinler"], "simdi": rutin.simdi().isoformat()})
            if yontem == "POST":
                veri = self._json_govde()
                if veri is None:
                    return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
                try:
                    if alt == "/rutinler/kaydet":
                        sonuc = {"rutin": rutin.kaydet(sv.rutin_yolu, veri)}
                    elif alt == "/rutinler/sil":
                        rutin.sil(sv.rutin_yolu, veri.get("id"))
                        sonuc = {}
                    elif alt == "/rutinler/calistir":
                        sonuc = {"sohbet": sv.rutin_calistir(rutin.bul(rutin.oku(sv.rutin_yolu), veri.get("id")))}
                    else:
                        return self._json(404, {"tamam": False, "hata": "bilinmeyen işlem"})
                except (rutin.RutinHatasi, sohbet.SohbetHatasi) as hata:
                    return self._json(400, {"tamam": False, "hata": str(hata)})
                gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} {alt[1:]} {veri.get('id', '')}".rstrip())
                return self._json(200, {"tamam": True, **sonuc, "rutinler": rutin.oku(sv.rutin_yolu)["rutinler"]})
        return self._duz(404, "Bulunamadı")

    def _uygulama(self, alt: str) -> None:
        """Ana ekrana eklenen uygulamanın parçaları: tanım, simge, bildirim işçisi."""
        kok = self.server.kok
        if alt == "/sw.js":
            return self._gonder(200, arayuz.SW_JS.encode("utf-8"), "text/javascript; charset=utf-8", (("Cache-Control", "no-cache"),))
        if alt == "/uygulama.webmanifest":
            return self._gonder(200, json.dumps(arayuz.uygulama_tanimi(kok), ensure_ascii=False).encode("utf-8"),
                                "application/manifest+json; charset=utf-8", (("Cache-Control", "no-cache"),))
        return self._gonder(200, (VENDOR / "uygulama" / alt[1:]).read_bytes(), "image/png", (("Cache-Control", "public, max-age=86400"),))

    def _bildirim_istek(self, yontem: str, islem: str) -> None:
        b = self.server.bildirim
        if islem == "durum" and yontem == "GET":
            return self._json(200, {"tamam": True, "anahtar": b.acik_anahtar(), "cihazlar": b.liste()})
        if yontem != "POST":
            return self._duz(404, "Bulunamadı")
        veri = self._json_govde()
        if veri is None:
            return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
        sonuc = {}
        try:
            if islem == "bakis":
                if re.fullmatch(r"[0-9a-f]{8}", str(veri.get("sohbet"))):
                    b.bakis(veri["sohbet"], str(veri.get("sekme"))[:32], veri.get("gorunur") is True)
                return self._json(200, {"tamam": True})
            if islem == "abone":
                sonuc = b.ekle(veri.get("abonelik"), veri.get("cihaz"))
            elif islem == "sil":
                b.sil(veri.get("id"))
            elif islem == "dene":
                if not any(c["id"] == veri.get("id") for c in b.liste()):
                    raise bildirim.BildirimHatasi("Bu cihaz kayıtlı değil; bildirimi yeniden aç.")
                hata = b.yolla("Webkonsol", "Bildirimler çalışıyor.", "/ayarlar#telefon", "deneme", yalniz=veri["id"])
                if hata:
                    raise bildirim.BildirimHatasi(hata)
            else:
                return self._json(404, {"tamam": False, "hata": "bilinmeyen işlem"})
        except bildirim.BildirimHatasi as hata:
            return self._json(400, {"tamam": False, "hata": str(hata)})
        gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} bildirim/{islem}")
        return self._json(200, {"tamam": True, **sonuc, "cihazlar": b.liste()})

    def _vendor(self, alt: str) -> None:
        """Zengin önizleme kütüphaneleri: sabit bir dosya listesi, girişli kullanıcıya, tarayıcıda bir gün önbellekte."""
        if not self.oz["onizleme"] or not VENDOR_DOSYA.match(alt):
            return self._duz(404, "Bulunamadı")
        yol = VENDOR / alt[len("/vendor/"):]
        try:
            veri = yol.read_bytes()
        except OSError:
            return self._duz(404, "Bulunamadı")
        return self._gonder(200, veri, VENDOR_TUR[yol.suffix], (("Cache-Control", "private, max-age=86400"),))

    def _hafiza_istek(self, yontem: str, alt: str, sorgu: str) -> None:
        if alt == "/hafiza" and yontem in ("GET", "HEAD"):
            nonce = os.urandom(12).hex()
            return self._html(200, arayuz.hafiza_sayfasi(self.server.kok, nonce, self._ust(), str(hafiza.DIZIN),
                                                         beceriler=self.oz["beceriler"]), nonce)
        try:
            if alt == "/hafiza/liste":
                return self._json(200, {"notlar": hafiza.liste()})
            if alt.startswith("/hafiza/beceri") and not self.oz["beceriler"]:
                return self._duz(404, "Bulunamadı")
            if alt == "/hafiza/beceriler":
                return self._json(200, {"beceriler": hafiza.beceri_liste()})
            if alt == "/hafiza/beceri" and yontem == "GET":
                return self._json(200, hafiza.beceri_oku((parse_qs(sorgu).get("ad") or [""])[0]))
            if alt == "/hafiza/beceri-sil" and yontem == "POST":
                veri = self._json_govde() or {}
                hafiza.beceri_sil(str(veri.get("ad") or ""), VERI / "beceri-yedek")
                gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} beceri-sil {veri.get('ad')}")
                return self._json(200, {"tamam": True, "beceriler": hafiza.beceri_liste()})
            if alt == "/hafiza/not" and yontem == "GET":
                return self._json(200, hafiza.oku((parse_qs(sorgu).get("ad") or [""])[0]))
            if alt == "/hafiza/kaydet" and yontem == "POST":
                veri = self._json_govde()
                if veri is None:
                    return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
                yeni = veri.get("surum") is None
                sonuc = hafiza.yaz(veri.get("ad"), veri.get("metin"), veri.get("surum"), VERI / "hafiza-yedek")
                gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} hafiza "
                            f"{'yeni' if yeni else 'kaydet'} {sonuc['ad']}")
                return self._json(200, {"tamam": True, "not": sonuc, "notlar": hafiza.liste()})
        except hafiza.HafizaHatasi as hata:
            return self._json(409 if isinstance(hata, hafiza.Cakisma) else 400, {"tamam": False, "hata": str(hata)})
        except OSError:
            return self._json(500, {"tamam": False, "hata": "Not okunamadı ya da yazılamadı."})
        return self._duz(404, "Bulunamadı")

    # ------------------------------------------------ hesap kapsamı

    def _hesabi_belirle(self, girisli: dict | None) -> bool:
        """Girişli hesabı bulur: yönetici (self.uye None) ya da üye (self.uye = Linux adı). Silinmiş hesap: giriş yok."""
        if not girisli:
            return False
        ad = girisli.get("kullanici", "")
        ayar = self.server.ayar.oku()
        if ad and ad == ayar.get("kullanici"):
            self.uye = None
        elif ad in (ayar.get("hesaplar") or {}) and ayar["hesaplar"][ad].get("linux"):
            self.uye = ayar["hesaplar"][ad]["linux"]
        else:
            return False
        self.kullanici = ad
        return True

    def _bakilan_hesap(self, sorgu: str) -> str | None:
        """Üye yalnız kendi hesabını görür; yönetici ?hesap=wk-x ile bir üyeninkine bakabilir."""
        if self.uye:
            return self.uye
        h = (parse_qs(sorgu).get("hesap") or [""])[0]
        if not h:
            return None
        if h not in self.server.uyeler():
            raise hesap.HesapHatasi("Böyle bir hesap yok.")
        return h

    def _screenler(self) -> list[dict]:
        return self.server.screenler(self.uye, hepsi=True)

    def _dizinler(self) -> list[str]:
        return [str(hesap.ev(self.uye))] if self.uye else oturum.dizin_onerileri()

    def _screen_hedefi(self, ad: str) -> tuple[str | None, str]:
        """'wk-x:oturum' → (wk-x, oturum); yöneticinin kendi screen'i → (None, ad). Erişim yoksa HesapHatasi."""
        linux, ayrac, yerel = ad.partition(":")
        if not ayrac:
            if self.uye:
                raise hesap.HesapHatasi("Bu oturuma erişimin yok.")
            return None, ad
        if (self.uye and linux != self.uye) or (not self.uye and linux not in self.server.uyeler()):
            raise hesap.HesapHatasi("Bu oturuma erişimin yok.")
        return linux, yerel

    def _terminal_izni(self, sorgu: str) -> bool:
        """Üye ttyd'ye yalnız kendi screen'i için bağlanır (screen-baglan "wk-x:oturum" alır, başka hesaba geçemez)."""
        if not self.uye:
            return True
        hedefler = parse_qs(sorgu).get("arg") or []
        if (self.headers.get("Upgrade") or "").lower() == "websocket" and len(hedefler) != 1:
            return False
        return all(h.startswith(self.uye + ":") and OTURUM_ADI.fullmatch(h.split(":", 1)[1]) for h in hedefler)

    def _sohbet_erisimi(self, sid: str) -> None:
        """Üye yalnız kendi sohbetine erişir (yönetici hepsine)."""
        s = self.server.sohbet.sohbetler.get(sid)
        if s is not None and self.uye and s.get("hesap") != self.uye:
            raise sohbet.SohbetHatasi("sohbet yok")

    # ------------------------------------------------ Pano (proje/karar panosu)

    def _pano_sayfasi(self) -> None:
        try:
            sablon = PANO_ARAYUZ.read_text(encoding="utf-8")      # her istekte diskten: değişince restart gerekmez
        except OSError:
            return self._mesaj(500, "Pano arayüzü yok", "pano_arayuz.html bulunamadı.", oturumlu=True)
        kok = self.server.kok
        nonce = os.urandom(12).hex()
        sayfa = (sablon.replace("__STIL__", arayuz.STIL)
                 .replace("__UST__", self._ust())
                 .replace("__NOTLAR_JS__", arayuz.NOTLAR_JS)
                 .replace("__NOTLAR__", arayuz.NOTLAR_PANELI)
                 .replace("__OZELLIK__", arayuz.json_gom(self.oz))
                 .replace("__OTURUMLAR__", arayuz.json_gom([o["hedef"] for o in self.server.screenler(self.pano_hesap)]))
                 .replace("__HESAPLAR__", self._hesap_secici())
                 .replace("__KOK__", arayuz.e(kok))
                 .replace("__NONCE__", nonce))
        self._html(200, sayfa, nonce)

    # ------------------------------------------------ masaüstü cihazları

    def _cihaz_yonetim(self, yontem: str, alt: str, sorgu: str) -> None:
        """Yönetici: eşleşme onayı, cihaz listesi ve kaldırma."""
        if self.uye:
            return self._duz(404, "Bulunamadı")
        cz = self.server.cihazlar
        if alt == "/cihaz/onay":
            nonce = os.urandom(12).hex()
            if yontem == "POST":
                f = self._form() or {}
                kod = str(f.get("kod") or "")
                try:
                    yeni = cz.onayla(kod, f.get("ad"))
                except cihaz.CihazHatasi:
                    return self._html(400, arayuz.cihaz_onay_sayfasi(self.server.kok, nonce, self._ust(), None, kod), nonce)
                gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} cihaz-ekle {yeni['id']} {yeni['ad']}")
                return self._html(200, arayuz.cihaz_onay_sayfasi(self.server.kok, nonce, self._ust(), None, kod, yeni), nonce)
            kod = (parse_qs(sorgu).get("kod") or [""])[0][:12]
            return self._html(200, arayuz.cihaz_onay_sayfasi(self.server.kok, nonce, self._ust(), cz.istek_bul(kod), kod), nonce)
        if alt == "/cihaz/liste":
            return self._json(200, {"cihazlar": cz.liste()})
        if alt == "/cihaz/sil" and yontem == "POST":
            veri = self._json_govde() or {}
            if not cz.sil(str(veri.get("id") or "")):
                return self._json(404, {"tamam": False, "hata": "cihaz yok"})
            gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} cihaz-sil {veri.get('id')}")
            return self._json(200, {"tamam": True})
        return self._duz(404, "Bulunamadı")

    def _cihaz_api(self, islem: str) -> None:
        """Masaüstü uygulamasının uçları (çerez yok; `Authorization: Bearer`)."""
        cz = self.server.cihazlar
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if not 0 <= n <= CIHAZ_JSON_SINIRI:
            return self._json(413, {"tamam": False, "hata": "istek büyük"})
        try:
            veri = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            veri = None
        if not isinstance(veri, dict):
            return self._json(400, {"tamam": False, "hata": "JSON gerekli"})
        try:
            if self.server.kilit.kalan(self.ip):
                return self._json(429, {"tamam": False, "hata": "engellendi"})
            if islem == "istek":
                return self._json(200, cz.istek_ac(veri.get("ad"), str(veri.get("isletim") or ""), self.ip))
            if islem == "istek-durum":
                return self._json(200, cz.istek_durumu(str(veri.get("istek") or "")))
            cid = cz.dogrula(self.headers.get("Authorization"))
            if not cid:
                return self._json(401, {"tamam": False, "hata": "cihaz tanınmadı"})
            if islem == "bekle":
                calisanlar = veri.get("calisanlar") if isinstance(veri.get("calisanlar"), list) else []
                sure = veri.get("sure")
                sure = min(cihaz.YOKLAMA_SN, max(0.0, float(sure))) if isinstance(sure, (int, float)) else cihaz.YOKLAMA_SN
                return self._json(200, {"isler": cz.bekle(cid, veri, calisanlar[:50], sure)})
            if islem == "cikti":
                devam = cz.cikti(cid, str(veri.get("rid") or ""), veri.get("stdout") or [], veri.get("stderr") or [],
                                 veri.get("bitti") is True, veri.get("kod"))
                return self._json(200, {"tamam": True, "devam": devam})
            if islem == "senk/liste":
                return self._json(200, cihaz.senk_ozeti())
            if islem == "senk/al":
                return self._json(200, cihaz.oku(str(veri.get("yol") or "")))
            if islem == "senk/yaz":
                sonuc = cihaz.yaz(str(veri.get("yol") or ""), str(veri.get("icerik") or ""), veri.get("taban"))
                if sonuc.get("tamam"):
                    gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} cihaz:{cid} senk-yaz {veri.get('yol')}")
                return self._json(200, sonuc)
            if islem == "pano":
                return self._json(200, self._cihaz_pano(cid, veri))
        except cihaz.CihazHatasi as hata:
            return self._json(400, {"tamam": False, "hata": str(hata)})
        return self._json(404, {"tamam": False, "hata": "bilinmeyen işlem"})

    def _cihaz_pano(self, cid: str, veri: dict) -> dict:
        """Cihazdaki `pano` komutu: sunucudaki Pano CLI'si; kart, cihazın kendi sohbetine bağlanır."""
        arg = veri.get("arg")
        if not isinstance(arg, list) or len(arg) > 40 or not all(isinstance(x, str) and len(x) < 20000 for x in arg):
            raise cihaz.CihazHatasi("Geçersiz pano komutu.")
        ortam = {k: v for k, v in os.environ.items() if not k.startswith("WEBKONSOL_")}
        ortam["WEBKONSOL_VERI"] = str(VERI)
        sid = str(veri.get("sohbet") or "")
        s = self.server.sohbet.sohbetler.get(sid)
        if s and s.get("cihaz") == cid:
            ortam["WEBKONSOL_SOHBET"] = sid
        try:
            r = subprocess.run([sys.executable, str(Path(__file__).with_name("pano.py")), *arg], env=ortam,
                               capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return {"kod": 124, "cikti": "pano zaman aşımı"}
        return {"kod": r.returncode, "cikti": (r.stdout + r.stderr)[-20000:]}

    def _donus_cerezi(self, alt: str, sorgu: str) -> tuple:
        k = (parse_qs(sorgu).get("k") or [""])[0]
        kod = (parse_qs(sorgu).get("kod") or [""])[0]
        if alt == "/cihaz/onay" and re.fullmatch(r"[A-Z2-9]{4}-[A-Z2-9]{4}", kod):
            return (("Set-Cookie", f"wk_cihaz={kod}; Path={self.server.kok}; Max-Age=600; Secure; HttpOnly; SameSite=Lax"),)
        return ((("Set-Cookie", f"wk_donus={k}; Path={self.server.kok}; Max-Age=600; Secure; HttpOnly; SameSite=Strict"),)
                if alt == "/karar" and re.fullmatch(r"[0-9]{1,9}", k) else ())

    def _karar_sayfasi(self, sorgu: str) -> None:
        """Karar bildiriminin açtığı tam ekran: kartın sorusu ve büyük seçenek düğmeleri (kişinin kendi panosu)."""
        k = (parse_qs(sorgu).get("k") or [""])[0]
        kart = next((x for x in pano.oku(self.server.pano_y(self.uye))["kartlar"] if str(x["id"]) == k), None)
        if kart is None:
            return self._mesaj(404, "Kart yok", "Bu kart silinmiş olabilir.", oturumlu=True)
        s = self.server.kart_sohbeti(kart, uye=self.uye)
        nonce = os.urandom(12).hex()
        self._html(200, arayuz.karar_sayfasi(self.server.kok, nonce, self._ust(), kart, s["id"] if s else ""), nonce)

    def _hesap_secici(self) -> str:
        """Yönetici için pano başında hesap seçimi (üye yoksa ya da üyeyse boş). data-hesap: API isteklerine eklenir."""
        uyeler = {} if self.uye else self.server.uyeler()
        if not uyeler:
            return ""
        kok, h = self.server.kok, self.pano_hesap
        bag = lambda adres, ad, secili: (f'<a href="{arayuz.e(adres)}"' + (' aria-current="page"' if secili else "")
                                         + f'>{arayuz.e(ad)}</a>')
        parcalar = [bag(f"{kok}/pano", "Benim panom", h is None)]
        parcalar += [bag(f"{kok}/pano?hesap={quote(linux)}", ad, h == linux) for linux, ad in sorted(uyeler.items())]
        return f'<nav class="hesap-sec" aria-label="Hesap" data-hesap="{arayuz.e(h or "")}">{"".join(parcalar)}</nav>'

    def _pano_islem(self, islem: str) -> None:
        veri = self._json_govde()
        if veri is None:
            return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
        yazan = f"{self.kullanici} (web)"
        y, uye = self.y, self.pano_hesap
        try:
            if islem == "kart":
                alanlar = {k: veri[k] for k in pano.ALANLAR if k in veri}
                if veri.get("id") is not None:
                    yeni, sonuc = pano.kart_guncelle(veri["id"], alanlar, yazan, y)
                else:
                    yeni, sonuc = pano.kart_ekle(alanlar, yazan, y)
                    bagli = self.server.sohbet.sohbetler.get(str(veri.get("sohbet") or ""))
                    if bagli and (bagli.get("hesap") or None) == uye:   # sohbetteki mesajdan açılan kart o sohbete bağlanır
                        yeni, sonuc = pano.sohbete_bagla(sonuc["id"], bagli["id"], yazan, y)
            elif islem == "kart/sil":
                yeni, sonuc = pano.kart_sil(veri.get("id"), yazan, y)
            elif islem == "karar":
                yeni, sonuc = pano.karar_ver(veri.get("id"), veri.get("karar"), yazan, y)
                if veri.get("ilet") is True:            # karar yazıldı; iletilemezse kart sırada kalır, hata söylenir
                    try:
                        self.server.karti_gonder(sonuc["id"], yazan, "pano", f"Kararım: {sonuc['karar']}", uye=uye)
                    except sohbet.SohbetHatasi as hata:
                        raise pano.PanoHatasi(f"Karar kaydedildi ama ajana iletilemedi: {hata}") from None
                    yeni = pano.oku(y)
            elif islem == "deneme":                     # Test kartı: çalışıyor → biter; sorun → notla ajana gider
                calisiyor = veri.get("calisiyor") is True
                yeni, sonuc = pano.deneme_sonucu(veri.get("id"), calisiyor, veri.get("metin"), yazan, y)
                if not calisiyor:
                    try:
                        self.server.karti_gonder(sonuc["id"], yazan, "pano", f"Denedim, sorun var: {veri['metin'].strip()}", uye=uye)
                    except sohbet.SohbetHatasi as hata:
                        raise pano.PanoHatasi(f"Not kaydedildi, kart Sırada; ama ajana iletilemedi: {hata}") from None
                    yeni = pano.oku(y)
            elif islem == "not":
                if "sil" in veri:
                    yeni, sonuc = pano.not_sil(veri.get("id"), veri.get("sil"), veri.get("zaman"), yazan, y)
                else:
                    yeni, sonuc = pano.not_ekle(veri.get("id"), veri.get("metin"), yazan, y)
            elif islem == "yorum":
                if not self.oz["yorumlar"]:
                    return self._json(404, {"tamam": False, "hata": "yorumlar kapalı"})
                if "sil" in veri:
                    yeni, sonuc = pano.yorum_sil(veri.get("id"), veri.get("sil"), veri.get("zaman"), yazan, y)
                else:
                    yeni, sonuc = pano.yorum_ekle(veri.get("id"), veri.get("metin"), yazan, y)
            elif islem == "proje":
                yeni, sonuc = pano.proje_ekle(veri.get("ad"), yazan, veri.get("id"), y,
                                               renk=veri.get("renk"), simge=veri.get("simge"))
            elif islem == "gonder":
                try:
                    sonuc = self.server.karti_gonder(veri.get("id"), yazan, "pano", str(veri.get("metin") or ""),
                                                     veri.get("hemen") is True, uye=uye)
                except sohbet.SohbetHatasi as hata:
                    raise pano.PanoHatasi(str(hata)) from None
                yeni = pano.oku(y)
            else:
                return self._json(404, {"tamam": False, "hata": "bilinmeyen işlem"})
        except pano.PanoHatasi as hata:
            return self._json(400, {"tamam": False, "hata": str(hata)})
        self._json(200, {"tamam": True, "veri": yeni, "kart": sonuc})

    # ------------------------------------------------ giriş

    def _giris_sayfasi(self, hata: str = "", kullanici: str = "", kod: int = 200) -> None:
        ayar = self.server.ayar.oku()
        kurulu = bool(ayar.get("hash") and (ayar.get("totp") or {}).get("anahtar"))
        kalan = self.server.kilit.kalan(self.ip)
        if kalan and not hata:
            hata, kod = self._engel_metni(kalan), 429
        nonce = os.urandom(12).hex()
        self._html(kod, arayuz.giris_sayfasi(self.server.kok, nonce, hata=hata, kullanici=kullanici,
                                             kurulu=kurulu), nonce)

    @staticmethod
    def _engel_metni(kalan: int) -> str:
        sure = f"{(kalan + 3599) // 3600} saat" if kalan > 3600 else f"{max(1, (kalan + 59) // 60)} dakika"
        return f"Çok fazla hatalı deneme. {sure} sonra tekrar dene."

    def _giris_post(self) -> None:
        sv = self.server
        kalan = sv.kilit.kalan(self.ip)
        if kalan:
            gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} engelli")
            return self._giris_sayfasi(self._engel_metni(kalan), kod=429)
        form = self._form()
        if form is None:
            return self._duz(413, "İstek çok büyük")
        kullanici = form.get("k", "").strip()[:64]
        ayar = sv.ayar.oku()
        uye = (ayar.get("hesaplar") or {}).get(kullanici) if kullanici != ayar.get("kullanici") else None
        kayit = uye or ayar                                            # bilinmeyen ad: yöneticiyle karşılaştırılır
        totp = kayit.get("totp") or {}
        sifre_tamam = g.sifre_dogru(form.get("s", ""), kayit)         # kullanıcı yanlış olsa da hesaplanır
        ad_tamam = hmac.compare_digest(kullanici.encode(), str(kullanici if uye else ayar.get("kullanici", "")).encode())
        adim = g.totp_dogrula(totp.get("anahtar", ""), form.get("kod", ""), son_adim=int(totp.get("son_adim", -1)))
        if not (sifre_tamam and ad_tamam and adim is not None and (uye or ayar.get("kullanici"))):
            kalan = sv.kilit.hata(self.ip)
            gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} hatali")   # denenen ad yazılmaz (şifre olabilir)
            hata = self._engel_metni(kalan) if kalan else "Kullanıcı adı, şifre ya da kod hatalı."
            return self._giris_sayfasi(hata, kullanici, 429 if kalan else 401)
        sv.kilit.basarili(self.ip)
        if uye:
            sv.ayar.degistir(lambda v: v["hesaplar"][kullanici].setdefault("totp", {}).__setitem__("son_adim", adim))
        else:
            sv.ayar.degistir(lambda v: v.setdefault("totp", {}).__setitem__("son_adim", adim))
        belirtec = sv.oturumlar.ac(kullanici, self.ip)
        gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} basarili k={kullanici!r}")
        self._git(f"{sv.kok}/sohbet", (self._cerez(belirtec, OTURUM_SURESI),))

    # ------------------------------------------------ passkey (WebAuthn): giriş, ekleme, silme

    def _rp(self) -> tuple[str, str]:
        """(rpId, köken). rpId ayar.json'daki alan adı; yoksa Host başlığı. Köken https://<alan>."""
        ayar = self.server.ayar.oku()
        rp_id = ayar.get("alan") or self.headers.get("Host", "").rsplit(":", 1)[0]
        return rp_id, ayar.get("koken") or f"https://{rp_id}"          # "koken": yalnız yerel tarayıcı testi için

    @staticmethod
    def _hesap_kaydi(v: dict, kullanici: str) -> dict | None:
        """Hesabın ayar.json kaydı: yönetici kökte, üye hesaplar[ad] altında."""
        if kullanici and kullanici == v.get("kullanici"):
            return v
        h = (v.get("hesaplar") or {}).get(kullanici)
        return h if h and h.get("linux") else None

    @staticmethod
    def _passkey_sahibi(v: dict, kimlik: str) -> tuple[str, dict] | None:
        hesaplar = [(v.get("kullanici"), v)] + [(a, h) for a, h in (v.get("hesaplar") or {}).items() if h.get("linux")]
        for ad, kayit in hesaplar:
            for p in kayit.get("passkeyler") or []:
                if ad and hmac.compare_digest(str(p.get("id", "")), kimlik):
                    return ad, p
        return None

    def _passkey_hata(self, sebep: str) -> None:
        kalan = self.server.kilit.hata(self.ip)
        gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} passkey-hatali {sebep}")
        self._json(429 if kalan else 401, {"tamam": False, "hata": self._engel_metni(kalan) if kalan
                                           else "Passkey doğrulanamadı."})

    def _passkey_giris_secenek(self) -> None:
        kalan = self.server.kilit.kalan(self.ip)
        if kalan:
            return self._json(429, {"tamam": False, "hata": self._engel_metni(kalan)})
        rp_id, _ = self._rp()
        self._json(200, {"tamam": True, "secenek": passkey.giris_secenekleri(self.server.meydanlar.yeni("giris"), rp_id)})

    def _passkey_giris(self) -> None:
        sv = self.server
        kalan = sv.kilit.kalan(self.ip)
        if kalan:
            gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} engelli")
            return self._json(429, {"tamam": False, "hata": self._engel_metni(kalan)})
        veri = self._json_govde()
        if veri is None:
            return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
        kimlik = veri.get("id") if isinstance(veri.get("id"), str) else ""
        bulunan = self._passkey_sahibi(sv.ayar.oku(), kimlik) if kimlik else None
        if not bulunan:
            return self._passkey_hata("bilinmeyen-anahtar")
        kullanici, kayit = bulunan
        rp_id, koken = self._rp()
        try:
            sayac = passkey.giris_dogrula(veri, kayit, rp_id, koken, lambda m: sv.meydanlar.kullan(m, "giris"))
        except passkey.PasskeyHatasi as hata:
            return self._passkey_hata(str(hata).replace(" ", "-"))

        def isle(v: dict) -> None:
            h = self._hesap_kaydi(v, kullanici)
            for p in (h or {}).get("passkeyler") or []:
                if p.get("id") == kimlik:
                    p.update(sayac=sayac, son_kullanim=simdi_iso())
        sv.ayar.degistir(isle)
        sv.kilit.basarili(self.ip)
        belirtec = sv.oturumlar.ac(kullanici, self.ip)
        gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} passkey-basarili k={kullanici!r} anahtar={kayit.get('ad', '')!r}")
        self._gonder(200, json.dumps({"tamam": True, "git": f"{sv.kok}/sohbet"}).encode(), "application/json; charset=utf-8",
                     (self._cerez(belirtec, OTURUM_SURESI),))

    def _passkey_listesi(self) -> list[dict]:
        h = self._hesap_kaydi(self.server.ayar.oku(), self.kullanici) or {}
        return [{a: p.get(a) for a in ("id", "ad", "olusturma", "son_kullanim")} for p in h.get("passkeyler") or []]

    def _passkey_istek(self, yontem: str, alt: str) -> None:
        sv = self.server
        if alt == "/guvenlik" and yontem in ("GET", "HEAD"):
            nonce = os.urandom(12).hex()
            return self._html(200, arayuz.guvenlik_sayfasi(sv.kok, nonce, self._ust(), self._passkey_listesi()), nonce)
        if alt == "/passkey/liste":
            return self._json(200, {"tamam": True, "passkeyler": self._passkey_listesi()})
        if yontem != "POST":
            return self._duz(404, "Bulunamadı")
        veri = self._json_govde()
        if veri is None:
            return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
        rp_id, koken = self._rp()
        if alt == "/passkey/kayit-secenek":
            kalan = sv.kilit.kalan(self.ip)
            if kalan:
                return self._json(429, {"tamam": False, "hata": self._engel_metni(kalan)})
            ayar = sv.ayar.oku()
            h = self._hesap_kaydi(ayar, self.kullanici) or {}
            if len(h.get("passkeyler") or []) >= passkey.EN_COK_ANAHTAR:
                return self._json(400, {"tamam": False, "hata": f"En çok {passkey.EN_COK_ANAHTAR} passkey eklenebilir."})
            totp = h.get("totp") or {}
            adim = g.totp_dogrula(totp.get("anahtar", ""), str(veri.get("kod", "")), son_adim=int(totp.get("son_adim", -1)))
            if adim is None:
                kalan = sv.kilit.hata(self.ip)
                gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} passkey-ekle-kod-hatali k={self.kullanici!r}")
                return self._json(429 if kalan else 400, {"tamam": False, "hata": self._engel_metni(kalan) if kalan
                                                          else "Doğrulama kodu tutmadı."})
            sv.kilit.basarili(self.ip)
            kimlik_yeni = passkey.b64u(os.urandom(32))

            def isle(v: dict) -> None:
                hk = self._hesap_kaydi(v, self.kullanici)
                hk.setdefault("totp", {})["son_adim"] = adim
                hk.setdefault("passkey_kimlik", kimlik_yeni)
            ayar = sv.ayar.degistir(isle)
            h = self._hesap_kaydi(ayar, self.kullanici)
            return self._json(200, {"tamam": True, "secenek": passkey.kayit_secenekleri(
                sv.meydanlar.yeni("kayit", self.kullanici), rp_id, self.kullanici, h["passkey_kimlik"],
                h.get("passkeyler") or [])})
        if alt == "/passkey/kayit":
            try:
                yeni = passkey.kayit_dogrula(veri, rp_id, koken, lambda m: sv.meydanlar.kullan(m, "kayit", self.kullanici))
            except passkey.PasskeyHatasi as hata:
                gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} passkey-ekle-hatali k={self.kullanici!r} {hata}")
                return self._json(400, {"tamam": False, "hata": f"Passkey eklenemedi: {hata}"})
            yeni.update(ad=passkey.ad_temizle(veri.get("ad")), olusturma=simdi_iso(), son_kullanim=None)

            def ekle(v: dict) -> None:
                if self._passkey_sahibi(v, yeni["id"]):
                    raise passkey.PasskeyHatasi("Bu passkey zaten kayıtlı.")
                liste = self._hesap_kaydi(v, self.kullanici).setdefault("passkeyler", [])
                if len(liste) >= passkey.EN_COK_ANAHTAR:
                    raise passkey.PasskeyHatasi(f"En çok {passkey.EN_COK_ANAHTAR} passkey eklenebilir.")
                liste.append(yeni)
            try:
                sv.ayar.degistir(ekle)
            except passkey.PasskeyHatasi as hata:
                return self._json(400, {"tamam": False, "hata": str(hata)})
            gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} passkey-eklendi k={self.kullanici!r} ad={yeni['ad']!r}")
            return self._json(200, {"tamam": True, "passkeyler": self._passkey_listesi()})
        if alt == "/passkey/sil":
            kimlik = veri.get("id")
            silindi = []

            def sil(v: dict) -> None:
                h = self._hesap_kaydi(v, self.kullanici)
                eski = h.get("passkeyler") or []
                h["passkeyler"] = [p for p in eski if p.get("id") != kimlik]
                silindi.extend(p for p in eski if p.get("id") == kimlik)
            sv.ayar.degistir(sil)
            if not silindi:
                return self._json(404, {"tamam": False, "hata": "Passkey bulunamadı."})
            gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} passkey-silindi k={self.kullanici!r} ad={silindi[0].get('ad')!r}")
            return self._json(200, {"tamam": True, "passkeyler": self._passkey_listesi()})
        return self._duz(404, "Bulunamadı")

    # ------------------------------------------------ tek kullanımlık kurulum (şifre + Google Authenticator)

    def _kurulum(self, belirtec: str, davet: bool = False) -> dict | None:
        """Yönetici kurulumu (süreli) ya da hesap daveti (süresiz; hesap açılınca silinir)."""
        k = self.server.ayar.oku().get("davet" if davet else "kurulum") or {}
        if not belirtec or len(belirtec) > 128 or not k.get("anahtar") or (not davet and k.get("bitis", 0) < time.time()):
            return None
        ozet = hashlib.sha256(belirtec.encode("utf-8")).hexdigest()
        return k if hmac.compare_digest(ozet, str(k.get("ozet", ""))) else None

    def _kurulum_gecersiz(self, belirtec: str) -> None:
        kalan = self.server.kilit.hata(self.ip) if belirtec else 0
        gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} kurulum-gecersiz")
        if kalan:
            return self._mesaj(429, "Çok fazla hatalı deneme", self._engel_metni(kalan))
        self._mesaj(404, "Bağlantı geçersiz", "Kurulum bağlantısı geçersiz, kullanılmış ya da süresi dolmuş.")

    def _kurulum_sayfasi(self, sorgu: str, hata: str = "", kullanici: str = "", belirtec: str | None = None,
                         kod: int = 200, davet: bool = False) -> None:
        kalan = self.server.kilit.kalan(self.ip)
        if kalan:
            return self._mesaj(429, "Çok fazla hatalı deneme", self._engel_metni(kalan))
        if belirtec is None:
            belirtec = (parse_qs(sorgu).get("t") or [""])[0]
        k = self._kurulum(belirtec, davet)
        if not k:
            return self._kurulum_gecersiz(belirtec)
        svg = qr_svg(g.otpauth_adresi(k["anahtar"], self.server.ayar.oku().get("alan") or "webkonsol"))
        nonce = os.urandom(12).hex()
        self._html(kod, arayuz.kurulum_sayfasi(self.server.kok, nonce, belirtec=belirtec, anahtar=k["anahtar"],
                                               qr_svg=svg, hata=hata, kullanici=kullanici, davet=davet), nonce)

    def _kurulum_post(self) -> None:
        sv = self.server
        if sv.kilit.kalan(self.ip):
            return self._kurulum_sayfasi("")
        form = self._form()
        if form is None:
            return self._duz(413, "İstek çok büyük")
        belirtec = form.get("t", "")
        k = self._kurulum(belirtec)
        if not k:
            return self._kurulum_gecersiz(belirtec)
        kullanici, sifre = form.get("k", "").strip(), form.get("s", "")

        def tekrar(hata: str) -> None:
            self._kurulum_sayfasi("", hata, kullanici, belirtec, kod=400)

        if not KULLANICI_ADI.fullmatch(kullanici):
            return tekrar("Kullanıcı adı 3–32 karakter olmalı: küçük harf, rakam, nokta, alt çizgi, tire.")
        if len(sifre) < EN_KISA_SIFRE or len(sifre) > 256:
            return tekrar(f"Şifre en az {EN_KISA_SIFRE} karakter olmalı.")
        if sifre != form.get("s2", ""):
            return tekrar("Şifreler aynı değil.")
        adim = g.totp_dogrula(k["anahtar"], form.get("kod", ""))
        if adim is None:
            return tekrar("Doğrulama kodu tutmadı. Telefonun saatinin otomatik olduğundan emin ol, yeni kodu dene.")

        def uygula(v: dict) -> None:
            v.update({"kullanici": kullanici, **g.sifre_ozeti(sifre)})
            v["totp"] = {"anahtar": k["anahtar"], "son_adim": adim}
            v.pop("kurulum", None)
            v.pop("passkeyler", None)                # kayıp cihaz senaryosu: eski passkey'ler de geçersiz

        sv.ayar.degistir(uygula)
        sv.oturumlar.hepsini_kapat()                 # şifre değişti: eski oturumlar düşer
        sv.kilit.basarili(self.ip)
        belirtec_oturum = sv.oturumlar.ac(kullanici, self.ip)
        gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} kurulum-tamam k={kullanici!r}")
        self._git(f"{sv.kok}/sohbet", (self._cerez(belirtec_oturum, OTURUM_SURESI),))

    def _kayit_post(self) -> None:
        """Davet bağlantısıyla yeni hesap: ayrı Linux kullanıcısı, kendi evi, kendi panosu. Bağlantı yalnız hesap
        açılınca geçersiz olur (süresi yok)."""
        sv = self.server
        if sv.kilit.kalan(self.ip):
            return self._kurulum_sayfasi("", davet=True)
        form = self._form()
        if form is None:
            return self._duz(413, "İstek çok büyük")
        belirtec = form.get("t", "")
        k = self._kurulum(belirtec, davet=True)
        if not k:
            return self._kurulum_gecersiz(belirtec)
        kullanici, sifre = form.get("k", "").strip(), form.get("s", "")

        def tekrar(hata: str) -> None:
            self._kurulum_sayfasi("", hata, kullanici, belirtec, kod=400, davet=True)

        linux = hesap.linux_adi(kullanici)
        if not KULLANICI_ADI.fullmatch(kullanici) or not hesap.LINUX_ADI.fullmatch(linux):
            return tekrar("Kullanıcı adı 3–32 karakter olmalı: küçük harf, rakam, nokta, alt çizgi, tire.")
        ayar = sv.ayar.oku()
        if kullanici == ayar.get("kullanici") or kullanici in (ayar.get("hesaplar") or {}) or hesap.var_mi(linux):
            return tekrar("Bu kullanıcı adı alınmış, başka bir ad seç.")
        if len(sifre) < EN_KISA_SIFRE or len(sifre) > 256:
            return tekrar(f"Şifre en az {EN_KISA_SIFRE} karakter olmalı.")
        if sifre != form.get("s2", ""):
            return tekrar("Şifreler aynı değil.")
        adim = g.totp_dogrula(k["anahtar"], form.get("kod", ""))
        if adim is None:
            return tekrar("Doğrulama kodu tutmadı. Telefonun saatinin otomatik olduğundan emin ol, yeni kodu dene.")

        def al(v: dict) -> None:                     # bağlantıyı önce "kullan": aynı anda iki kayıt olmasın
            if (v.get("davet") or {}).get("ozet") != k["ozet"]:
                raise hesap.HesapHatasi("davet kullanıldı")
            v.pop("davet")

        try:
            sv.ayar.degistir(al)
        except hesap.HesapHatasi:
            return self._kurulum_gecersiz(belirtec)
        try:
            hesap.olustur(linux)
        except hesap.HesapHatasi as hata:
            sv.ayar.degistir(lambda v: v.setdefault("davet", k))      # açılamadı: bağlantı yine geçerli
            print(f"hesap açılamadı {linux}: {hata}", file=sys.stderr, flush=True)
            return tekrar("Hesap açılamadı, biraz sonra yeniden dene.")
        sv.ayar.degistir(lambda v: v.setdefault("hesaplar", {}).__setitem__(kullanici, {
            **g.sifre_ozeti(sifre), "totp": {"anahtar": k["anahtar"], "son_adim": adim},
            "linux": linux, "olusturma": simdi_iso()}))
        sv.kilit.basarili(self.ip)
        oturum_belirteci = sv.oturumlar.ac(kullanici, self.ip)
        gunluge_yaz("giris.log", f"{simdi_iso()} {self.ip} hesap-acildi k={kullanici!r} linux={linux}")
        self._git(f"{sv.kok}/sohbet", (self._cerez(oturum_belirteci, OTURUM_SURESI),))

    # ------------------------------------------------ terminal sayfası

    def _terminal(self, sorgu: str) -> None:
        ad = (parse_qs(sorgu).get("ad") or [""])[0]
        hedef = None
        try:
            linux, yerel = self._screen_hedefi(ad)
        except hesap.HesapHatasi:
            linux, yerel = None, ""
        if OTURUM_ADI.fullmatch(yerel):
            for o in (hesap.screenler(linux) if linux else screen_oturumlari()):
                aday = o.get("yerel", o["hedef"])
                if yerel in (aday, f"{o['pid']}.{o['ad']}"):
                    hedef = f"{linux}:{aday if yerel == aday else yerel}" if linux else (o["hedef"] if yerel == aday else yerel)
                    break
        if not hedef:
            return self._mesaj(404, "Oturum bulunamadı", "Bu adla açık bir screen oturumu yok.", oturumlu=True)
        nonce = os.urandom(12).hex()
        self._html(200, arayuz.terminal_sayfasi(self.server.kok, nonce, hedef, hedef, notlar=self.oz["notlar"]), nonce)

    # ------------------------------------------------ Claude sohbetleri

    def _sohbet_istek(self, yontem: str, alt: str, sorgu: str) -> None:
        yon = self.server.sohbet
        if alt == "/sohbet" and yontem in ("GET", "HEAD"):
            return self._sohbet_sayfasi()
        try:
            if alt == "/sohbet/liste":
                veri = pano.oku(self.server.pano_y(self.uye))
                projeler = {p["id"]: p for p in veri["projeler"]}
                proje = lambda k: projeler.get(k["proje"]) or {"ad": k["proje"]}
                return self._json(200, {
                    "simdi": time.time(), "dizinler": self._dizinler(), "uye": bool(self.uye),
                    "sohbetler": self.server.sohbet_listesi(self.uye) if self.uye else self.server.tum_sohbetler(),
                    "kartlar": [{"id": k["id"], "baslik": k["baslik"], "proje": proje(k)["ad"],
                                 "proje_renk": proje(k).get("renk"), "proje_simge": proje(k).get("simge"),
                                 "durum": k["durum"], "guncelleme": k.get("guncelleme")} for k in veri["kartlar"]],
                    "screenler": [o["hedef"] for o in self.server.screenler(self.uye)],
                    "cihazlar": [] if self.uye else [{k: c[k] for k in ("id", "ad", "isletim", "cevrimici", "ev")}
                                                    for c in self.server.cihazlar.liste()],
                    "hesaplar": [] if self.uye else [{"linux": l, "ad": ad} for l, ad in sorted(self.server.uyeler().items(), key=lambda x: x[1])]})
            if alt == "/sohbet/ara":
                if not self.oz["arama"]:
                    return self._json(404, {"tamam": False, "hata": "arama kapalı"})
                q = (parse_qs(sorgu).get("q") or [""])[0][:200]
                liste = self.server.sohbet_listesi(self.uye) if self.uye else self.server.tum_sohbetler()
                ozet = {x["id"]: x for x in liste}
                sonuc = [{**ozet[r["id"]], **r} for r in yon.ara(q, set(ozet))]
                return self._json(200, {"sonuclar": sonuc})
            parca = alt.split("/")            # ["", "sohbet", "s", "<id>", "<işlem>"]
            if len(parca) >= 4 and parca[2] == "s":
                self._sohbet_erisimi(parca[3])
            if yontem == "POST" and len(parca) == 5 and parca[2] == "s" and parca[4] == "gorsel" \
                    and sohbet.SOHBET_KIMLIGI.fullmatch(parca[3]):
                return self._gorsel_al(parca[3])
            if yontem == "POST" and len(parca) == 5 and parca[2] == "s" and parca[4] == "dosya" \
                    and sohbet.SOHBET_KIMLIGI.fullmatch(parca[3]):
                return self._dosya_al(parca[3])
            if yontem == "POST":
                veri = self._json_govde()
                if veri is None:
                    return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
                if alt == "/sohbet/karsilastir":
                    if self.uye or not self.oz["karsilastir"]:
                        return self._json(404, {"tamam": False, "hata": "karşılaştırma kapalı"})
                    sonuc = yon.karsilastir(str(veri.get("soru") or ""), str(veri.get("dizin") or "").strip() or None,
                                            veri.get("modeller"), str(veri.get("efor") or ""), str(veri.get("izin") or "duzenlemesiz"))
                    gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} karsilastir {sonuc['grup']}")
                    return self._json(200, {"tamam": True, **sonuc})
                if alt == "/sohbet/yeni":
                    dizin = str(veri.get("dizin") or "").strip() or None
                    if self.uye:                    # üye: yalnız kendi evinde, screen bağı yok
                        try:
                            dizin = str(hesap.dizin_dogrula(self.uye, dizin or str(hesap.ev(self.uye))))
                        except hesap.HesapHatasi as hata:
                            raise sohbet.SohbetHatasi(str(hata)) from None
                    profil = None
                    if veri.get("profil") and not self.uye and self.oz["profiller"]:
                        profil = self.server.sohbet.profil_bul(str(veri["profil"]))
                        if not profil:
                            raise sohbet.SohbetHatasi("Böyle bir ajan profili yok.")
                    cihaz_no = None if self.uye else (str(veri.get("cihaz") or "").strip() or None)
                    s = yon.olustur(str(veri.get("ad") or "") or (profil or {}).get("ad", ""), dizin,
                                    kart=self._kart_no(veri.get("kart"), self.uye),
                                    screen="" if self.uye else str(veri.get("screen") or ""), hesap=self.uye,
                                    ek={"profil": profil} if profil else None, cihaz=cihaz_no)
                    if str(veri.get("mesaj") or "").strip():
                        yon.gonder(s["id"], str(veri["mesaj"]), "web")
                    return self._json(200, {"tamam": True, "sohbet": yon.ozet(yon.getir(s["id"]))})
                if len(parca) == 5 and parca[2] == "s" and sohbet.SOHBET_KIMLIGI.fullmatch(parca[3]):
                    sid, islem = parca[3], parca[4]
                    ek = {}
                    if islem == "mesaj":
                        gorseller = veri.get("gorseller") or []
                        if not isinstance(gorseller, list):
                            raise sohbet.SohbetHatasi("Geçersiz görsel listesi.")
                        ek = yon.gonder(sid, str(veri.get("metin") or ""), "web", [str(x) for x in gorseller],
                                        hemen=veri.get("hemen") is True)
                    elif islem == "hemen":
                        ek = yon.hemen(sid, str(veri.get("id") or ""))
                    elif islem == "geri-al":
                        ek = {"geri": yon.geri_al(sid, str(veri.get("id") or "") or None)}
                    elif islem == "mesaj-duzenle":
                        ek = yon.mesaji_duzenle(sid, str(veri.get("id") or ""), str(veri.get("metin") or ""))
                    elif islem == "beceri":
                        ek = yon.beceri_karar(sid, str(veri.get("ad") or ""), veri.get("kaydet") is True)
                    elif islem == "dallandir":
                        if not self.oz["dal"]:
                            raise sohbet.SohbetHatasi("Dallandırma Ayarlar'da kapalı.")
                        ek = yon.dallandir(sid, str(veri.get("id") or "") or None)
                    elif islem == "once-sonra":
                        ek = yon.once_sonra_karar(sid, str(veri.get("ad") or ""), veri.get("onay") is True)
                    elif islem == "yeniden":
                        ek = yon.mesaji_duzenle(sid, None)
                    elif islem == "durdur":
                        ek = {"geri": yon.durdur(sid)}
                    elif islem == "tur-geri-al":
                        if not (self.oz["geri_al"] and self.oz["degisiklik"]):
                            raise sohbet.SohbetHatasi("Turu geri al Ayarlar'da kapalı.")
                        ek = {"sonuc": yon.turu_geri_al(sid, str(veri.get("tur") or ""))}
                        gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} tur-geri-al {sid} {veri.get('tur')}")
                    elif islem == "plan-uygula":
                        if not self.oz["plan"]:
                            raise sohbet.SohbetHatasi("Plan modu Ayarlar'da kapalı.")
                        ek = yon.plan_uygula(sid)
                    elif islem == "siradan-cikar":
                        yon.siradan_cikar(sid, str(veri.get("id") or ""))
                    elif islem == "devam":
                        yon.devam(sid)
                    elif islem == "screen":
                        if not self.oz["oturumlar"]:
                            raise sohbet.SohbetHatasi("Oturumlar Ayarlar'da kapalı.")
                        if yon.sohbetler[sid].get("hesap"):
                            raise sohbet.SohbetHatasi("Bu hesabın sohbetleri screen'de açılmaz.")
                        try:
                            ek = {"hedef": self.server.sohbeti_screende_ac(sid)}
                        except oturum.OturumHatasi as hata:
                            raise sohbet.SohbetHatasi(str(hata)) from None
                        gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} sohbet-screen {ek['hedef']} {sid}")
                    elif islem == "sil":
                        yon.sil(sid)
                        return self._json(200, {"tamam": True})
                    elif islem == "duzenle":
                        sahibi = yon.sohbetler[sid].get("hesap")
                        alanlar = {k: str(veri[k] or "") for k in ("ad", "screen", "model", "efor", "mod")
                                   if k in veri and not (k == "screen" and sahibi) and not (k == "mod" and not self.oz["plan"])}
                        if "kart" in veri:
                            alanlar["kart"] = self._kart_no(veri["kart"], sahibi)
                        yon.duzenle(sid, alanlar)
                    else:
                        return self._json(404, {"tamam": False, "hata": "bilinmeyen işlem"})
                    return self._json(200, {"tamam": True, **ek, "sohbet": yon.ozet(yon.getir(sid))})
            elif len(parca) >= 4 and parca[2] == "s" and sohbet.SOHBET_KIMLIGI.fullmatch(parca[3]):
                sid = parca[3]
                if len(parca) == 4:
                    return self._json(200, yon.getir(sid))
                if len(parca) == 5 and parca[4] == "disa":          # konuşmayı Markdown olarak indir
                    s = yon.getir(sid)
                    ad = re.sub(r"[^\w.-]+", "-", s["ad"]).strip("-")[:60] or "sohbet"
                    return self._gonder(200, yon.disa_aktar(sid).encode(), "text/markdown; charset=utf-8",
                                        (("Content-Security-Policy", "default-src 'none'; sandbox"),
                                         ("Content-Disposition", "attachment; filename*=UTF-8''" + quote(ad + ".md", safe=""))))
                if len(parca) == 6 and parca[4] == "gorsel":
                    yol = yon.gorsel_yolu(sid, unquote(parca[5]))
                    goster = (parse_qs(sorgu).get("goster") or [""])[0] == "1"
                    if goster and yol.suffix == ".pdf":                 # önizleme: PDF tarayıcının kendi görüntüleyicisinde
                        return self._gonder(200, yol.read_bytes(), "application/pdf",
                                            (("Content-Disposition", "inline; filename*=UTF-8''" + quote(yol.name[17:], safe="")),))
                    if goster and yol.suffix[1:] in dosya.METIN:        # metin: düz yazı, betik çalışmaz
                        return self._gonder(200, yol.read_bytes(), "text/plain; charset=utf-8",
                                            (("Content-Security-Policy", "default-src 'none'; sandbox"),))
                    if yol.suffix[1:] not in sohbet.GORSEL_TURU:        # belge: tarayıcıda açılmaz, yalnız iner
                        return self._gonder(200, yol.read_bytes(), "application/octet-stream",
                                            (("Content-Security-Policy", "default-src 'none'; sandbox"),
                                             ("Content-Disposition", "attachment; filename*=UTF-8''" + quote(yol.name[17:], safe=""))))
                    return self._gonder(200, yol.read_bytes(), sohbet.GORSEL_TURU[yol.suffix[1:]],
                                        (("Content-Security-Policy", "default-src 'none'; sandbox"),))
                if len(parca) == 5 and parca[4] == "olaylar":
                    try:
                        sonra = int((parse_qs(sorgu).get("sonra") or ["0"])[0])
                    except ValueError:
                        sonra = 0
                    olaylar, sonraki, durum = yon.olaylari_bekle(sid, sonra, 25.0)
                    return self._json(200, {"olaylar": olaylar, "sonraki": sonraki, "durum": durum})
        except sohbet.SohbetHatasi as hata:
            return self._json(400, {"tamam": False, "hata": str(hata)})
        return self._json(404, {"tamam": False, "hata": "bulunamadı"})

    def _kart_no(self, deger, uye: str | None = None) -> int | None:
        if deger in (None, "", 0):
            return None
        try:
            no = int(deger)
        except (TypeError, ValueError):
            raise sohbet.SohbetHatasi("Geçersiz kart.") from None
        if not any(k["id"] == no for k in pano.oku(self.server.pano_y(uye))["kartlar"]):
            raise sohbet.SohbetHatasi(f"Kart yok: #{no}")
        return no

    def _dosya_al(self, sid: str) -> None:
        """Ham belge gövdesi; adı X-Dosya-Adi başlığında (özel başlık başka siteden ön denetimsiz gönderilemez)."""
        ad = unquote(self.headers.get("X-Dosya-Adi") or "")
        if not ad or (self.headers.get("Content-Type") or "").lower() != "application/octet-stream":
            return self._json(400, {"tamam": False, "hata": "dosya gerekli"})
        veri = self._govde(dosya.BOYUT)
        if veri is None:
            self.close_connection = True
            return self._json(413, {"tamam": False, "hata": "Dosya çok büyük (en çok 20 MB)."})
        return self._json(200, {"tamam": True, "ad": self.server.sohbet.dosya_ekle(sid, ad, veri)})

    def _gorsel_al(self, sid: str) -> None:
        """Ham görsel gövdesi (image/*: başka siteden ön denetimsiz gönderilemez, çerez de SameSite=Strict)."""
        if not (self.headers.get("Content-Type") or "").lower().startswith("image/"):
            return self._json(400, {"tamam": False, "hata": "görsel gerekli"})
        veri = self._govde(sohbet.GORSEL_BOYUTU)
        if veri is None:
            self.close_connection = True
            return self._json(413, {"tamam": False, "hata": "Görsel çok büyük (en çok 3,5 MB)."})
        return self._json(200, {"tamam": True, "ad": self.server.sohbet.gorsel_ekle(sid, veri)})

    def _sohbet_sayfasi(self) -> None:
        try:
            sablon = SOHBET_ARAYUZ.read_text(encoding="utf-8")
        except OSError:
            return self._mesaj(500, "Sohbet arayüzü yok", "sohbet_arayuz.html bulunamadı.", oturumlu=True)
        kok = self.server.kok
        nonce = os.urandom(12).hex()
        sayfa = (sablon.replace("__STIL__", arayuz.STIL)
                 .replace("__UST__", self._ust(liste=False))
                 .replace("__AJAN_SVG__", ajan.SVG).replace("__AJAN_STIL__", ajan.STIL).replace("__AJAN_JS__", ajan.JS)
                 .replace("__SOHBET_LISTE__", arayuz.sohbet_listesi(kok, self.oz, sayfada=True))
                 .replace("__OZELLIK__", arayuz.json_gom({**self.oz, "bakis": not self.uye and self.oz["bildirim"] and bool(self.server.bildirim.liste())}))
                 .replace("__VARSAYILAN__", arayuz.json_gom({"model": sohbet.varsayilan_model(
                     hesap.ev(self.uye) if self.uye else None)}))
                 .replace("__PROFILLER__", arayuz.json_gom([{k: p[k] for k in ("ad", "aciklama", "model", "efor", "izin")}
                                                           for p in self.server.ayar.oku().get("profiller") or []]
                                                          if not self.uye and self.oz["profiller"] else []))
                 .replace("__ISTEMLER__", arayuz.json_gom(self.server.ayar.oku().get("istemler") or []
                                                          if not self.uye and self.oz["istemler"] else []))
                 .replace("__ORTAK_JS__", arayuz.ORTAK_JS + "\n" + arayuz.SOHBET_LISTE_JS)
                 .replace("__NOTLAR_JS__", arayuz.SOHBETSIZ_NOTLAR_JS)
                 .replace("__NOTLAR__", arayuz.NOTLAR_PANELI)
                 .replace("__KOK__", arayuz.e(kok))
                 .replace("__NONCE__", nonce))
        self._html(200, sayfa, nonce)

    # ------------------------------------------------ screen oturumu oluştur / kapat

    def _oturum_islem(self, islem: str) -> None:
        veri = self._json_govde()
        if veri is None:
            return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
        ad = str(veri.get("ad") or "").strip()
        try:
            if islem == "ac":
                claude = veri.get("baslangic") == "claude"
                dizin = str(veri.get("dizin") or "").strip() or None
                if self.uye:
                    o = hesap.screen_ac(self.uye, ad, claude=claude, dizin=dizin)
                else:
                    o = oturum.ac(ad, claude=claude, dizin=dizin)
                ayrinti = f"{'claude' if claude else 'kabuk'} {dizin or (hesap.ev(self.uye) if self.uye else oturum.VARSAYILAN_DIZIN)}"
            else:
                linux, yerel = self._screen_hedefi(ad)
                o = hesap.screen_kapat(linux, yerel) if linux else oturum.kapat(ad)
                ayrinti = "(bağlı ekran vardı)" if o.get("bagli") else ""
        except (oturum.OturumHatasi, hesap.HesapHatasi) as hata:
            return self._json(400, {"tamam": False, "hata": str(hata)})
        gunluge_yaz("oturum.log", f"{simdi_iso()} {self.ip} {self.kullanici} {islem} {o['pid']}.{o['ad']} {ayrinti}".rstrip())
        self._json(200, {"tamam": True, "oturum": o})

    # ------------------------------------------------ not defteri (bütün cihazlarda aynı)

    def _not_dosyasi(self) -> Path:
        return VERI / (f"notlar-{self.uye}.json" if self.uye else "notlar.json")

    def _notlar(self) -> list:
        return g.json_oku(self._not_dosyasi(), [])

    def _not_ekle(self) -> None:
        veri = self._json_govde()
        metin = (veri or {}).get("metin")
        if not isinstance(metin, str) or not metin.strip():
            return self._json(400, {"tamam": False, "hata": "metin gerekli (application/json)"})
        with self.server.notlar_kilit:
            notlar = self._notlar()
            notlar.append({"zaman": simdi_iso(), "metin": metin.strip()[:NOT_UZUNLUK], "yazan": self.kullanici})
            notlar = notlar[-NOT_SINIRI:]
            g.json_yaz(self._not_dosyasi(), notlar)
        self._json(200, {"tamam": True, "notlar": notlar})

    def _notlari_temizle(self) -> None:
        if self._json_govde() is None:
            return self._json(400, {"tamam": False, "hata": "application/json gerekli"})
        with self.server.notlar_kilit:
            g.json_yaz(self._not_dosyasi(), [])
        self._json(200, {"tamam": True, "notlar": []})

    def _olcum(self) -> None:
        veri = self._json_govde() or {}
        kayit = {"zaman": simdi_iso(), "ip": self.ip, "ad": str(veri.get("ad", ""))[:64]}
        for alan in ("sayfa_ms", "term_ms", "veri_ms"):
            if isinstance(veri.get(alan), (int, float)) and 0 <= veri[alan] < 600_000:
                kayit[alan] = int(veri[alan])
        gunluge_yaz("olcum.log", json.dumps(kayit, ensure_ascii=False))
        self._gonder(204, b"", "text/plain")

    # ------------------------------------------------ ttyd aktarımı

    def _aktar(self) -> None:
        if (self.headers.get("Upgrade") or "").lower() == "websocket":
            return self._aktar_ws()
        govde = None
        if self.command == "POST":
            govde = self._govde(JSON_SINIRI)
            if govde is None:
                return self._duz(413, "İstek çok büyük")
        basliklar = {k: v for k, v in self.headers.items() if k.lower() not in AKTARILMAYAN}
        baglanti = UnixHTTPBaglantisi(TTYD_SOKET)
        try:
            baglanti.request(self.command, self.path, body=govde, headers=basliklar)
            yanit = baglanti.getresponse()
            veri = yanit.read()
        except OSError:
            return self._duz(502, "Terminal servisine ulaşılamadı")
        finally:
            baglanti.close()
        self.send_response(yanit.status, yanit.reason)
        for ad, deger in yanit.getheaders():
            if ad.lower() not in AKTARILMAYAN and ad.lower() not in ("server", "date"):
                self.send_header(ad, deger)
        self.send_header("Content-Length", str(len(veri)))
        for ad, deger in ORTAK_BASLIKLAR:
            self.send_header(ad, deger)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(veri)

    def _aktar_ws(self) -> None:
        """WebSocket: ttyd'ye ham soket açılır, istek başlıkları aynen yazılır, iki yönlü ham boru."""
        ust = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            ust.settimeout(10)
            ust.connect(TTYD_SOKET)
            ust.settimeout(None)
            satirlar = [f"{self.command} {self.path} HTTP/1.1"]
            satirlar += [f"{k}: {v}" for k, v in self.headers.items() if k.lower() != "cookie"]
            ust.sendall(("\r\n".join(satirlar) + "\r\n\r\n").encode("latin-1", "replace"))
        except OSError:
            _kapat(ust)
            return self._duz(502, "Terminal servisine ulaşılamadı")
        istemci = self.connection
        with self.server.ws_kilit:
            self.server.ws += 1

        def yukari():                      # istemci → ttyd
            try:
                while True:
                    veri = self.rfile.read1(65536)
                    if not veri:
                        break
                    ust.sendall(veri)
            except (OSError, ValueError):
                pass
            finally:
                _kapat(ust, tamamen=False)
                _kapat(istemci, tamamen=False)

        is_parcacigi = threading.Thread(target=yukari, daemon=True)
        is_parcacigi.start()
        try:                               # ttyd → istemci (101 yanıtı dahil)
            while True:
                veri = ust.recv(65536)
                if not veri:
                    break
                istemci.sendall(veri)
        except OSError:
            pass
        finally:
            _kapat(istemci, tamamen=False)
            _kapat(ust)
            is_parcacigi.join(timeout=5)
            with self.server.ws_kilit:
                self.server.ws -= 1
            self.close_connection = True


def anahtar_dongusu(sunucu: Sunucu) -> None:
    """Üyelerin Claude anahtarı her dakika makinedeki oturumla eşitlenir; açık screen/sohbet kendiliğinden yeniyi okur."""
    while True:
        try:
            uyeler = list(sunucu.uyeler())
            if uyeler and not hesap.TOKEN_YOLU.exists():
                hesap.kok_anahtarini_tazele()
                for linux in uyeler:
                    hesap.anahtari_dagit(linux)
        except Exception as hata:  # döngü ölmesin
            print(f"anahtar döngüsü: {hata!r}", file=sys.stderr, flush=True)
        time.sleep(60)


def main() -> None:
    os.environ.pop("WEBKONSOL_SOHBET", None)        # bir sohbetin içinden başlatıldıysa onun kimliğini taşıma
    ayar = g.json_oku(AYAR_YOLU, {})
    kok = ayar.get("kok", "")
    if not KOK_BICIMI.fullmatch(kok):
        sys.exit(f"{AYAR_YOLU}: geçerli 'kok' yok. Önce: ayar.py kurulum-linki")
    VERI.mkdir(mode=0o700, parents=True, exist_ok=True)
    sunucu = Sunucu((ADRES, PORT), kok)
    sunucu.sohbet.screenleri_izle()
    sunucu.izleyici.baslat()
    sunucu.bildirim.baslat()
    threading.Thread(target=sunucu.rutin_dongusu, daemon=True, name="rutinler").start()
    threading.Thread(target=anahtar_dongusu, args=(sunucu,), daemon=True).start()
    print(f"webkonsol {ADRES}:{PORT} kök={kok[:3]}… ttyd={TTYD_SOKET}", flush=True)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
