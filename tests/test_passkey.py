"""Passkey: CBOR/COSE çözümü ve giris.py uçları, yazılımla taklit edilen bir authenticator ile."""
import hashlib
import json
import os
import struct
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_giris as tg  # noqa: E402  (geçici ayar/veri ve sunucu kurulumu)
import passkey as pk  # noqa: E402
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec, ed25519  # noqa: E402

RP = "webkonsol.test"
KOKEN = "https://webkonsol.test"


def cbor(d) -> bytes:
    """Testler için küçük CBOR kodlayıcı."""
    def bas(tur, n):
        if n < 24:
            return bytes([tur << 5 | n])
        for ek, boy in ((24, 1), (25, 2), (26, 4), (27, 8)):
            if n < 1 << (8 * boy):
                return bytes([tur << 5 | ek]) + n.to_bytes(boy, "big")
    if isinstance(d, bool):
        return bytes([0xF5 if d else 0xF4])
    if isinstance(d, int):
        return bas(0, d) if d >= 0 else bas(1, -1 - d)
    if isinstance(d, bytes):
        return bas(2, len(d)) + d
    if isinstance(d, str):
        b = d.encode()
        return bas(3, len(b)) + b
    if isinstance(d, list):
        return bas(4, len(d)) + b"".join(cbor(x) for x in d)
    if isinstance(d, dict):
        return bas(5, len(d)) + b"".join(cbor(k) + cbor(v) for k, v in d.items())
    raise TypeError(d)


class Cihaz:
    """Yazılım authenticator'ı (ES256 ya da Ed25519)."""

    def __init__(self, tur="es256", rp=RP):
        self.tur, self.rp = tur, rp
        self.kimlik = os.urandom(32)
        self.sayac = 0
        if tur == "es256":
            self.gizli = ec.generate_private_key(ec.SECP256R1())
            n = self.gizli.public_key().public_numbers()
            self.cose = {1: 2, 3: -7, -1: 1, -2: n.x.to_bytes(32, "big"), -3: n.y.to_bytes(32, "big")}
        else:
            self.gizli = ed25519.Ed25519PrivateKey.generate()
            from cryptography.hazmat.primitives import serialization as s
            self.cose = {1: 1, 3: -8, -1: 6, -2: self.gizli.public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw)}

    def _ad(self, bayrak, ek=b""):
        self.sayac += 1
        return hashlib.sha256(self.rp.encode()).digest() + bytes([bayrak]) + struct.pack(">I", self.sayac) + ek

    def olustur(self, meydan, koken=KOKEN, bayrak=0x45):
        cdj = json.dumps({"type": "webauthn.create", "challenge": meydan, "origin": koken}).encode()
        ek = bytes(16) + struct.pack(">H", len(self.kimlik)) + self.kimlik + cbor(self.cose)
        ao = cbor({"fmt": "none", "attStmt": {}, "authData": self._ad(bayrak, ek)})
        return {"clientDataJSON": pk.b64u(cdj), "attestationObject": pk.b64u(ao)}

    def imzala(self, meydan, koken=KOKEN, bayrak=0x05, sayac=None):
        cdj = json.dumps({"type": "webauthn.get", "challenge": meydan, "origin": koken}).encode()
        ad = self._ad(bayrak)
        if sayac is not None:
            ad = ad[:33] + struct.pack(">I", sayac)
        veri = ad + hashlib.sha256(cdj).digest()
        imza = self.gizli.sign(veri, ec.ECDSA(hashes.SHA256())) if self.tur == "es256" else self.gizli.sign(veri)
        return {"id": pk.b64u(self.kimlik), "clientDataJSON": pk.b64u(cdj), "authenticatorData": pk.b64u(ad),
                "signature": pk.b64u(imza)}


class ModulTest(unittest.TestCase):
    def kaydet(self, cihaz, **kw):
        m = pk.Meydanlar()
        meydan = m.yeni("kayit", "a")
        return pk.kayit_dogrula(cihaz.olustur(meydan, **kw), RP, KOKEN, lambda x: m.kullan(x, "kayit", "a"))

    def giris(self, cihaz, kayit, **kw):
        m = pk.Meydanlar()
        meydan = m.yeni("giris")
        return pk.giris_dogrula(cihaz.imzala(meydan, **kw), kayit, RP, KOKEN, lambda x: m.kullan(x, "giris"))

    def test_es256_ve_ed25519(self):
        for tur in ("es256", "ed25519"):
            c = Cihaz(tur)
            k = self.kaydet(c)
            self.assertEqual(k["id"], pk.b64u(c.kimlik))
            self.assertEqual(self.giris(c, k), c.sayac)

    def test_yanlis_koken_rp_bayrak(self):
        c = Cihaz()
        with self.assertRaises(pk.PasskeyHatasi):
            self.kaydet(c, koken="https://kotu.test")
        with self.assertRaises(pk.PasskeyHatasi):
            self.kaydet(Cihaz(rp="kotu.test"))
        with self.assertRaises(pk.PasskeyHatasi):
            self.kaydet(c, bayrak=0x41)              # UV yok
        k = self.kaydet(c)
        with self.assertRaises(pk.PasskeyHatasi):
            self.giris(c, k, bayrak=0x01)            # UV yok
        with self.assertRaises(pk.PasskeyHatasi):
            self.giris(c, k, koken="https://kotu.test")

    def test_baska_anahtar_ve_sayac(self):
        c, d = Cihaz(), Cihaz()
        k = self.kaydet(c)
        with self.assertRaises(pk.PasskeyHatasi):
            self.giris(d, k)                         # başka anahtarın imzası
        k["sayac"] = 50
        with self.assertRaises(pk.PasskeyHatasi):
            self.giris(c, k, sayac=10)               # sayaç geriye gitti

    def test_meydan_tek_kullanimlik_ve_sureli(self):
        m = pk.Meydanlar(sure=1)
        x = m.yeni("giris")
        self.assertFalse(m.kullan(x, "kayit"))       # tür yanlış: harcanır
        self.assertFalse(m.kullan(x, "giris"))
        y = m.yeni("kayit", "a")
        self.assertFalse(m.kullan(y, "kayit", "b"))
        z = m.yeni("giris")
        time.sleep(1.1)
        self.assertFalse(m.kullan(z, "giris"))

    def test_bozuk_cbor(self):
        for veri in (b"", b"\x5f", b"\xa1", b"\x9b" + b"\xff" * 8):
            with self.assertRaises(pk.PasskeyHatasi):
                pk.cbor_coz(veri)


