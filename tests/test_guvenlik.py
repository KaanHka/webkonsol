import base64
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import guvenlik as g  # noqa: E402

RFC_ANAHTAR = base64.b32encode(b"12345678901234567890").decode()   # RFC 6238 ek B, SHA1


class TotpTest(unittest.TestCase):
    def test_rfc6238_ornekleri(self):
        # RFC 6238 8 haneli değerlerin son 6 hanesi
        for zaman, kod in ((59, "287082"), (1111111109, "081804"), (1111111111, "050471"),
                           (1234567890, "005924"), (2000000000, "279037"), (20000000000, "353130")):
            self.assertEqual(g.totp_kod(RFC_ANAHTAR, zaman // 30), kod)

    def test_pencere_ve_tekrar(self):
        simdi = 1_700_000_000
        adim = simdi // 30
        kod = g.totp_kod(RFC_ANAHTAR, adim)
        self.assertEqual(g.totp_dogrula(RFC_ANAHTAR, kod, simdi), adim)
        self.assertEqual(g.totp_dogrula(RFC_ANAHTAR, kod[:3] + " " + kod[3:], simdi), adim)   # boşluk olur
        self.assertEqual(g.totp_dogrula(RFC_ANAHTAR, kod, simdi + 30), adim)                 # 30 sn kayma
        self.assertIsNone(g.totp_dogrula(RFC_ANAHTAR, kod, simdi + 90))                      # çok eski
        self.assertIsNone(g.totp_dogrula(RFC_ANAHTAR, kod, simdi, son_adim=adim))            # ikinci kullanım
        self.assertIsNone(g.totp_dogrula(RFC_ANAHTAR, "12345", simdi))
        self.assertIsNone(g.totp_dogrula("", kod, simdi))

    def test_yeni_anahtar_ve_adres(self):
        a = g.totp_yeni_anahtar()
        self.assertEqual(len(a), 32)
        self.assertEqual(len(g.totp_kod(a, 1)), 6)
        adres = g.otpauth_adresi(a, "webkonsol.example.com")
        self.assertTrue(adres.startswith("otpauth://totp/Webkonsol%3Awebkonsol.example.com?secret=" + a))


class SifreTest(unittest.TestCase):
    def test_ozet_ve_dogrulama(self):
        kayit = g.sifre_ozeti("uzun-bir-sifre-123", tur=1000)
        self.assertTrue(g.sifre_dogru("uzun-bir-sifre-123", kayit))
        self.assertFalse(g.sifre_dogru("uzun-bir-sifre-124", kayit))
        self.assertFalse(g.sifre_dogru("x", {}))
        self.assertNotIn("uzun-bir-sifre", str(kayit))


class GercekIpTest(unittest.TestCase):
    def test_vekil_ve_cloudflare(self):
        self.assertEqual(g.gercek_ip("127.0.0.1", {"X-Real-IP": "203.0.113.30"}), "203.0.113.30")
        # gri bulut: Cloudflare başlığı sahte gönderilse de dikkate alınmaz
        self.assertEqual(g.gercek_ip("127.0.0.1", {"X-Real-IP": "203.0.113.30", "CF-Connecting-IP": "1.2.3.4"}),
                         "203.0.113.30")
        # istek gerçekten Cloudflare'den geliyorsa CF-Connecting-IP
        self.assertEqual(g.gercek_ip("127.0.0.1", {"X-Real-IP": "172.68.1.1", "CF-Connecting-IP": "203.0.113.30"}),
                         "203.0.113.30")
        self.assertEqual(g.gercek_ip("127.0.0.1", {"X-Real-IP": "2606:4700::1", "CF-Connecting-IP": "203.0.113.31"}),
                         "203.0.113.31")
        # vekilsiz doğrudan bağlantı: başlıklara bakılmaz
        self.assertEqual(g.gercek_ip("203.0.113.30", {"X-Real-IP": "1.1.1.1"}), "203.0.113.30")
        self.assertEqual(g.gercek_ip("127.0.0.1", {"X-Real-IP": "bozuk"}), "127.0.0.1")
        self.assertEqual(g.gercek_ip("127.0.0.1", {}), "127.0.0.1")


class KilitTest(unittest.TestCase):
    def test_uc_hata_bir_gun_kalici(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "engeller.json"
            k = g.Kilit(yol)
            t = 1_000_000.0
            self.assertEqual(k.hata("9.9.9.9", t), 0)
            self.assertEqual(k.hata("9.9.9.9", t + 1), 0)
            self.assertEqual(k.kalan("9.9.9.9", t + 1), 0)
            self.assertEqual(k.hata("9.9.9.9", t + 2), 86400)
            self.assertGreater(k.kalan("9.9.9.9", t + 3), 0)
            self.assertEqual(k.kalan("8.8.8.8", t + 3), 0)                  # başka IP serbest
            self.assertGreater(g.Kilit(yol).kalan("9.9.9.9", t + 3), 0)     # yeniden başlatınca da sürer
            g.Kilit(yol).hepsini_kaldir()                                   # ayar.py engelleri-sifirla (ayrı süreç)
            self.assertEqual(k.kalan("9.9.9.9", t + 3), 0)
            for i in range(3):
                k.hata("9.9.9.9", t + 2)
            self.assertGreater(k.kalan("9.9.9.9", t + 3), 0)
            self.assertEqual(k.kalan("9.9.9.9", t + 2 + 86401), 0)            # 1 gün sonra biter
            self.assertEqual(oct(yol.stat().st_mode & 0o777), "0o600")

    def test_basarili_giris_sayaci_siler_eski_hata_unutulur(self):
        k = g.Kilit(None)
        t = 2_000_000.0
        k.hata("7.7.7.7", t)
        k.hata("7.7.7.7", t + 1)
        k.basarili("7.7.7.7")
        self.assertEqual(k.hata("7.7.7.7", t + 2), 0)
        self.assertEqual(k.hata("7.7.7.7", t + 3), 0)
        self.assertEqual(k.hata("7.7.7.7", t + 3 + 86500), 0)              # 1 günden eski hatalar sayılmaz


class OturumTest(unittest.TestCase):
    def test_ac_dogrula_kapat_kalici(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "oturumlar.json"
            o = g.Oturumlar(yol)
            b = o.ac("yonetici", "1.2.3.4")
            self.assertEqual(o.gecerli(b)["kullanici"], "yonetici")
            self.assertNotIn(b, yol.read_text())                             # diskte yalnız özet
            self.assertIsNotNone(g.Oturumlar(yol).gecerli(b))                 # yeniden başlatınca sürer
            self.assertIsNone(o.gecerli("uydurma"))
            self.assertIsNone(o.gecerli(None))
            o.kapat(b)
            self.assertIsNone(o.gecerli(b))

    def test_sure_dolar(self):
        o = g.Oturumlar(None, sure=-1)
        self.assertIsNone(o.gecerli(o.ac("yonetici", "1.2.3.4")))


if __name__ == "__main__":
    unittest.main()
