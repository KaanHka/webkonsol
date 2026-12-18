"""Passkey (WebAuthn) girişi: kayıt ve giriş doğrulaması, dış paket yok (yalnız `cryptography`).

- Kayıtta `attestation: "none"` istenir; tanık zinciri denetlenmez, yalnız açık anahtar saklanır.
- Her iki adımda: istemci verisinin türü, tek kullanımlık meydan okuma (2 dk), köken (https://<alan>),
  rpId özeti, kullanıcı varlığı (UP) ve kullanıcı doğrulaması (UV: parmak izi / yüz / PIN) zorunlu.
- Giriş "keşfedilebilir" anahtarla yapılır: kullanıcı adı yazılmaz, anahtar kimliğinden hesap bulunur.
- İmza sayacı geriye giderse (kopyalanmış anahtar belirtisi) giriş reddedilir.
- Desteklenen algoritmalar: ES256 (-7), EdDSA/Ed25519 (-8), RS256 (-257).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import struct
import threading
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa

ALGORITMALAR = (-7, -8, -257)
MEYDAN_SURESI = 120
EN_COK_BEKLEYEN = 256
EN_COK_ANAHTAR = 20
AD_UZUNLUK = 40
UP, UV, AT = 0x01, 0x04, 0x40


class PasskeyHatasi(Exception):
    pass


def b64u(veri: bytes) -> str:
    return base64.urlsafe_b64encode(veri).rstrip(b"=").decode("ascii")


def b64u_coz(metin) -> bytes:
    if not isinstance(metin, str) or len(metin) > 16384:
        raise PasskeyHatasi("bozuk veri")
    try:
        return base64.urlsafe_b64decode(metin + "=" * (-len(metin) % 4))
    except (ValueError, TypeError):
        raise PasskeyHatasi("bozuk veri") from None


# ---------------------------------------------------------------- CBOR (RFC 8949, WebAuthn'ın kullandığı kadarı)

def cbor_coz(veri: bytes, i: int = 0, derinlik: int = 0):
    """(değer, sonraki konum). Belirsiz uzunluk, etiket ve kayan nokta desteklenmez (WebAuthn kullanmaz)."""
    if derinlik > 16:
        raise PasskeyHatasi("CBOR çok derin")
    if i >= len(veri):
        raise PasskeyHatasi("CBOR kısa")
    bas = veri[i]
    tur, ek = bas >> 5, bas & 0x1F
    i += 1
    if ek < 24:
        n = ek
    elif ek in (24, 25, 26, 27):
        boy = 1 << (ek - 24)
        if i + boy > len(veri):
            raise PasskeyHatasi("CBOR kısa")
        n = int.from_bytes(veri[i:i + boy], "big")
        i += boy
    else:
        raise PasskeyHatasi("CBOR desteklenmiyor")
    if tur == 0:
        return n, i
    if tur == 1:
        return -1 - n, i
    if tur in (2, 3):
        if i + n > len(veri):
            raise PasskeyHatasi("CBOR kısa")
        parca = veri[i:i + n]
        return (parca if tur == 2 else parca.decode("utf-8")), i + n
    if tur == 4:
        if n > 1024:
            raise PasskeyHatasi("CBOR çok büyük")
        liste = []
        for _ in range(n):
            d, i = cbor_coz(veri, i, derinlik + 1)
            liste.append(d)
        return liste, i
    if tur == 5:
        if n > 1024:
            raise PasskeyHatasi("CBOR çok büyük")
        sozluk = {}
        for _ in range(n):
            a, i = cbor_coz(veri, i, derinlik + 1)
            d, i = cbor_coz(veri, i, derinlik + 1)
            if not isinstance(a, (int, str)):
                raise PasskeyHatasi("CBOR anahtarı")
            sozluk[a] = d
        return sozluk, i
    if tur == 7 and ek in (20, 21, 22):
        return {20: False, 21: True, 22: None}[ek], i
    raise PasskeyHatasi("CBOR desteklenmiyor")


# ---------------------------------------------------------------- COSE anahtarı → açık anahtar

def cose_anahtar(cose: dict):
    """(algoritma, cryptography açık anahtarı)."""
    kty, alg = cose.get(1), cose.get(3)
    try:
        if kty == 2 and alg == -7 and cose.get(-1) == 1:
            x, y = cose[-2], cose[-3]
            if not (isinstance(x, bytes) and isinstance(y, bytes) and len(x) == len(y) == 32):
                raise PasskeyHatasi("EC anahtarı bozuk")
            return alg, ec.EllipticCurvePublicNumbers(int.from_bytes(x, "big"), int.from_bytes(y, "big"),
                                                      ec.SECP256R1()).public_key()
        if kty == 1 and alg == -8 and cose.get(-1) == 6:
            return alg, ed25519.Ed25519PublicKey.from_public_bytes(cose[-2])
        if kty == 3 and alg == -257:
            n, e = int.from_bytes(cose[-1], "big"), int.from_bytes(cose[-2], "big")
            if n.bit_length() < 2048:
                raise PasskeyHatasi("RSA anahtarı kısa")
            return alg, rsa.RSAPublicNumbers(e, n).public_key()
    except (KeyError, TypeError, ValueError):
        raise PasskeyHatasi("anahtar bozuk") from None
    raise PasskeyHatasi("desteklenmeyen anahtar türü")


def anahtar_der(acik) -> str:
    return b64u(acik.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo))


def imza_dogru(alg: int, der_b64: str, imza: bytes, veri: bytes) -> bool:
    try:
        acik = serialization.load_der_public_key(b64u_coz(der_b64))
        if alg == -7 and isinstance(acik, ec.EllipticCurvePublicKey):
            acik.verify(imza, veri, ec.ECDSA(hashes.SHA256()))
        elif alg == -8 and isinstance(acik, ed25519.Ed25519PublicKey):
            acik.verify(imza, veri)
        elif alg == -257 and isinstance(acik, rsa.RSAPublicKey):
            acik.verify(imza, veri, padding.PKCS1v15(), hashes.SHA256())
        else:
            return False
        return True
    except (InvalidSignature, ValueError, TypeError, PasskeyHatasi):
        return False


# ---------------------------------------------------------------- meydan okumalar (bellekte, tek kullanımlık)

class Meydanlar:
    def __init__(self, sure: int = MEYDAN_SURESI):
        self.sure = sure
        self._kilit = threading.Lock()
        self._bekleyen: dict[str, tuple[float, str, str | None]] = {}   # meydan → (bitiş, tür, kullanıcı)

    def yeni(self, tur: str, kullanici: str | None = None) -> str:
        m = b64u(os.urandom(32))
        simdi = time.time()
        with self._kilit:
            for k in [k for k, v in self._bekleyen.items() if v[0] < simdi]:
                del self._bekleyen[k]
            while len(self._bekleyen) >= EN_COK_BEKLEYEN:          # taşmada en eskisi düşer
                del self._bekleyen[min(self._bekleyen, key=lambda k: self._bekleyen[k][0])]
            self._bekleyen[m] = (simdi + self.sure, tur, kullanici)
        return m

    def kullan(self, meydan: str, tur: str, kullanici: str | None = None) -> bool:
        with self._kilit:
            v = self._bekleyen.pop(meydan, None) if isinstance(meydan, str) else None
        return bool(v and v[0] >= time.time() and v[1] == tur and v[2] == kullanici)


# ---------------------------------------------------------------- ortak denetimler

def _istemci_verisi(cdj: bytes, tur: str, koken: str) -> str:
    try:
        c = json.loads(cdj)
    except ValueError:
        raise PasskeyHatasi("istemci verisi bozuk") from None
    if not isinstance(c, dict) or c.get("type") != tur:
        raise PasskeyHatasi("istemci verisi türü yanlış")
    if c.get("origin") != koken:
        raise PasskeyHatasi("köken uyuşmuyor")
    if c.get("crossOrigin") is True:
        raise PasskeyHatasi("çapraz köken")
    meydan = c.get("challenge")
    if not isinstance(meydan, str):
        raise PasskeyHatasi("meydan okuma yok")
    return meydan


def _kimlik_verisi(ad: bytes, rp_id: str, at_gerekli: bool) -> tuple[int, int, bytes]:
    if len(ad) < 37:
        raise PasskeyHatasi("kimlik verisi kısa")
    if not hmac.compare_digest(ad[:32], hashlib.sha256(rp_id.encode()).digest()):
        raise PasskeyHatasi("rpId uyuşmuyor")
    bayrak, sayac = ad[32], struct.unpack(">I", ad[33:37])[0]
    if not bayrak & UP:
        raise PasskeyHatasi("kullanıcı onayı yok")
    if not bayrak & UV:
        raise PasskeyHatasi("kullanıcı doğrulaması (parmak izi / PIN) yok")
    if at_gerekli and not bayrak & AT:
        raise PasskeyHatasi("anahtar verisi yok")
    return bayrak, sayac, ad[37:]


# ---------------------------------------------------------------- kayıt

def kayit_secenekleri(meydan: str, rp_id: str, kullanici: str, kullanici_kimlik: str, mevcut: list[dict]) -> dict:
    return {
        "challenge": meydan, "rp": {"id": rp_id, "name": "Webkonsol"},
        "user": {"id": kullanici_kimlik, "name": kullanici, "displayName": kullanici},
        "pubKeyCredParams": [{"type": "public-key", "alg": a} for a in ALGORITMALAR],
        "authenticatorSelection": {"residentKey": "required", "requireResidentKey": True, "userVerification": "required"},
        "excludeCredentials": [{"type": "public-key", "id": p["id"]} for p in mevcut],
        "attestation": "none", "timeout": MEYDAN_SURESI * 1000,
    }


def kayit_dogrula(veri: dict, rp_id: str, koken: str, meydan_tamam) -> dict:
    """veri: {clientDataJSON, attestationObject} (base64url). meydan_tamam(meydan) -> bool.
    Dönen: saklanacak kayıt {id, alg, anahtar, sayac}."""
    cdj = b64u_coz(veri.get("clientDataJSON"))
    meydan = _istemci_verisi(cdj, "webauthn.create", koken)
    if not meydan_tamam(meydan):
        raise PasskeyHatasi("meydan okuma geçersiz ya da süresi dolmuş")
    ao, son = cbor_coz(b64u_coz(veri.get("attestationObject")))
    if not isinstance(ao, dict) or not isinstance(ao.get("authData"), bytes):
        raise PasskeyHatasi("tanık nesnesi bozuk")
    _, sayac, kalan = _kimlik_verisi(ao["authData"], rp_id, at_gerekli=True)
    if len(kalan) < 18:
        raise PasskeyHatasi("anahtar verisi kısa")
    boy = struct.unpack(">H", kalan[16:18])[0]
    if boy < 16 or boy > 1023 or len(kalan) < 18 + boy:
        raise PasskeyHatasi("anahtar kimliği bozuk")
    kimlik = kalan[18:18 + boy]
    cose, _ = cbor_coz(kalan[18 + boy:])
    if not isinstance(cose, dict):
        raise PasskeyHatasi("anahtar bozuk")
    alg, acik = cose_anahtar(cose)
    return {"id": b64u(kimlik), "alg": alg, "anahtar": anahtar_der(acik), "sayac": sayac}


# ---------------------------------------------------------------- giriş

def giris_secenekleri(meydan: str, rp_id: str) -> dict:
    return {"challenge": meydan, "rpId": rp_id, "userVerification": "required", "allowCredentials": [],
            "timeout": MEYDAN_SURESI * 1000}


def giris_dogrula(veri: dict, kayit: dict, rp_id: str, koken: str, meydan_tamam) -> int:
    """veri: {clientDataJSON, authenticatorData, signature} (base64url); kayit: saklanan passkey.
    Dönen: yeni imza sayacı."""
    cdj = b64u_coz(veri.get("clientDataJSON"))
    meydan = _istemci_verisi(cdj, "webauthn.get", koken)
    if not meydan_tamam(meydan):
        raise PasskeyHatasi("meydan okuma geçersiz ya da süresi dolmuş")
    ad = b64u_coz(veri.get("authenticatorData"))
    _, sayac, _ = _kimlik_verisi(ad, rp_id, at_gerekli=False)
    if not imza_dogru(int(kayit.get("alg", 0)), kayit.get("anahtar", ""), b64u_coz(veri.get("signature")),
                      ad + hashlib.sha256(cdj).digest()):
        raise PasskeyHatasi("imza doğrulanamadı")
    eski = int(kayit.get("sayac", 0))
    if (sayac or eski) and sayac <= eski:
        raise PasskeyHatasi("imza sayacı geriye gitti")
    return sayac


def ad_temizle(ad) -> str:
    ad = " ".join(str(ad or "").split())[:AD_UZUNLUK]
    return ad or "Cihaz"