class UcTest(tg.GirisTest):
    """giris.py uçları (GirisTest'in sunucusunu kullanır; onun testleri burada yeniden koşmaz)."""

    @classmethod
    def setUpClass(cls):
        import shutil                                               # GirisTest önce koşup geçici dizini silmiş olabilir
        tg.GECICI.mkdir(exist_ok=True)
        shutil.rmtree(tg.GECICI / "veri", ignore_errors=True)
        (tg.GECICI / "ttyd.sock").unlink(missing_ok=True)
        super().setUpClass()

    def json_istek(self, yol, govde, cerez=None, ip="203.0.113.40"):
        b = {"Content-Type": "application/json", "Origin": KOKEN}
        if cerez:
            b["Cookie"] = cerez
        y, veri = self.istek("POST", tg.KOK + yol, json.dumps(govde), b, ip)
        return y, json.loads(veri or b"{}")

    def ekle(self, cerez, cihaz, ad="Telefon"):
        self.sunucu.ayar.degistir(lambda v: v["totp"].__setitem__("son_adim", -1))
        y, j = self.json_istek("/passkey/kayit-secenek", {"kod": self.kod()}, cerez)
        self.assertEqual(y.status, 200, j)
        s = j["secenek"]
        self.assertEqual((s["rp"]["id"], s["authenticatorSelection"]["userVerification"]), (RP, "required"))
        return self.json_istek("/passkey/kayit", {"ad": ad, **cihaz.olustur(s["challenge"])}, cerez)

    def passkey_giris(self, cihaz, ip="203.0.113.41", **kw):
        y, j = self.json_istek("/passkey/giris-secenek", {}, ip=ip)
        self.assertEqual(y.status, 200)
        return self.json_istek("/passkey/giris", cihaz.imzala(j["secenek"]["challenge"], **kw), ip=ip)

    def test_tam_akis_birden_cok_cihaz(self):
        self.sunucu.ayar.degistir(lambda v: v.pop("passkeyler", None))
        cerez = self.oturum_cerezi()
        y, veri = self.istek("GET", tg.KOK + "/guvenlik", basliklar={"Cookie": cerez})
        self.assertEqual(y.status, 200)
        self.assertIn("Passkey", veri.decode())
        telefon, laptop = Cihaz(), Cihaz("ed25519")
        y, j = self.ekle(cerez, telefon, "Telefon")
        self.assertEqual(y.status, 200, j)
        y, j = self.ekle(cerez, laptop, "Laptop")
        self.assertEqual([p["ad"] for p in j["passkeyler"]], ["Telefon", "Laptop"])
        y, j = self.ekle(cerez, telefon, "Tekrar")                 # aynı anahtar ikinci kez eklenmez
        self.assertEqual(y.status, 400)
        for cihaz in (telefon, laptop):
            y, j = self.passkey_giris(cihaz)
            self.assertEqual(y.status, 200, j)
            self.assertEqual(j["git"], tg.KOK + "/sohbet")
            yeni = y.getheader("Set-Cookie").split(";")[0]
            y, _ = self.istek("GET", tg.KOK + "/oturumlar", basliklar={"Cookie": yeni})
            self.assertEqual(y.status, 200)
        # silinen cihaz giremez, öteki girer
        y, j = self.json_istek("/passkey/sil", {"id": pk.b64u(telefon.kimlik)}, cerez)
        self.assertEqual([p["ad"] for p in j["passkeyler"]], ["Laptop"])
        y, _ = self.passkey_giris(telefon, ip="203.0.113.42")
        self.assertEqual(y.status, 401)
        y, _ = self.passkey_giris(laptop, ip="203.0.113.43")
        self.assertEqual(y.status, 200)

    def test_ekleme_kod_ve_oturum_ister(self):
        y, _ = self.json_istek("/passkey/kayit-secenek", {"kod": self.kod()})
        self.assertEqual(y.status, 401)
        cerez = self.oturum_cerezi()
        y, j = self.json_istek("/passkey/kayit-secenek", {"kod": "000000"}, cerez, ip="203.0.113.44")
        self.assertEqual(y.status, 400)
        y, j = self.json_istek("/passkey/kayit", {"ad": "x", **Cihaz().olustur(pk.b64u(os.urandom(32)))}, cerez)
        self.assertEqual(y.status, 400)                                 # sunucunun vermediği meydan okuma

    def test_hatali_giris_kilide_sayilir(self):
        ip = "203.0.113.45"
        for _ in range(3):
            y, _ = self.passkey_giris(Cihaz(), ip=ip)                  # kayıtsız anahtar
        self.assertEqual(y.status, 429)
        y, _ = self.json_istek("/passkey/giris-secenek", {}, ip=ip)
        self.assertEqual(y.status, 429)


for ad in [a for a in dir(tg.GirisTest) if a.startswith("test_") and a not in UcTest.__dict__]:
    setattr(UcTest, ad, None)                                       # miras testleri burada yeniden koşmasın


if __name__ == "__main__":
    unittest.main()
