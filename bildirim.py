"""Telefon bildirimi (Web Push): abone cihazlar, VAPID anahtarı, RFC 8291 şifreleme ve gönderim.

Yalnız yönetici hesabına çalışır. İçerik cihazın anahtarıyla şifrelenir; aradaki Apple/Google/Mozilla sunucusu okuyamaz.
Dosya (VERI/bildirim.json, 600): {"vapid": özel anahtar (DER, b64u), "aboneler": [...]}.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import secrets
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import guvenlik as g
import pano
import rutin
from passkey import b64u, b64u_coz

# Sunucu yalnız tarayıcıların bilinen push adreslerine bağlanır (abone kaydıyla başka yere istek attırılamasın)
SUNUCULAR = re.compile(r"(?:[a-z0-9-]+\.)*(?:push\.apple\.com|fcm\.googleapis\.com|push\.services\.mozilla\.com|notify\.windows\.com)")
CIHAZ_SINIRI = 10
BAKIS_SURESI = 70          # sn; görünür sohbet sekmesi 45 sn'de bir haber verir
METIN_SINIRI = 400


class BildirimHatasi(ValueError):
    pass


def _nokta(acik) -> bytes:
    return acik.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def _hkdf(tuz: bytes, girdi: bytes, bilgi: bytes, n: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=n, salt=tuz, info=bilgi).derive(girdi)


def sifrele(metin: bytes, p256dh: bytes, auth: bytes, ozel=None, tuz: bytes | None = None) -> bytes:
    """RFC 8291 (aes128gcm) gövdesi. `ozel` ve `tuz` yalnız testte verilir."""
    ozel = ozel or ec.generate_private_key(ec.SECP256R1())
    tuz = tuz or os.urandom(16)
    biz = _nokta(ozel.public_key())
    ortak = ozel.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), p256dh))
    ikm = _hkdf(auth, ortak, b"WebPush: info\0" + p256dh + biz, 32)
    anahtar = _hkdf(tuz, ikm, b"Content-Encoding: aes128gcm\0", 16)
    nonce = _hkdf(tuz, ikm, b"Content-Encoding: nonce\0", 12)
    return tuz + (4096).to_bytes(4, "big") + bytes([len(biz)]) + biz + AESGCM(anahtar).encrypt(nonce, metin + b"\x02", None)


def duz_metin(metin: str) -> str:
    """Bildirimde markdown işareti görünmesin."""
    metin = re.sub(r"```.*?(?:```|$)", " ", metin, flags=re.S)
    metin = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", metin)
    metin = re.sub(r"^\s*(?:#+|>|[-*])\s+", "", metin, flags=re.M)
    metin = " ".join(re.sub(r"\*\*|__|`", "", metin).split())
    return metin if len(metin) <= METIN_SINIRI else metin[:METIN_SINIRI - 1] + "…"


class Bildirim:
    def __init__(self, yol: Path, alan: str, acik=lambda: True):
        self.yol, self.alan, self.acik = Path(yol), alan, acik
        self._kilit = threading.Lock()
        self.veri = g.json_oku(self.yol, {})
        self._bakan: dict[tuple[str, str], float] = {}         # (sohbet, sekme) → son görünür an

    # ------------------------------------------------ anahtar ve aboneler

    def _ozel(self):
        with self._kilit:
            if not self.veri.get("vapid"):
                yeni = ec.generate_private_key(ec.SECP256R1())
                self.veri["vapid"] = b64u(yeni.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
                                                             serialization.NoEncryption()))
                g.json_yaz(self.yol, self.veri)
            return serialization.load_der_private_key(b64u_coz(self.veri["vapid"]), None)

    def acik_anahtar(self) -> str:
        return b64u(_nokta(self._ozel().public_key()))

    def liste(self) -> list[dict]:
        with self._kilit:
            return [{k: a.get(k) for k in ("id", "cihaz", "eklendi", "son", "hata")} for a in self.veri.get("aboneler", [])]

    def ekle(self, abonelik, cihaz: str) -> dict:
        try:
            adres = abonelik["endpoint"]
            p256dh, auth = b64u_coz(abonelik["keys"]["p256dh"]), b64u_coz(abonelik["keys"]["auth"])
            u = urlsplit(adres)
            uygun = (u.scheme == "https" and len(adres) <= 2000 and adres.isascii() and adres.isprintable() and " " not in adres
                     and u.port in (None, 443) and SUNUCULAR.fullmatch(u.hostname or "") and len(auth) == 16)
            ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), p256dh)
        except Exception:
            uygun = False
        if not uygun:
            raise BildirimHatasi("Geçersiz bildirim kaydı.")
        with self._kilit:
            aboneler = self.veri.setdefault("aboneler", [])
            eski = next((a for a in aboneler if a["adres"] == adres), None)
            if not eski and len(aboneler) >= CIHAZ_SINIRI:
                raise BildirimHatasi(f"En çok {CIHAZ_SINIRI} cihaz olabilir; önce birini kaldır.")
            yeni = {"id": eski["id"] if eski else secrets.token_hex(4), "adres": adres, "p256dh": b64u(p256dh), "auth": b64u(auth),
                    "cihaz": " ".join(str(cihaz or "").split())[:60] or "Cihaz", "eklendi": eski["eklendi"] if eski else time.time()}
            self.veri["aboneler"] = [a for a in aboneler if a is not eski] + [yeni]
            g.json_yaz(self.yol, self.veri)
        return {"id": yeni["id"]}

    def sil(self, kimlik) -> None:
        with self._kilit:
            self.veri["aboneler"] = [a for a in self.veri.get("aboneler", []) if a["id"] != kimlik]
            g.json_yaz(self.yol, self.veri)

    # ------------------------------------------------ gönderim

    def _yetki(self, adres: str) -> str:
        u, ozel = urlsplit(adres), self._ozel()
        parca = lambda v: b64u(json.dumps(v, separators=(",", ":")).encode())
        govde = parca({"typ": "JWT", "alg": "ES256"}) + "." + parca(
            {"aud": f"https://{u.hostname}", "exp": int(time.time()) + 12 * 3600, "sub": f"https://{self.alan}"})
        r, s = decode_dss_signature(ozel.sign(govde.encode(), ec.ECDSA(hashes.SHA256())))
        return f"vapid t={govde}.{b64u(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={b64u(_nokta(ozel.public_key()))}"

    def _post(self, adres: str, govde: bytes, basliklar: dict) -> tuple[int, str]:
        """Yönlendirme izlenmez."""
        u = urlsplit(adres)
        c = http.client.HTTPSConnection(u.hostname, timeout=15)
        try:
            c.request("POST", u.path + (f"?{u.query}" if u.query else ""), body=govde, headers=basliklar)
            y = c.getresponse()
            return y.status, y.read(500).decode("utf-8", "replace")
        finally:
            c.close()

    def yolla(self, baslik: str, metin: str, yol: str, etiket: str = "", yalniz: str | None = None) -> str:
        """Cihazlara şimdi gönderir (bekler). Dönen: son hata metni, yoksa boş."""
        with self._kilit:
            hedefler = [dict(a) for a in self.veri.get("aboneler", []) if yalniz in (None, a["id"])]
        icerik = json.dumps({"baslik": baslik[:120], "metin": duz_metin(metin), "yol": yol, "etiket": etiket}, ensure_ascii=False).encode()
        son_hata = ""
        for a in hedefler:
            hata, kod = "", 0
            try:
                kod, yanit = self._post(a["adres"], sifrele(icerik, b64u_coz(a["p256dh"]), b64u_coz(a["auth"])),
                                        {"Authorization": self._yetki(a["adres"]), "Content-Encoding": "aes128gcm",
                                         "Content-Type": "application/octet-stream", "TTL": "86400", "Urgency": "high"})
                if not 200 <= kod < 300:
                    hata = "Cihazın kaydı geçersiz olmuş; bildirimi yeniden aç." if kod in (404, 410) else f"Gönderilemedi ({kod}): {yanit[:120]}"
            except (OSError, http.client.HTTPException) as h:
                hata = f"Gönderilemedi: {type(h).__name__}"
            if hata:
                print(f"bildirim: {urlsplit(a['adres']).hostname}: {hata}", file=sys.stderr, flush=True)
            son_hata = hata or son_hata
            with self._kilit:
                if kod in (404, 410):                  # uygulama silinmiş ya da izin kapatılmış
                    self.veri["aboneler"] = [x for x in self.veri["aboneler"] if x["adres"] != a["adres"]]
                for x in self.veri["aboneler"]:
                    if x["id"] == a["id"]:
                        x["hata"] = hata
                        if not hata:
                            x["son"] = time.time()
                g.json_yaz(self.yol, self.veri)
        return son_hata

    def gonder(self, baslik: str, metin: str, yol: str, etiket: str = "") -> None:
        if self.veri.get("aboneler") and self.acik():
            threading.Thread(target=self.yolla, args=(baslik, metin, yol, etiket), daemon=True).start()

    # ------------------------------------------------ neyi bildireceğiz

    def bakis(self, sid: str, sekme: str, gorunur: bool) -> None:
        """Sohbet sayfası: bu sohbet şu an ekranda mı. Bakılan sohbetin bildirimi gönderilmez."""
        an = time.time()
        with self._kilit:
            self._bakan = {k: t for k, t in self._bakan.items() if an - t < BAKIS_SURESI and k[1] != sekme}
            if gorunur:
                self._bakan[(sid, sekme)] = an

    def bakiliyor(self, sid: str | None) -> bool:
        an = time.time()
        with self._kilit:
            return any(k[0] == sid and an - t < BAKIS_SURESI for k, t in self._bakan.items())

    def sohbet_bitti(self, s: dict, kaynak: str, olay: dict) -> None:
        if s.get("hesap") or self.bakiliyor(s["id"]) or "kullanıcı tarafından durduruldu" in (olay.get("not") or ""):
            return
        yanit = [m["metin"] for m in s["tur"] if m["rol"] == "claude" and m.get("metin")]
        if kaynak == "rutin" and s.get("sessiz") and yanit and not olay.get("not") and yanit[-1].lstrip().startswith(rutin.SORUN_YOK):
            return
        if yanit or olay.get("not"):
            self.gonder(f"Ajan · {s['ad']}", olay.get("not") or yanit[-1], f"/sohbet#{s['id']}", f"sohbet-{s['id']}")

    def pano_olayi(self, o: dict) -> None:
        """Ajanın kartı Karar, Test ya da Bitti'ye çekmesi (kullanıcının kendi işlemleri bildirilmez)."""
        if not str(o.get("yazan", "")).startswith("Claude") or o.get("tur") not in ("ekle", "durum"):
            return
        kart = next((k for k in pano.oku()["kartlar"] if k["id"] == o.get("kart")), None)
        ne = {"karar": "Karar bekleniyor", "test": "Denemen bekleniyor", "bitti": "İş tamamlandı"}.get((kart or {}).get("durum"))
        if not ne or (o["tur"] == "ekle" and kart["durum"] != "karar") or self.bakiliyor(kart.get("sohbet")):
            return
        self.gonder(f"{ne} · #{kart['id']}", kart["baslik"], f"/karar?k={kart['id']}" if kart["durum"] == "karar" else f"/pano#{kart['id']}", f"kart-{kart['id']}")

    def pano_dongusu(self) -> None:
        yol = pano.yollar().olay
        ofset = yol.stat().st_size if yol.exists() else 0
        while True:
            time.sleep(3)
            try:
                boyut = yol.stat().st_size if yol.exists() else 0
                if boyut <= ofset:
                    ofset = boyut                      # kırpılmışsa baştan değil, sonundan sür
                    continue
                with open(yol, "rb") as f:
                    f.seek(ofset)
                    ham = f.read()
                son = ham.rfind(b"\n") + 1
                ofset += son
                olaylar = {}                           # aynı kartın art arda değişiklikleri tek bildirim
                for satir in ham[:son].splitlines():
                    o = json.loads(satir)
                    if o.get("tur") in ("ekle", "durum"):
                        olaylar[o.get("kart")] = o
                for o in olaylar.values():
                    self.pano_olayi(o)
            except Exception as hata:  # döngü ölmesin
                print(f"bildirim: pano olayları: {hata!r}", file=sys.stderr, flush=True)

    def baslat(self) -> None:
        threading.Thread(target=self.pano_dongusu, daemon=True, name="bildirim-pano").start()
