"""giris.py'nin uçtan uca testi: geçici ayar/veri, sahte ttyd (unix soket), gerçek HTTP istekleri."""
import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.parse import quote, unquote, urlencode

GECICI = Path(tempfile.mkdtemp(prefix="wk-test-"))
os.environ.update({"WEBKONSOL_AYAR": str(GECICI / "ayar.json"), "WEBKONSOL_VERI": str(GECICI / "veri"),
                   "WEBKONSOL_TTYD": str(GECICI / "ttyd.sock"), "PANO_DOSYA": str(GECICI / "veri" / "pano.json"),
                   "PANO_OLAY_DOSYA": str(GECICI / "veri" / "pano-olaylar.jsonl"),
                   "PANO_HAFIZA_DOSYA": str(GECICI / "hafiza.md")})     # gerçek /root/memory'ye yazılmasın
os.environ.pop("WEBKONSOL_SOHBET", None)
os.environ["PANO_PROJELER"] = "genel:Genel,web:Web,api:API,analiz:Analiz,altyapi:Altyapı"   # örnek projeler
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import giris  # noqa: E402
import guvenlik as g  # noqa: E402

KOK = "/deneme-kok-1234"
ANAHTAR = g.totp_yeni_anahtar()
SIFRE = "deneme-sifresi-uzun"


