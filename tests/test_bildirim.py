"""bildirim.py: RFC 8291 örneği, abone denetimi, VAPID imzası, neyin bildirildiği (ağ yok)."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

os.environ.pop("WEBKONSOL_SOHBET", None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature  # noqa: E402

import bildirim  # noqa: E402
from passkey import b64u, b64u_coz  # noqa: E402

P256DH = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
AUTH = "BTBZMqHH6r4Tts7J_aSIgg"


def abonelik(adres="https://web.push.apple.com/abc"):
    return {"endpoint": adres, "keys": {"p256dh": P256DH, "auth": AUTH}}


class BildirimTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.yol = Path(d.name) / "bildirim.json"
        self.b = bildirim.Bildirim(self.yol, "webkonsol.test")
        self.giden, self.yanit = [], (201, "")
        self.b._post = lambda adres, govde, b: (self.giden.append((adres, govde, b)), self.yanit)[1]

    def test_rfc8291_ornegi(self):
        ozel = ec.derive_private_key(int.from_bytes(b64u_coz("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"), "big"), ec.SECP256R1())
        self.assertEqual(b64u(bildirim.sifrele(b"When I grow up, I want to be a watermelon", b64u_coz(P256DH), b64u_coz(AUTH), ozel,
                                               b64u_coz("DGv6ra1nlYgDCS1FRnbzlw"))),
                         "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_"
                         "yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")

    def test_yalniz_bilinen_push_sunuculari(self):
        for kotu in ("http://web.push.apple.com/a", "https://127.0.0.1/a", "https://push.apple.com.kotu.com/a", "https://kotupush.apple.com/a",
                     "https://web.push.apple.com:8443/a", "https://web.push.apple.com@kotu.com/a", "https://web.push.apple.com/a\r\nX: 1", None):
            with self.assertRaises(bildirim.BildirimHatasi, msg=kotu):
                self.b.ekle(abonelik(kotu), "x")
        with self.assertRaises(bildirim.BildirimHatasi):
            self.b.ekle({"endpoint": "https://web.push.apple.com/a", "keys": {"p256dh": "AAAA", "auth": AUTH}}, "x")
        self.b.ekle(abonelik("https://fcm.googleapis.com/fcm/send/x"), "Chrome")
        self.assertEqual(len(self.b.liste()), 1)

    def test_gonderim_imza_ve_gecersiz_cihaz(self):
        kimlik = self.b.ekle(abonelik(), "iPhone")["id"]
        self.assertEqual(self.b.ekle(abonelik(), "iPhone")["id"], kimlik)            # aynı cihaz iki kez eklenmez
        self.assertEqual(self.b.yolla("Ad", "**kalın** metin", "/sohbet"), "")
        _, govde, b = self.giden[0]
        self.assertNotIn("metin".encode(), govde)
        t, k = b["Authorization"].removeprefix("vapid t=").split(", k=")
        bas, yuk, imza = t.split(".")
        ham = b64u_coz(imza)
        acik = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b64u_coz(k))
        acik.verify(encode_dss_signature(int.from_bytes(ham[:32], "big"), int.from_bytes(ham[32:], "big")), f"{bas}.{yuk}".encode(),
                    ec.ECDSA(hashes.SHA256()))
        yuk = json.loads(b64u_coz(yuk))
        self.assertEqual((yuk["aud"], yuk["sub"]), ("https://web.push.apple.com", "https://webkonsol.test"))
        self.assertLess(yuk["exp"], time.time() + 86400)
        self.assertEqual(oct(self.yol.stat().st_mode & 0o777), "0o600")
        self.assertEqual(bildirim.Bildirim(self.yol, "x").acik_anahtar(), k)          # anahtar yeniden başlayınca aynı
        self.assertNotIn("adres", self.b.liste()[0])
        self.yanit = (500, "bozuk")
        self.assertIn("500", self.b.yolla("a", "b", "/"))
        self.assertEqual(len(self.b.liste()), 1)
        self.yanit = (410, "")
        self.b.yolla("a", "b", "/")
        self.assertEqual(self.b.liste(), [])

    def test_hangi_yanit_bildirilir(self):
        gelen = []
        self.b.gonder = lambda *a: gelen.append(a)
        s = {"id": "aabbccdd", "ad": "İş", "tur": [{"rol": "claude", "metin": "tamam"}]}
        self.b.sohbet_bitti(s, "web", {"not": ""})
        self.assertEqual(gelen, [("Ajan · İş", "tamam", "/sohbet#aabbccdd", "sohbet-aabbccdd")])
        self.b.sohbet_bitti({**s, "hesap": "wk-ali"}, "web", {"not": ""})              # üye hesabı
        self.b.sohbet_bitti(s, "web", {"not": "Yanıt kullanıcı tarafından durduruldu."})
        self.b.bakis("aabbccdd", "t1", True)
        self.b.sohbet_bitti(s, "web", {"not": ""})                                     # ekranda açık
        self.assertEqual(len(gelen), 1)
        self.b.bakis("aabbccdd", "t1", False)
        self.b.sohbet_bitti(s, "web", {"not": ""})
        self.assertEqual(len(gelen), 2)

    def test_pano_olaylari(self):
        gelen = []
        self.b.gonder = lambda *a: gelen.append(a[0])
        eski, kart = bildirim.pano.oku, {"id": 5, "baslik": "K", "durum": "test"}
        bildirim.pano.oku = lambda *a: {"kartlar": [kart]}
        self.addCleanup(setattr, bildirim.pano, "oku", eski)
        self.b.pano_olayi({"tur": "durum", "kart": 5, "yazan": "web"})                 # kullanıcının kendi işlemi
        self.b.pano_olayi({"tur": "durum", "kart": 5, "yazan": "Claude-gorev"})
        kart["durum"] = "yapiliyor"
        self.b.pano_olayi({"tur": "durum", "kart": 5, "yazan": "Claude-gorev"})
        self.assertEqual(gelen, ["Denemen bekleniyor · #5"])


if __name__ == "__main__":
    unittest.main()