def sahte_ttyd(yol: str) -> socket.socket:
    """GET'e 'ttyd-tamam' döner; WebSocket isteğine 101 verip gelen baytları geri yollar."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(yol)
    s.listen(8)

    def baglanti(c: socket.socket):
        veri = b""
        while b"\r\n\r\n" not in veri:
            parca = c.recv(4096)
            if not parca:
                return c.close()
            veri += parca
        basliklar, _, kalan = veri.partition(b"\r\n\r\n")
        if b"upgrade: websocket" in basliklar.lower():
            c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
            if b"cookie:" in basliklar.lower():
                c.sendall(b"CEREZ-SIZDI")
            if kalan:
                c.sendall(kalan)
            while True:
                parca = c.recv(4096)
                if not parca:
                    break
                c.sendall(parca)
        else:
            govde = b"ttyd-tamam " + basliklar.split(b"\r\n")[0]
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\n\r\n%s"
                      % (len(govde), govde))
        c.close()

    def dongu():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            threading.Thread(target=baglanti, args=(c,), daemon=True).start()

    threading.Thread(target=dongu, daemon=True).start()
    return s


class GirisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (GECICI / "veri").mkdir()
        ayar = {"kok": KOK, "alan": "webkonsol.test", "kullanici": "yonetici", **g.sifre_ozeti(SIFRE, tur=1000),
                "totp": {"anahtar": ANAHTAR, "son_adim": -1}}
        g.json_yaz(GECICI / "ayar.json", ayar)
        cls.ttyd = sahte_ttyd(str(GECICI / "ttyd.sock"))
        cls.sunucu = giris.Sunucu(("127.0.0.1", 0), KOK)
        cls.port = cls.sunucu.server_address[1]
        threading.Thread(target=cls.sunucu.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.sunucu.shutdown()
        cls.sunucu.server_close()
        cls.ttyd.close()
        shutil.rmtree(GECICI, ignore_errors=True)

    def setUp(self):
        self.sunucu.kilit.hepsini_kaldir()

    # ---------------------------------------------- yardımcılar

    def istek(self, yontem, yol, govde=None, basliklar=None, ip="203.0.113.30"):
        b = {"Host": "webkonsol.test", "X-Real-IP": ip, **(basliklar or {})}
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(yontem, yol, body=govde, headers=b)
        y = c.getresponse()
        veri = y.read()
        c.close()
        return y, veri

    def kod(self, kayma=0):
        return g.totp_kod(ANAHTAR, int((time.time() + kayma) // 30))

    def giris_yap(self, ip="203.0.113.30", sifre=SIFRE, kod=None):
        govde = urlencode({"k": "yonetici", "s": sifre, "kod": kod or self.kod()})
        return self.istek("POST", KOK + "/giris", govde,
                          {"Content-Type": "application/x-www-form-urlencoded", "Origin": "https://webkonsol.test"}, ip)

    def oturum_cerezi(self):
        # aynı kod iki kez kabul edilmez: her girişte son adımı geri al
        self.sunucu.ayar.degistir(lambda v: v["totp"].__setitem__("son_adim", -1))
        y, _ = self.giris_yap(ip="203.0.113.99")
        self.assertEqual(y.status, 303)
        cerez = y.getheader("Set-Cookie")
        return cerez.split(";")[0]

    # ---------------------------------------------- testler

    def test_kok_disi_404_ve_noindex(self):
        y, _ = self.istek("GET", "/baska")
        self.assertEqual(y.status, 404)
        y, veri = self.istek("GET", KOK + "/giris")
        self.assertEqual(y.status, 200)
        self.assertEqual(y.getheader("X-Robots-Tag"), "noindex, nofollow, noarchive")
        self.assertIn("nonce-", y.getheader("Content-Security-Policy"))
        self.assertIn("Doğrulama kodu", veri.decode())

    def test_girissiz_erisim_yok(self):
        y, _ = self.istek("GET", KOK + "/")
        self.assertEqual((y.status, y.getheader("Location")), (303, KOK + "/giris"))
        y, _ = self.istek("GET", KOK + "/t/")
        self.assertEqual(y.status, 401)
        y, _ = self.istek("GET", KOK + "/t/ws", basliklar={"Upgrade": "websocket", "Connection": "Upgrade"})
        self.assertEqual(y.status, 401)
        y, _ = self.istek("GET", KOK + "/notlar")
        self.assertEqual(y.status, 401)
        y, _ = self.istek("GET", KOK + "/t/", basliklar={"Cookie": "wk_oturum=uydurma"})
        self.assertEqual(y.status, 401)

    def test_giris_cerez_ve_cikis(self):
        cerez = self.oturum_cerezi()
        y, veri = self.istek("GET", KOK + "/", basliklar={"Cookie": cerez})
        self.assertEqual(y.status, 200)
        self.assertIn("Oturumlar", veri.decode())
        y, _ = self.istek("GET", KOK + "/cikis", basliklar={"Cookie": cerez})
        self.assertIn("Max-Age=0", y.getheader("Set-Cookie"))
        y, _ = self.istek("GET", KOK + "/", basliklar={"Cookie": cerez})
        self.assertEqual(y.status, 303)

    def test_cerez_ozellikleri(self):
        self.sunucu.ayar.degistir(lambda v: v["totp"].__setitem__("son_adim", -1))
        y, _ = self.giris_yap(ip="203.0.113.98")
        c = y.getheader("Set-Cookie")
        for parca in (f"Path={KOK}", "Max-Age=43200", "Secure", "HttpOnly", "SameSite=Strict"):
            self.assertIn(parca, c)

    def test_ayni_kod_ikinci_kez_gecmez(self):
        self.sunucu.ayar.degistir(lambda v: v["totp"].__setitem__("son_adim", -1))
        kod = self.kod()
        self.assertEqual(self.giris_yap(ip="203.0.113.97", kod=kod)[0].status, 303)
        self.assertEqual(self.giris_yap(ip="203.0.113.97", kod=kod)[0].status, 401)

    def test_uc_hata_engel_ve_yeniden_baslatma(self):
        ip = "203.0.113.50"
        for _ in range(2):
            self.assertEqual(self.giris_yap(ip=ip, sifre="yanlis")[0].status, 401)
        y, veri = self.giris_yap(ip=ip, sifre="yanlis")
        self.assertEqual(y.status, 429)
        self.assertIn("24 saat", veri.decode())
        # doğru bilgiyle bile engelli
        self.sunucu.ayar.degistir(lambda v: v["totp"].__setitem__("son_adim", -1))
        self.assertEqual(self.giris_yap(ip=ip)[0].status, 429)
        # başka IP etkilenmez; servis yeniden başlasa da engel sürer
        self.assertEqual(self.giris_yap(ip="203.0.113.51")[0].status, 303)
        self.assertGreater(g.Kilit(GECICI / "veri" / "engeller.json").kalan(ip), 0)
        # gri bulutta sahte Cloudflare başlığıyla engel atlatılamaz
        govde = urlencode({"k": "yonetici", "s": SIFRE, "kod": self.kod()})
        y, _ = self.istek("POST", KOK + "/giris", govde, {"Content-Type": "application/x-www-form-urlencoded",
                                                          "CF-Connecting-IP": "1.1.1.1"}, ip)
        self.assertEqual(y.status, 429)

    def test_yabanci_koken_post_reddedilir(self):
        govde = urlencode({"k": "yonetici", "s": SIFRE, "kod": self.kod()})
        y, _ = self.istek("POST", KOK + "/giris", govde, {"Content-Type": "application/x-www-form-urlencoded",
                                                          "Origin": "https://kotu.example"})
        self.assertEqual(y.status, 403)

    def test_ttyd_aktarimi_http_ve_websocket(self):
        cerez = self.oturum_cerezi()
        y, veri = self.istek("GET", KOK + "/t/?arg=yonetici", basliklar={"Cookie": cerez})
        self.assertEqual(y.status, 200)
        self.assertIn(f"GET {KOK}/t/?arg=yonetici".encode(), veri)
        self.assertEqual(y.getheader("X-Robots-Tag"), "noindex, nofollow, noarchive")
        # WebSocket: 101 + iki yönlü ham boru, çerez ttyd'ye sızmaz
        s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        s.sendall((f"GET {KOK}/t/ws HTTP/1.1\r\nHost: webkonsol.test\r\nUpgrade: websocket\r\n"
                   f"Connection: Upgrade\r\nCookie: {cerez}\r\nX-Real-IP: 203.0.113.30\r\n\r\n").encode())
        alinan = b""
        while b"\r\n\r\n" not in alinan:
            alinan += s.recv(4096)
        self.assertTrue(alinan.startswith(b"HTTP/1.1 101"))
        s.sendall(b"merhaba-boru")
        geri = alinan.split(b"\r\n\r\n", 1)[1]
        while len(geri) < len(b"merhaba-boru"):
            geri += s.recv(4096)
        self.assertEqual(geri, b"merhaba-boru")
        s.close()
        for _ in range(50):
            with self.sunucu.ws_kilit:
                if self.sunucu.ws == 0:
                    break
            time.sleep(0.05)
        self.assertEqual(self.sunucu.ws, 0)

    def test_notlar(self):
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        y, _ = self.istek("POST", KOK + "/notlar", json.dumps({"metin": "x"}), b)          # Content-Type yok
        self.assertEqual(y.status, 400)
        jb = {**b, "Content-Type": "application/json"}
        y, veri = self.istek("POST", KOK + "/notlar", json.dumps({"metin": "  ilk not\nikinci satır "}), jb)
        self.assertEqual(y.status, 200)
        self.assertEqual(json.loads(veri)["notlar"][-1]["metin"], "ilk not\nikinci satır")
        y, veri = self.istek("GET", KOK + "/notlar", basliklar=b)
        self.assertEqual(len(json.loads(veri)["notlar"]), 1)
        y, veri = self.istek("POST", KOK + "/notlar/temizle", "{}", jb)
        self.assertEqual(json.loads(veri)["notlar"], [])

    def test_bilinmeyen_oturum(self):
        cerez = self.oturum_cerezi()
        for ad in ("yok-boyle-bir-oturum-xyz", "kötü;ad", "../x", "a b", ""):
            y, veri = self.istek("GET", KOK + "/k?ad=" + quote(ad, safe=""), basliklar={"Cookie": cerez})
            self.assertEqual(y.status, 404)
            self.assertIn("Oturum bulunamadı", veri.decode())

    def test_kurulum_tek_kullanimlik(self):
        belirtec = "deneme-belirteci-123"
        yeni_anahtar = g.totp_yeni_anahtar()
        eski = self.sunucu.ayar.oku()
        self.sunucu.ayar.degistir(lambda v: v.__setitem__("kurulum", {
            "ozet": hashlib.sha256(belirtec.encode()).hexdigest(), "anahtar": yeni_anahtar,
            "bitis": time.time() + 600}))
        y, veri = self.istek("GET", KOK + "/kurulum?t=" + belirtec)
        self.assertEqual(y.status, 200)
        sayfa = veri.decode()
        self.assertIn(" ".join(yeni_anahtar[i:i + 4] for i in range(0, 32, 4)), sayfa)
        if shutil.which("qrencode"):
            self.assertRegex(sayfa, r"<svg[^>]+role=\"img\"")
        form = {"t": belirtec, "k": "yonetici2", "s": "yeni-sifre-uzun-1", "s2": "yeni-sifre-uzun-1",
                "kod": g.totp_kod(yeni_anahtar, int(time.time() // 30))}
        fb = {"Content-Type": "application/x-www-form-urlencoded"}
        y, veri = self.istek("POST", KOK + "/kurulum", urlencode({**form, "s2": "farkli"}), fb)
        self.assertEqual(y.status, 400)
        self.assertIn("aynı değil", veri.decode())
        y, _ = self.istek("POST", KOK + "/kurulum", urlencode(form), fb)
        self.assertEqual(y.status, 303)
        yeni = self.sunucu.ayar.oku()
        self.assertEqual(yeni["kullanici"], "yonetici2")
        self.assertNotIn("kurulum", yeni)
        self.assertTrue(g.sifre_dogru("yeni-sifre-uzun-1", yeni))
        y, _ = self.istek("GET", KOK + "/kurulum?t=" + belirtec)                         # ikinci kez çalışmaz
        self.assertEqual(y.status, 404)
        g.json_yaz(GECICI / "ayar.json", eski)                                            # diğer testler için geri al

    def test_gecersiz_kurulum_belirteci_hata_sayar(self):
        ip = "203.0.113.60"
        for _ in range(2):
            self.assertEqual(self.istek("GET", KOK + "/kurulum?t=uydurma", ip=ip)[0].status, 404)
        self.assertEqual(self.istek("GET", KOK + "/kurulum?t=uydurma", ip=ip)[0].status, 429)

    def test_pano_uclari(self):
        y, _ = self.istek("GET", KOK + "/pano/veri")
        self.assertEqual(y.status, 401)
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        jb = {**b, "Content-Type": "application/json"}
        y, veri = self.istek("GET", KOK + "/pano", basliklar=b)
        self.assertEqual(y.status, 200)
        self.assertIn("Yeni kart", veri.decode())
        self.assertNotIn("__NONCE__", veri.decode())
        y, _ = self.istek("POST", KOK + "/pano/kart", json.dumps({"proje": "web", "baslik": "x"}), b)
        self.assertEqual(y.status, 400)                                           # Content-Type yok
        y, veri = self.istek("POST", KOK + "/pano/kart", json.dumps(
            {"proje": "web", "baslik": "Web kartı", "durum": "karar", "secenekler": ["evet", "hayır"]}), jb)
        self.assertEqual(y.status, 200)
        kart = json.loads(veri)["kart"]
        self.assertEqual(kart["yazan"], "yonetici (web)")
        y, veri = self.istek("POST", KOK + "/pano/kart", json.dumps({"proje": "yok", "baslik": "x"}), jb)
        self.assertEqual((y.status, json.loads(veri)["tamam"]), (400, False))
        y, veri = self.istek("POST", KOK + "/pano/karar", json.dumps({"id": kart["id"], "karar": "evet"}), jb)
        self.assertEqual(json.loads(veri)["kart"]["durum"], "sirada")
        y, veri = self.istek("POST", KOK + "/pano/not", json.dumps({"id": kart["id"], "metin": "web notu"}), jb)
        notlar = json.loads(veri)["kart"]["notlar"]
        y, veri = self.istek("POST", KOK + "/pano/not", json.dumps(
            {"id": kart["id"], "sil": 0, "zaman": notlar[0]["zaman"]}), jb)
        self.assertEqual(json.loads(veri)["kart"]["notlar"], [])
        y, veri = self.istek("GET", KOK + "/pano/ozet.txt", basliklar=b)
        self.assertIn("Sırada (1)", veri.decode())
        y, veri = self.istek("POST", KOK + "/pano/kart/sil", json.dumps({"id": kart["id"]}), jb)
        self.assertEqual(json.loads(veri)["veri"]["kartlar"], [])
        self.assertTrue((GECICI / "hafiza.md").exists())

    def test_oturum_ac_kapat(self):
        cerez = self.oturum_cerezi()
        jb = {"Cookie": cerez, "Origin": "https://webkonsol.test", "Content-Type": "application/json"}
        ad = f"wk-birim-{os.getpid()}"
        try:
            y, veri = self.istek("POST", KOK + "/oturum/ac", json.dumps({"ad": ad, "baslangic": "kabuk", "dizin": "/tmp"}), jb)
            self.assertEqual(y.status, 200, veri)
            self.assertEqual(json.loads(veri)["oturum"]["ad"], ad)
            self.assertTrue(any(o["ad"] == ad for o in giris.screen_oturumlari()))
            if os.path.isdir("/run/systemd/system"):                              # servisle birlikte ölmesin
                pid = next(o["pid"] for o in giris.screen_oturumlari() if o["ad"] == ad)
                self.assertNotEqual(Path(f"/proc/{pid}/cgroup").read_text(), Path("/proc/self/cgroup").read_text())
            y, veri = self.istek("POST", KOK + "/oturum/ac", json.dumps({"ad": ad}), jb)            # aynı ad
            self.assertEqual(y.status, 400)
            self.assertIn("zaten var", json.loads(veri)["hata"])
            for govde in ({"ad": "kötü ad"}, {"ad": "x;rm"}, {"ad": "wk-dizin-yok", "dizin": "/yok/boyle"}, {"ad": ""}):
                y, _ = self.istek("POST", KOK + "/oturum/ac", json.dumps(govde), jb)
                self.assertEqual(y.status, 400, govde)
            y, _ = self.istek("POST", KOK + "/oturum/ac", json.dumps({"ad": "x"}), {"Cookie": cerez})   # JSON değil
            self.assertEqual(y.status, 400)
            y, veri = self.istek("POST", KOK + "/oturum/kapat", json.dumps({"ad": ad}), jb)
            self.assertEqual(y.status, 200, veri)
            self.assertFalse(any(o["ad"] == ad for o in giris.screen_oturumlari()))
            y, _ = self.istek("POST", KOK + "/oturum/kapat", json.dumps({"ad": ad}), jb)              # artık yok
            self.assertEqual(y.status, 400)
            self.assertIn(f" ac ", (GECICI / "veri" / "oturum.log").read_text())
        finally:
            giris.subprocess.run(["screen", "-S", ad, "-X", "quit"], capture_output=True)
        y, _ = self.istek("POST", KOK + "/oturum/ac", json.dumps({"ad": "wk-girissiz"}),
                          {"Content-Type": "application/json"})
        self.assertEqual(y.status, 401)

    def test_sohbet_uclari_ve_pano_gonder(self):
        import sohbet as sohbet_modulu
        sohbet_modulu.CLAUDE = str(Path(__file__).resolve().parent / "sahte_claude.py")
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        jb = {**b, "Content-Type": "application/json"}
        y, veri = self.istek("GET", KOK + "/sohbet", basliklar=b)
        self.assertEqual(y.status, 200)
        self.assertNotIn("__ORTAK_JS__", veri.decode())
        y, veri = self.istek("POST", KOK + "/sohbet/yeni", json.dumps({"ad": "Deneme", "dizin": "/tmp"}), jb)
        sid = json.loads(veri)["sohbet"]["id"]
        y, _ = self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": "selam"}), jb)
        self.assertEqual(y.status, 200)

        def bitene_kadar(sid, sonra=0):
            for _ in range(40):
                y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}/olaylar?sonra={sonra}", basliklar=b)
                j = json.loads(veri)
                sonra = j["sonraki"]
                if any(o["tur"] == "bitti" for o in j["olaylar"]):
                    return sonra
            self.fail("yanıt bitmedi")

        bitene_kadar(sid)
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
        self.assertEqual([m["rol"] for m in json.loads(veri)["mesajlar"]], ["kullanici", "claude", "arac", "claude"])
        y, veri = self.istek("GET", KOK + "/sohbet/liste", basliklar=b)
        self.assertIn(sid, [x["id"] for x in json.loads(veri)["sohbetler"]])
        # Pano kartını Claude'a gönder
        y, veri = self.istek("POST", KOK + "/pano/kart", json.dumps({"proje": "analiz", "baslik": "görev kartı"}), jb)
        kart_id = json.loads(veri)["kart"]["id"]
        y, veri = self.istek("POST", KOK + "/pano/gonder", json.dumps({"id": kart_id}), jb)
        self.assertEqual(y.status, 200, veri)
        j = json.loads(veri)
        kart = next(k for k in j["veri"]["kartlar"] if k["id"] == kart_id)
        self.assertEqual(kart["durum"], "yapiliyor")
        self.assertIn("Ajana gönderildi", kart["notlar"][-1]["metin"])
        gorev_sid = j["kart"]["id"]
        bitene_kadar(gorev_sid)
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{gorev_sid}", basliklar=b)
        g = json.loads(veri)
        self.assertEqual(g["kart"], kart_id)
        self.assertIn(f"Pano kartı #{kart_id}", g["mesajlar"][0]["metin"])
        y, veri = self.istek("POST", KOK + "/pano/gonder", json.dumps({"id": 99999}), jb)
        self.assertEqual(y.status, 400)
        y, _ = self.istek("GET", KOK + "/sohbet/s/zzzz", basliklar=b)
        self.assertEqual(y.status, 404)
        for x in (sid, gorev_sid):
            y, _ = self.istek("POST", KOK + f"/sohbet/s/{x}/sil", "{}", jb)
            self.assertEqual(y.status, 200)
        y, _ = self.istek("GET", KOK + "/sohbet/liste")
        self.assertEqual(y.status, 401)

    def _bitene_kadar(self, b, sid, sonra=0):
        for _ in range(40):
            y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}/olaylar?sonra={sonra}", basliklar=b)
            j = json.loads(veri)
            sonra = j["sonraki"]
            if any(o["tur"] == "bitti" for o in j["olaylar"]):
                return sonra
        self.fail("yanıt bitmedi")

    def test_ayarlar_ozellik_kapatinca_menu_ve_uclar_kapanir(self):
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        jb = {**b, "Content-Type": "application/json"}
        y, veri = self.istek("GET", KOK + "/ayarlar", basliklar=b)
        self.assertEqual(y.status, 200)
        sayfa = veri.decode()
        for ad in ("oturumlar", "pano", "notlar", "arama", "degisiklik", "sunucu", "yorumlar", "rutinler"):
            self.assertIn(f'data-ad="{ad}"', sayfa)
        try:
            y, veri = self.istek("POST", KOK + "/ayarlar", json.dumps({"ozellikler": {
                "pano": False, "notlar": False, "oturumlar": False, "bilinmeyen": False, "arama": "hayır"}}), jb)
            j = json.loads(veri)
            self.assertEqual(y.status, 200)
            self.assertFalse(j["ozellikler"]["pano"])
            self.assertTrue(j["ozellikler"]["arama"])                      # bool olmayan değer yok sayılır
            self.assertNotIn("bilinmeyen", self.sunucu.ayar.oku()["ozellikler"])
            y, veri = self.istek("GET", KOK + "/sohbet", basliklar=b)
            sayfa = veri.decode()
            self.assertNotIn(f'href="{KOK}/pano"', sayfa)
            self.assertNotIn('id="notlar-ac"', sayfa)
            self.assertNotIn(f'<a href="{KOK}/">Oturumlar', sayfa)
            self.assertIn('"pano": false', sayfa)
            y, _ = self.istek("GET", KOK + "/", basliklar=b)
            self.assertEqual((y.status, y.getheader("Location")), (303, KOK + "/sohbet"))
            for yol in ("/pano/veri", "/notlar", "/oturumlar.json", "/k?ad=x", "/t/"):
                y, _ = self.istek("GET", KOK + yol, basliklar=b)
                self.assertEqual(y.status, 404, yol)
            y, _ = self.istek("POST", KOK + "/pano/kart", json.dumps({"proje": "genel", "baslik": "x"}), jb)
            self.assertEqual(y.status, 404)
        finally:
            self.istek("POST", KOK + "/ayarlar", json.dumps({"ozellikler": {"pano": True, "notlar": True, "oturumlar": True}}), jb)
        y, _ = self.istek("GET", KOK + "/pano/veri", basliklar=b)
        self.assertEqual(y.status, 200)

    def test_sunucu_durumu(self):
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        y, veri = self.istek("GET", KOK + "/sunucu/durum", basliklar=b)
        self.assertEqual(y.status, 200)
        d = json.loads(veri)
        self.assertGreater(d["disk"]["toplam"], 0)
        self.assertGreater(d["bellek"]["toplam"], 0)
        y, veri = self.istek("GET", KOK + "/sohbet", basliklar=b)
        self.assertIn('id="sunucu-durum"', veri.decode())
        # disk uyarısı bir kez gider, rahatlayınca yeniden kurulur
        import sunucu_durum
        iz = sunucu_durum.Izleyici()
        eski = sunucu_durum.disk
        try:
            sunucu_durum.disk = lambda yol="/": {"toplam": 100, "kullanilan": 95, "bos": 5 * 2**30, "yuzde": 95.0}
            self.assertIn("%95", iz.disk_denetle())
            self.assertIsNone(iz.disk_denetle())
            sunucu_durum.disk = lambda yol="/": {"toplam": 100, "kullanilan": 50, "bos": 50, "yuzde": 50.0}
            self.assertIsNone(iz.disk_denetle())
            sunucu_durum.disk = lambda yol="/": {"toplam": 100, "kullanilan": 92, "bos": 8, "yuzde": 92.0}
            self.assertIsNotNone(iz.disk_denetle())
        finally:
            sunucu_durum.disk = eski
        iz.ornekle(); time.sleep(0.3); iz.ornekle()
        self.assertIsNotNone(iz.cpu)

    def test_rutinler(self):
        import rutin
        import sohbet as sohbet_modulu
        from datetime import datetime
        sohbet_modulu.CLAUDE = str(Path(__file__).resolve().parent / "sahte_claude.py")
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        jb = {**b, "Content-Type": "application/json"}
        y, veri = self.istek("GET", KOK + "/rutinler", basliklar=b)
        self.assertEqual(y.status, 200)
        for hatali in ({"ad": "x", "metin": "y", "saat": "25:00", "gunler": [0]},
                       {"ad": "x", "metin": "y", "saat": "09:00", "gunler": []},
                       {"ad": "", "metin": "y", "saat": "09:00", "gunler": [0]},
                       {"ad": "x", "metin": "y", "saat": "09:00", "gunler": [0], "dizin": "/yok/boyle"}):
            y, _ = self.istek("POST", KOK + "/rutinler/kaydet", json.dumps(hatali), jb)
            self.assertEqual(y.status, 400, hatali)
        y, veri = self.istek("POST", KOK + "/rutinler/kaydet", json.dumps(
            {"ad": "Sabah kontrolü", "metin": "araçsız durum raporu", "saat": "09:00", "gunler": [0, 1, 2, 3, 4], "dizin": "/tmp"}), jb)
        self.assertEqual(y.status, 200, veri)
        r = json.loads(veri)["rutin"]
        # zamanlama: pazartesi 09:00 çalışır, aynı dakikada ikinci kez çalışmaz, cumartesi çalışmaz
        pzt = datetime(2026, 12, 14, 9, 0, tzinfo=rutin.SAAT_DILIMI)
        cmt = datetime(2026, 12, 12, 9, 0, tzinfo=rutin.SAAT_DILIMI)
        veri_ = rutin.oku(self.sunucu.rutin_yolu)
        self.assertEqual([x["id"] for x in rutin.zamani_gelenler(veri_, pzt)], [r["id"]])
        self.assertEqual(rutin.zamani_gelenler(veri_, cmt), [])
        self.assertEqual(rutin.zamani_gelenler(veri_, pzt.replace(minute=1)), [])
        ozet = self.sunucu.rutin_calistir(r, pzt)
        self.assertEqual(rutin.zamani_gelenler(rutin.oku(self.sunucu.rutin_yolu), pzt), [])
        self.assertTrue(ozet["ad"].startswith("⏰ Sabah kontrolü"))
        self._bitene_kadar(b, ozet["id"])
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{ozet['id']}", basliklar=b)
        s = json.loads(veri)
        self.assertEqual(s["kaynak"], "rutin")
        self.assertIn("[Zamanlanmış iş: Sabah kontrolü]", s["mesajlar"][0]["metin"])
        # elle çalıştır + kapat + sil
        y, veri = self.istek("POST", KOK + "/rutinler/calistir", json.dumps({"id": r["id"]}), jb)
        self.assertEqual(y.status, 200, veri)
        ikinci = json.loads(veri)["sohbet"]["id"]
        self._bitene_kadar(b, ikinci)
        y, veri = self.istek("POST", KOK + "/rutinler/kaydet", json.dumps({**r, "acik": False}), jb)
        self.assertFalse(json.loads(veri)["rutinler"][0]["acik"])
        self.assertEqual(rutin.zamani_gelenler(rutin.oku(self.sunucu.rutin_yolu), pzt.replace(day=15)), [])
        y, veri = self.istek("POST", KOK + "/rutinler/sil", json.dumps({"id": r["id"]}), jb)
        self.assertEqual(json.loads(veri)["rutinler"], [])
        for x in (ozet["id"], ikinci):
            self.istek("POST", KOK + f"/sohbet/s/{x}/sil", "{}", jb)

    def test_arama_degisiklik_ve_yorum(self):
        import sohbet as sohbet_modulu
        sohbet_modulu.CLAUDE = str(Path(__file__).resolve().parent / "sahte_claude.py")
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        jb = {**b, "Content-Type": "application/json"}
        dizin = Path(tempfile.mkdtemp(prefix="wk-fark-", dir=GECICI))
        dosya = dizin / "not.txt"
        dosya.write_text("birinci\nikinci\n", encoding="utf-8")
        y, veri = self.istek("POST", KOK + "/sohbet/yeni", json.dumps({"ad": "Işıklı Düzenleme", "dizin": str(dizin)}), jb)
        sid = json.loads(veri)["sohbet"]["id"]
        self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": f"araçsız dosya düzenle: {dosya}"}), jb)
        son = self._bitene_kadar(b, sid)
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
        m = [x for x in json.loads(veri)["mesajlar"] if x["rol"] == "degisiklik"]
        self.assertEqual(len(m), 1)
        d = {f["yol"]: f for f in m[0]["dosyalar"]}
        self.assertEqual(set(d), {"not.txt", "not.txt.yeni"})                 # başarısız Edit sayılmaz
        self.assertEqual((d["not.txt"]["ekle"], d["not.txt"]["sil"], d["not.txt"]["yeni"]), (2, 1, False))
        self.assertIn("+İKİNCİ", d["not.txt"]["fark"])
        self.assertTrue(d["not.txt.yeni"]["yeni"])
        # arama: Türkçe harf ve büyük/küçük farkı gözetmez; başlık ve mesaj
        y, veri = self.istek("GET", KOK + "/sohbet/ara?q=" + quote("isikli"), basliklar=b)
        self.assertEqual([x["id"] for x in json.loads(veri)["sonuclar"]], [sid])
        self.assertTrue(json.loads(veri)["sonuclar"][0]["baslik_eslesti"])
        y, veri = self.istek("GET", KOK + "/sohbet/ara?q=" + quote("DOSYA DÜZENLE"), basliklar=b)
        r = json.loads(veri)["sonuclar"][0]
        self.assertEqual(r["parcalar"][0]["rol"], "kullanici")
        self.assertIn("dosya düzenle", r["parcalar"][0]["metin"])
        y, veri = self.istek("GET", KOK + "/sohbet/ara?q=x", basliklar=b)
        self.assertEqual(json.loads(veri)["sonuclar"], [])
        # yorum: kartın sohbetine giden bir sonraki mesajla Claude'a ulaşır, okundu işaretlenir
        y, veri = self.istek("POST", KOK + "/pano/kart", json.dumps({"proje": "genel", "baslik": "yorumlu iş"}), jb)
        kart = json.loads(veri)["kart"]["id"]
        self.istek("POST", KOK + f"/sohbet/s/{sid}/duzenle", json.dumps({"kart": kart}), jb)
        y, veri = self.istek("POST", KOK + "/pano/yorum", json.dumps({"id": kart, "metin": "mavi tonları kullan"}), jb)
        self.assertEqual(y.status, 200, veri)
        k = next(x for x in json.loads(veri)["veri"]["kartlar"] if x["id"] == kart)
        self.assertIsNone(k["yorumlar"][0]["okundu"])
        self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": "araçsız yankı"}), jb)
        son = self._bitene_kadar(b, sid, son)
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
        mesajlar = json.loads(veri)["mesajlar"]
        self.assertTrue(any("mavi tonları kullan" in x.get("metin", "") for x in mesajlar if x["rol"] == "claude"), [(x["rol"], x.get("metin", "")[:120]) for x in mesajlar])
        self.assertEqual([x for x in mesajlar if x["rol"] == "kullanici"][-1]["metin"], "araçsız yankı")   # ekranda kalıp yok
        y, veri = self.istek("GET", KOK + "/pano/veri", basliklar=b)
        k = next(x for x in json.loads(veri)["kartlar"] if x["id"] == kart)
        self.assertTrue(k["yorumlar"][0]["okundu"])
        self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": "araçsız yankı"}), jb)   # ikinci kez gitmez
        son = self._bitene_kadar(b, sid, son)
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
        sonuncu = [x for x in json.loads(veri)["mesajlar"] if x["rol"] == "claude" and x["metin"].startswith("Aldım")][-1]
        self.assertNotIn("mavi", sonuncu["metin"])
        y, veri = self.istek("POST", KOK + "/pano/yorum", json.dumps({"id": kart, "sil": 0, "zaman": k["yorumlar"][0]["zaman"]}), jb)
        self.assertEqual(y.status, 200)
        # özellik kapalıyken: arama 404, değişiklik kaydı yok
        try:
            self.istek("POST", KOK + "/ayarlar", json.dumps({"ozellikler": {"arama": False, "degisiklik": False, "yorumlar": False}}), jb)
            y, _ = self.istek("GET", KOK + "/sohbet/ara?q=isik", basliklar=b)
            self.assertEqual(y.status, 404)
            y, _ = self.istek("POST", KOK + "/pano/yorum", json.dumps({"id": kart, "metin": "x"}), jb)
            self.assertEqual(y.status, 404)
            dosya.write_text("birinci\nikinci\n", encoding="utf-8")
            self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": f"araçsız dosya düzenle: {dosya}"}), jb)
            self._bitene_kadar(b, sid, son)
            y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
            self.assertEqual(len([x for x in json.loads(veri)["mesajlar"] if x["rol"] == "degisiklik"]), 1)
        finally:
            self.istek("POST", KOK + "/ayarlar", json.dumps({"ozellikler": {"arama": True, "degisiklik": True, "yorumlar": True}}), jb)
        self.istek("POST", KOK + f"/sohbet/s/{sid}/sil", "{}", jb)
        self.istek("POST", KOK + "/pano/kart/sil", json.dumps({"id": kart}), jb)

    def test_model_efor_disa_aktar_istem_ve_mesajdan_kart(self):
        import sohbet as sohbet_modulu
        sohbet_modulu.CLAUDE = str(Path(__file__).resolve().parent / "sahte_claude.py")
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        jb = {**b, "Content-Type": "application/json"}
        y, veri = self.istek("POST", KOK + "/sohbet/yeni", json.dumps({"ad": "Model Denemesi", "dizin": "/tmp"}), jb)
        sid = json.loads(veri)["sohbet"]["id"]
        # model ve efor: geçersiz değer reddedilir, geçerlisi bir sonraki süreçte CLI argümanı olur
        y, veri = self.istek("POST", KOK + f"/sohbet/s/{sid}/duzenle", json.dumps({"model": "gpt"}), jb)
        self.assertEqual(y.status, 400)
        y, veri = self.istek("POST", KOK + f"/sohbet/s/{sid}/duzenle", json.dumps({"model": "sonnet", "efor": "high"}), jb)
        self.assertEqual(y.status, 200, veri)
        self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": "araçsız argümanlar"}), jb)
        son = self._bitene_kadar(b, sid)
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
        s = json.loads(veri)
        self.assertEqual((s["model"], s["efor"]), ("sonnet", "high"))
        cevap = [x["metin"] for x in s["mesajlar"] if x["rol"] == "claude" and x["metin"].startswith("Argümanlar")][-1]
        self.assertEqual(cevap, "Argümanlar: --model sonnet --effort high")
        self.istek("POST", KOK + f"/sohbet/s/{sid}/duzenle", json.dumps({"model": "", "efor": ""}), jb)   # varsayılana dön
        self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": "araçsız argümanlar"}), jb)
        self._bitene_kadar(b, sid, son)
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
        cevap = [x["metin"] for x in json.loads(veri)["mesajlar"] if x["rol"] == "claude" and x["metin"].startswith("Argümanlar")][-1]
        self.assertEqual(cevap.strip(), "Argümanlar:")
        # dışa aktar: Markdown dosyası olarak iner
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}/disa", basliklar=b)
        self.assertEqual(y.status, 200)
        self.assertIn("attachment", y.getheader("Content-Disposition"))
        self.assertIn("Model-Denemesi.md", unquote(y.getheader("Content-Disposition")))
        md_ = veri.decode() if isinstance(veri, bytes) else veri
        self.assertTrue(md_.startswith("# Model Denemesi"))
        self.assertIn("## Sen", md_)
        self.assertIn("## Ajan", md_)
        self.assertIn("Argümanlar: --model sonnet --effort high", md_)
        # mesajdan kart: kart o sohbete bağlanır
        y, veri = self.istek("POST", KOK + "/pano/kart", json.dumps({"proje": "genel", "baslik": "Mesajdan iş", "durum": "sirada",
                                                                 "sohbet": sid}), jb)
        self.assertEqual(y.status, 200, veri)
        kart = json.loads(veri)["kart"]
        self.assertEqual(kart["sohbet"], sid)
        y, veri = self.istek("GET", KOK + "/sohbet/liste", basliklar=b)
        s = next(x for x in json.loads(veri)["sohbetler"] if x["id"] == sid)
        self.assertIn(kart["id"], [g_["id"] for g_ in s["gorevler"]])
        self.istek("POST", KOK + "/pano/kart/sil", json.dumps({"id": kart["id"]}), jb)
        # hazır istemler: Ayarlar'dan kaydedilir, sohbet sayfasına gömülür; hatalı ad reddedilir
        y, veri = self.istek("POST", KOK + "/ayarlar/istemler", json.dumps({"istemler": [{"ad": "iki kelime", "metin": "x"}]}), jb)
        self.assertEqual(y.status, 400)
        y, veri = self.istek("POST", KOK + "/ayarlar/istemler", json.dumps({"istemler": [
            {"ad": "/log", "metin": "Son hata loglarına bak"}, {"ad": "", "metin": ""}]}), jb)
        self.assertEqual(y.status, 200, veri)
        self.assertEqual(json.loads(veri)["istemler"], [{"ad": "log", "metin": "Son hata loglarına bak"}])
        y, veri = self.istek("GET", KOK + "/sohbet", basliklar=b)
        self.assertIn("Son hata loglarına bak", veri.decode() if isinstance(veri, bytes) else veri)
        y, veri = self.istek("GET", KOK + "/ayarlar", basliklar=b)
        self.assertIn("Son hata loglarına bak", veri.decode() if isinstance(veri, bytes) else veri)
        self.istek("POST", KOK + "/ayarlar/istemler", json.dumps({"istemler": []}), jb)
        self.istek("POST", KOK + f"/sohbet/s/{sid}/sil", "{}", jb)

    def test_alt_ajan_ve_evre(self):
        import sohbet as sohbet_modulu
        sohbet_modulu.CLAUDE = str(Path(__file__).resolve().parent / "sahte_claude.py")
        cerez = self.oturum_cerezi()
        b = {"Cookie": cerez, "Origin": "https://webkonsol.test"}
        jb = {**b, "Content-Type": "application/json"}
        y, veri = self.istek("POST", KOK + "/sohbet/yeni", json.dumps({"ad": "Alt ajan", "dizin": "/tmp"}), jb)
        sid = json.loads(veri)["sohbet"]["id"]
        self.istek("POST", KOK + f"/sohbet/s/{sid}/mesaj", json.dumps({"metin": "araçsız alt ajan"}), jb)
        olaylar, sonra = [], 0
        for _ in range(40):
            y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}/olaylar?sonra={sonra}", basliklar=b)
            j = json.loads(veri)
            olaylar += j["olaylar"]; sonra = j["sonraki"]
            if any(o["tur"] == "bitti" for o in j["olaylar"]):
                break
        self.assertEqual([o["evre"] for o in olaylar if o["tur"] == "evre"], ["dusunuyor", "yaziyor", "arac"])
        self.assertEqual([(o["ad"], o["metin"]) for o in olaylar if o["tur"] == "alt_arac"],
                         [("Read", "/etc/hostname"), ("Read", "/etc/hosts")])
        self.assertNotIn("alt ajan metni", "".join(o.get("metin", "") for o in olaylar if o["tur"] in ("parca", "claude")))
        y, veri = self.istek("GET", KOK + f"/sohbet/s/{sid}", basliklar=b)
        araclar = [m for m in json.loads(veri)["mesajlar"] if m["rol"] == "arac"]
        self.assertEqual([m["ad"] for m in araclar], ["Agent"])           # alt ajanın araçları ana akışta yok
        self.assertEqual(araclar[0]["alt_sayi"], 2)
        self.assertEqual(araclar[0]["sonuc"], "iki dosya okundu")
        self.istek("POST", KOK + f"/sohbet/s/{sid}/sil", "{}", jb)

    def test_screen_ls_ayristirma(self):
        cikti = ("There are screens on:\r\n\t506766.deneme\t(11/27/26 14:35:56)\t(Detached)\n"       # LC_ALL=C
                 "\t250294.yonetici\t(11/25/2026 11:43:11 PM)\t(Attached)\n\t11.yonetici\t(Detached)\n"     # en_US
                 "3 Sockets in /run/screen/S-root.\n")
        o = giris.screen_ayristir(cikti)
        self.assertEqual([x["hedef"] for x in o], ["11.yonetici", "250294.yonetici", "deneme"])
        deneme = o[2]
        self.assertFalse(deneme["bagli"])
        self.assertTrue(o[1]["bagli"])
        self.assertIsInstance(deneme["acilis"], int)
        self.assertIsInstance(o[1]["acilis"], int)
        self.assertIsNone(o[0]["acilis"])
        self.assertTrue(re.fullmatch(r"[A-Za-z0-9._-]+", o[0]["hedef"]))

    def test_gercek_screen_ls_okunuyor(self):
        if not shutil.which("screen"):
            self.skipTest("screen yok")
        cikti = giris.subprocess.run(["screen", "-ls"], capture_output=True, text=True,
                                     env={**os.environ, "LC_ALL": "C", "LANG": "C"}).stdout
        beklenen = len(re.findall(r"^\t\d+\.", cikti, re.M))
        self.assertEqual(len(giris.screen_oturumlari()), beklenen)

    # ---------------------------------------------- üye hesapları (davet linki, ayrı pano/sohbet/screen)

    def _sahte_hesap(self):
        """Gerçek Linux kullanıcısı açmadan: ev klasörleri geçici dizinde."""
        import hesap
        evler = GECICI / "evler"
        evler.mkdir(exist_ok=True)
        eski = {a: getattr(hesap, a) for a in ("ev", "var_mi", "sahiplen", "screenler", "olustur")}

        def ev(linux):
            if not hesap.LINUX_ADI.fullmatch(linux or "") or not (evler / linux).is_dir():
                raise hesap.HesapHatasi("hesap yok")
            return evler / linux

        def olustur(linux):
            e = evler / linux
            for d in (e, e / ".webkonsol", e / ".webkonsol" / "ekler", e / "hafiza"):
                d.mkdir(mode=0o700)
            hesap.pano_hazirla(linux)
            return e

        hesap.ev, hesap.var_mi, hesap.olustur = ev, lambda l: (evler / l).exists(), olustur
        hesap.sahiplen, hesap.screenler = (lambda yol, linux: None), (lambda linux, ad="": [])
        self.addCleanup(lambda: [setattr(hesap, a, f) for a, f in eski.items()])
        self.addCleanup(lambda: self.sunucu.ayar.degistir(lambda v: (v.pop("hesaplar", None), v.pop("davet", None))))
        self.addCleanup(shutil.rmtree, evler, True)
        return hesap

    def _davet(self):
        belirtec, anahtar = "a1" * 20, g.totp_yeni_anahtar()
        self.sunucu.ayar.degistir(lambda v: v.__setitem__("davet", {
            "ozet": hashlib.sha256(belirtec.encode()).hexdigest(), "anahtar": anahtar}))
        return belirtec, anahtar

    def _kayit(self, belirtec, anahtar, ad="ali", sifre="uye-sifresi-uzun"):
        govde = urlencode({"t": belirtec, "k": ad, "s": sifre, "s2": sifre,
                           "kod": g.totp_kod(anahtar, int(time.time() // 30))})
        return self.istek("POST", KOK + "/kayit", govde, {"Content-Type": "application/x-www-form-urlencoded",
                                                          "Origin": "https://webkonsol.test"}, ip="203.0.113.41")

    def _uye_cerezi(self, anahtar, ad="ali", sifre="uye-sifresi-uzun"):
        self.sunucu.ayar.degistir(lambda v: v["hesaplar"][ad]["totp"].__setitem__("son_adim", -1))
        govde = urlencode({"k": ad, "s": sifre, "kod": g.totp_kod(anahtar, int(time.time() // 30))})
        y, _ = self.istek("POST", KOK + "/giris", govde, {"Content-Type": "application/x-www-form-urlencoded",
                                                          "Origin": "https://webkonsol.test"}, ip="203.0.113.42")
        self.assertEqual(y.status, 303)
        return y.getheader("Set-Cookie").split(";")[0]

    def test_hesap_davet_tek_kullanimlik_ve_sureyle_dusmez(self):
        self._sahte_hesap()
        belirtec, anahtar = self._davet()
        y, veri = self.istek("GET", KOK + "/kayit?t=" + belirtec)
        self.assertEqual(y.status, 200)
        self.assertIn("Hesap oluştur", veri.decode())
        self.assertIn(f'action="{KOK}/kayit"', veri.decode())
        y, veri = self._kayit(belirtec, anahtar, ad="yonetici")                  # yöneticinin adı alınamaz
        self.assertEqual(y.status, 400)
        self.assertIn("alınmış", veri.decode())
        y, _ = self._kayit(belirtec, anahtar)
        self.assertEqual(y.status, 303)
        self.assertIn("Set-Cookie", dict(y.getheaders()))
        ayar = self.sunucu.ayar.oku()
        self.assertNotIn("davet", ayar)
        self.assertEqual(ayar["hesaplar"]["ali"]["linux"], "wk-ali")
        self.assertNotIn("sifre", json.dumps(ayar["hesaplar"]))
        y, _ = self.istek("GET", KOK + "/kayit?t=" + belirtec)
        self.assertEqual(y.status, 404)
        y, _ = self._kayit(belirtec, anahtar, ad="veli")
        self.assertEqual(y.status, 404)
        self.assertEqual(self.sunucu.ayar.oku()["hesaplar"].keys(), {"ali"})

    def test_hesap_yonetici_verisini_goremez_yonetici_uyeyi_gorur(self):
        hesap = self._sahte_hesap()
        belirtec, anahtar = self._davet()
        self.assertEqual(self._kayit(belirtec, anahtar)[0].status, 303)
        uye, yon = self._uye_cerezi(anahtar), self.oturum_cerezi()
        jb = lambda c: {"Cookie": c, "Content-Type": "application/json", "Origin": "https://webkonsol.test"}
        # pano: yöneticinin kartı üyeye görünmez; üyenin kartı kendi evindeki panoya yazılır
        y, veri = self.istek("POST", KOK + "/pano/kart", json.dumps({"baslik": "yonetici-gizli", "proje": "altyapi"}), jb(yon))
        self.assertEqual(y.status, 200, veri)
        gizli = json.loads(veri)["kart"]["id"]
        self.addCleanup(lambda: self.istek("POST", KOK + "/pano/kart/sil", json.dumps({"id": gizli}), jb(self.oturum_cerezi())))
        y, veri = self.istek("POST", KOK + "/pano/kart?hesap=wk-baska", json.dumps({"baslik": "uye-isi", "proje": "genel"}), jb(uye))
        self.assertEqual(y.status, 200, veri)
        uye_pano = json.loads(self.istek("GET", KOK + "/pano/veri", basliklar={"Cookie": uye})[1])
        self.assertEqual([k["baslik"] for k in uye_pano["kartlar"]], ["uye-isi"])
        self.assertTrue((hesap.ev("wk-ali") / ".webkonsol" / "pano.json").exists())
        bakis = json.loads(self.istek("GET", KOK + "/pano/veri?hesap=wk-ali", basliklar={"Cookie": yon})[1])
        self.assertEqual([k["baslik"] for k in bakis["kartlar"]], ["uye-isi"])
        self.assertNotIn("uye-isi", self.istek("GET", KOK + "/pano/veri", basliklar={"Cookie": yon})[1].decode())
        self.assertEqual(self.istek("GET", KOK + "/pano/veri?hesap=wk-yok", basliklar={"Cookie": yon})[0].status, 400)
        sayfa = self.istek("GET", KOK + "/pano?hesap=wk-ali", basliklar={"Cookie": yon})[1].decode()
        self.assertIn('data-hesap="wk-ali"', sayfa)
        self.assertNotIn("<nav class=\"hesap-sec\"", self.istek("GET", KOK + "/pano", basliklar={"Cookie": uye})[1].decode())
        # sohbet: üye yalnız kendi evinde, yöneticinin sohbetine erişemez; yönetici hepsini görür
        y, veri = self.istek("POST", KOK + "/sohbet/yeni", json.dumps({"ad": "kaçamak", "dizin": "/root"}), jb(uye))
        self.assertEqual(y.status, 400)
        s_uye = json.loads(self.istek("POST", KOK + "/sohbet/yeni", json.dumps({"ad": "üye sohbeti"}), jb(uye))[1])["sohbet"]
        s_yon = json.loads(self.istek("POST", KOK + "/sohbet/yeni", json.dumps({"ad": "yönetici sohbeti"}), jb(yon))[1])["sohbet"]
        self.addCleanup(lambda: [self.istek("POST", KOK + f"/sohbet/s/{x['id']}/sil", "{}", jb(yon)) for x in (s_uye, s_yon)])
        self.assertEqual(s_uye["hesap"], "wk-ali")
        self.assertEqual(s_uye["dizin"], str(hesap.ev("wk-ali")))
        uye_liste = json.loads(self.istek("GET", KOK + "/sohbet/liste", basliklar={"Cookie": uye})[1])
        self.assertEqual([s["id"] for s in uye_liste["sohbetler"]], [s_uye["id"]])
        self.assertTrue(uye_liste["uye"])
        self.assertNotIn("yonetici-gizli", json.dumps(uye_liste))
        for yol in (f"/sohbet/s/{s_yon['id']}", f"/sohbet/s/{s_yon['id']}/olaylar"):
            self.assertEqual(self.istek("GET", KOK + yol, basliklar={"Cookie": uye})[0].status, 400)
        self.assertEqual(self.istek("POST", KOK + f"/sohbet/s/{s_yon['id']}/sil", "{}", jb(uye))[0].status, 400)
        yon_liste = json.loads(self.istek("GET", KOK + "/sohbet/liste", basliklar={"Cookie": yon})[1])["sohbetler"]
        self.assertEqual({s["id"]: s.get("hesap_ad") for s in yon_liste if s["id"] in (s_uye["id"], s_yon["id"])},
                         {s_uye["id"]: "ali", s_yon["id"]: None})
        self.assertEqual(self.istek("GET", KOK + f"/sohbet/s/{s_uye['id']}", basliklar={"Cookie": yon})[0].status, 200)
        self.assertEqual(self.istek("POST", KOK + f"/sohbet/s/{s_uye['id']}/screen", "{}", jb(yon))[0].status, 400)
        self.assertNotIn(s_uye["id"], [s["id"] for s in self.sunucu.sohbet_listesi()])     # Telegram listesi
        # notlar hesaba özel
        self.istek("POST", KOK + "/notlar", json.dumps({"metin": "yönetici notu"}), jb(yon))
        self.addCleanup(lambda: self.istek("POST", KOK + "/notlar/temizle", "{}", jb(self.oturum_cerezi())))
        self.assertEqual(json.loads(self.istek("GET", KOK + "/notlar", basliklar={"Cookie": uye})[1])["notlar"], [])
        # terminal: üye yalnız kendi screen'ine bağlanır
        ws = {"Upgrade": "websocket", "Connection": "Upgrade"}
        self.assertEqual(self.istek("GET", KOK + "/t/ws", basliklar={"Cookie": uye, **ws})[0].status, 403)
        self.assertEqual(self.istek("GET", KOK + "/t/ws?arg=yonetici", basliklar={"Cookie": uye, **ws})[0].status, 403)
        self.assertEqual(self.istek("GET", KOK + "/t/ws?arg=wk-baska%3Ax", basliklar={"Cookie": uye, **ws})[0].status, 403)
        self.assertEqual(self.istek("GET", KOK + "/t/ws?arg=wk-ali%3Ax&arg=yonetici", basliklar={"Cookie": uye, **ws})[0].status, 403)
        self.assertEqual(self.istek("GET", KOK + "/t/ws?arg=wk-ali%3A..%2F..", basliklar={"Cookie": uye, **ws})[0].status, 403)
        self.assertEqual(self.istek("GET", KOK + "/t/ws?arg=wk-ali%3Acalisma", basliklar={"Cookie": uye, **ws})[0].status, 101)
        self.assertEqual(self.istek("GET", KOK + "/t/", basliklar={"Cookie": uye})[0].status, 200)
        self.assertEqual(self.istek("POST", KOK + "/oturum/kapat", json.dumps({"ad": "yonetici"}), jb(uye))[0].status, 400)
        self.assertEqual(self.istek("GET", KOK + "/durum", basliklar={"Cookie": uye})[0].status, 404)
        # hesap silinirse oturum geçersiz
        self.sunucu.ayar.degistir(lambda v: v["hesaplar"].pop("ali"))
        self.assertEqual(self.istek("GET", KOK + "/pano/veri", basliklar={"Cookie": uye})[0].status, 401)

    def test_hesap_sohbet_gecmisi_ve_profil(self):
        hesap = self._sahte_hesap()
        hesap.olustur("wk-ali")
        (hesap.ev("wk-ali") / "hafiza" / "kullanici.md").write_text("# Kullanıcı\n\nAdı Ali, Python sever.\n")
        hesap.gecmise_yaz("wk-ali", "İlk sohbet", [{"rol": "kullanici", "metin": "merhaba"}, {"rol": "arac", "metin": "ls"},
                                                   {"rol": "claude", "metin": "Selam Ali"}], zaman="2026-12-10 10:00")
        gecmis = (hesap.ev("wk-ali") / "hafiza" / "sohbet-gecmisi.md").read_text()
        self.assertIn("### 2026-12-10 10:00 · İlk sohbet", gecmis)
        self.assertIn("**Kullanıcı:** merhaba", gecmis)
        self.assertNotIn("ls", gecmis.split("İlk sohbet")[1])
        baglam = hesap.kullanici_baglami("wk-ali")
        self.assertIn("Python sever", baglam)
        self.assertIn("Selam Ali", baglam)
        # bağ: root olarak başka yere yazılmasın / okunmasın
        h = hesap.ev("wk-ali") / "hafiza"
        shutil.rmtree(h)
        hedef = GECICI / "baska"
        hedef.mkdir()
        (hedef / "kullanici.md").write_text("GİZLİ")
        h.symlink_to(hedef)
        self.assertNotIn("GİZLİ", hesap.kullanici_baglami("wk-ali"))
        hesap.gecmise_yaz("wk-ali", "x", [{"rol": "kullanici", "metin": "y"}])
        self.assertFalse((hedef / "sohbet-gecmisi.md").exists())
        with self.assertRaises(hesap.HesapHatasi):
            hesap.yollar("wk-ali")

    def test_hesap_anahtari_yenileme_anahtarsiz_dagitilir(self):
        hesap = self._sahte_hesap()
        hesap.olustur("wk-ali")
        kok = GECICI / "kok-oturum.json"
        eski_yol = hesap.ROOT_OTURUMU
        hesap.ROOT_OTURUMU = kok
        self.addCleanup(setattr, hesap, "ROOT_OTURUMU", eski_yol)
        kok.write_text(json.dumps({"claudeAiOauth": {"accessToken": "A1", "refreshToken": "GIZLI-YENILEME",
                                                     "expiresAt": 9_999_999_999_999, "scopes": ["user:inference"]}}))
        self.assertTrue(hesap.anahtari_dagit("wk-ali"))
        self.assertFalse(hesap.anahtari_dagit("wk-ali"))                   # değişmediyse yazılmaz
        dosya = hesap.ev("wk-ali") / ".claude" / ".credentials.json"
        self.assertNotIn("GIZLI-YENILEME", dosya.read_text())
        self.assertEqual(json.loads(dosya.read_text())["claudeAiOauth"]["accessToken"], "A1")
        self.assertEqual(oct(dosya.stat().st_mode & 0o777), "0o600")
        kok.write_text(kok.read_text().replace("A1", "A2"))
        self.assertTrue(hesap.anahtari_dagit("wk-ali"))
        self.assertIn("A2", dosya.read_text())
        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", hesap.ortam("wk-ali"))
        shutil.rmtree(hesap.ev("wk-ali") / ".claude")                       # bağ: root başka yere yazmasın
        hedef = GECICI / "baska-claude"
        hedef.mkdir()
        (hesap.ev("wk-ali") / ".claude").symlink_to(hedef)
        self.assertFalse(hesap.anahtari_dagit("wk-ali"))
        self.assertEqual(list(hedef.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
