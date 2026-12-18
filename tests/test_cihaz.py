"""Masaüstü cihazları: eşleşme, belirteç, senkron ve cihazda çalışan sohbet (sahte cihaz + sahte claude)."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

KOK_DIZIN = Path(__file__).resolve().parent.parent
os.environ.pop("WEBKONSOL_SOHBET", None)
os.environ["WEBKONSOL_SENK_JSON"] = json.dumps({"senk": {"notlar": "/olmayan/notlar"}})   # gerçek ayar.json okunmasın
sys.path.insert(0, str(KOK_DIZIN))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cihaz  # noqa: E402
import sohbet  # noqa: E402
from test_sohbet import SAHTE, bekle_bitsin  # noqa: E402


class SahteCihaz(threading.Thread):
    """Uygulamanın ajan döngüsü: işleri alır, `claude`u (sahte) yerelde çalıştırır, çıktıyı sunucuya verir."""

    def __init__(self, cz, cid, ev):
        super().__init__(daemon=True)
        self.cz, self.cid, self.ev = cz, cid, ev
        self.surecler, self.durdu, self.argler = {}, threading.Event(), []

    def run(self):
        while not self.durdu.is_set():
            for is_ in self.cz.bekle(self.cid, {"ev": str(self.ev), "isletim": "macos"}, list(self.surecler), sure=0.5):
                rid = is_["rid"]
                if is_["tur"] == "baslat":
                    self.argler.append(is_)
                    arg = [sys.executable, SAHTE, *is_["arg"][1:]]
                    p = subprocess.Popen(arg, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         text=True, cwd=self.ev, env={**os.environ, **is_["ortam"]})
                    self.surecler[rid] = p
                    threading.Thread(target=self._aktar, args=(rid, p), daemon=True).start()
                elif is_["tur"] == "girdi" and rid in self.surecler:
                    p = self.surecler[rid]
                    p.stdin.write("".join(s + "\n" for s in is_["satirlar"]))
                    p.stdin.flush()
                elif is_["tur"] == "girdi_kapat" and rid in self.surecler:
                    self.surecler[rid].stdin.close()
                elif is_["tur"] == "sonlandir" and rid in self.surecler:
                    self.surecler[rid].kill()

    def _aktar(self, rid, p):
        for satir in p.stdout:
            self.cz.cikti(self.cid, rid, [satir.rstrip("\n")], [], False, None)
        kod = p.wait()
        self.cz.cikti(self.cid, rid, [], [], True, kod)
        self.surecler.pop(rid, None)


class CihazTest(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.d = Path(self.gecici.name)
        self.cz = cihaz.Cihazlar(self.d / "cihazlar.json")

    def tearDown(self):
        self.gecici.cleanup()

    def eslestir(self, ad="MacBook"):
        i = self.cz.istek_ac(ad, "macos", "1.2.3.4")
        self.assertEqual(self.cz.istek_durumu(i["istek"])["durum"], "bekliyor")
        self.assertEqual(self.cz.istek_bul(i["kod"].replace("-", "").lower())["ad"], ad)
        yeni = self.cz.onayla(i["kod"])
        d = self.cz.istek_durumu(i["istek"])
        self.assertEqual(d["durum"], "onaylandi")
        self.assertEqual(self.cz.istek_durumu(i["istek"])["durum"], "yok")      # belirteç yalnız bir kez
        return yeni["id"], d["belirtec"]

    def test_eslesme_ve_belirtec(self):
        cid, belirtec = self.eslestir()
        self.assertEqual(self.cz.dogrula("Bearer " + belirtec), cid)
        self.assertIsNone(self.cz.dogrula("Bearer " + belirtec + "x"))
        self.assertIsNone(self.cz.dogrula(belirtec))
        self.assertNotIn(belirtec.split(".")[1], (self.d / "cihazlar.json").read_text())   # yalnız özet
        with self.assertRaises(cihaz.CihazHatasi):
            self.cz.onayla("AAAA-AAAA")
        self.assertTrue(self.cz.sil(cid))
        self.assertIsNone(self.cz.dogrula("Bearer " + belirtec))

    def test_istek_siniri(self):
        for _ in range(5):
            self.cz.istek_ac("x", "macos", "9.9.9.9")
        with self.assertRaises(cihaz.CihazHatasi):
            self.cz.istek_ac("x", "macos", "9.9.9.9")

    def test_cevrimici_ve_bilinmeyen_surec(self):
        cid, _ = self.eslestir()
        self.assertFalse(self.cz.cevrimici(cid))
        isler = self.cz.bekle(cid, {"ev": "/Users/k"}, ["eskisurec"], sure=0.1)
        self.assertEqual(isler, [{"tur": "sonlandir", "rid": "eskisurec"}])
        self.assertTrue(self.cz.cevrimici(cid))
        self.assertEqual(self.cz.getir(cid)["ev"], "/Users/k")
        self.assertFalse(self.cz.cikti(cid, "yok", ["x"], [], False, None))


class SenkronTest(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        d = Path(self.gecici.name)
        (d / "notlar").mkdir()
        (d / "notlar" / "a.md").write_text("a")
        (d / "sir").mkdir()
        (d / "sir" / "k.json").write_text("{}")
        (d / "AGENTS.md").write_text("ajan")
        os.symlink("/etc/passwd", d / "notlar" / "bag")
        self.eski = os.environ.get("WEBKONSOL_SENK_JSON")
        os.environ["WEBKONSOL_SENK_JSON"] = json.dumps({
            "senk": {"notlar": str(d / "notlar"), "sirlar": str(d / "sir"), "AGENTS.md": str(d / "AGENTS.md")},
            "senk_gizli": ["sirlar", "olmayan"]})
        self.d = d

    def tearDown(self):
        os.environ["WEBKONSOL_SENK_JSON"] = self.eski
        self.gecici.cleanup()

    def test_liste_oku_yaz(self):
        l = cihaz.liste()
        self.assertEqual(set(l), {"notlar/a.md", "sirlar/k.json", "AGENTS.md"})   # bağ yok
        self.assertEqual(base64.b64decode(cihaz.oku("notlar/a.md")["icerik"]), b"a")
        b64 = lambda s: base64.b64encode(s).decode()
        # taban tutuyor → kaydedilir
        r = cihaz.yaz("notlar/a.md", b64(b"b"), l["notlar/a.md"]["h"])
        self.assertTrue(r["tamam"])
        self.assertEqual((self.d / "notlar" / "a.md").read_text(), "b")
        # eski tabanla → çakışma, sunucu kazanır
        r = cihaz.yaz("notlar/a.md", b64(b"c"), l["notlar/a.md"]["h"])
        self.assertTrue(r.get("cakisma"))
        self.assertEqual((self.d / "notlar" / "a.md").read_text(), "b")
        # yeni dosya, alt klasör; gizli kök 600
        self.assertTrue(cihaz.yaz("sirlar/x/y.txt", b64(b"s"), None)["tamam"])
        self.assertEqual(os.stat(self.d / "sir" / "x" / "y.txt").st_mode & 0o777, 0o600)
        for kotu in ("../etc/passwd", "notlar/../../x", "notlar/bag", "/etc/passwd", "baska/x", "notlar//a.md", ""):
            with self.assertRaises(cihaz.CihazHatasi, msg=kotu):
                cihaz.yaz(kotu, b64(b"x"), None)
        with self.assertRaises(cihaz.CihazHatasi):
            cihaz.oku("notlar/bag")

    def test_senk_ozeti(self):
        o = cihaz.senk_ozeti()
        self.assertEqual(o["kokler"], ["notlar", "sirlar", "AGENTS.md"])
        self.assertEqual(o["gizli"], ["sirlar"])                       # tanımsız kök listeye girmez
        self.assertEqual(set(o["dosyalar"]), {"notlar/a.md", "sirlar/k.json", "AGENTS.md"})

    def test_senk_ayari(self):
        os.environ.pop("WEBKONSOL_SENK_JSON")
        kokler, gizli = cihaz.senk_ayari({})                           # varsayılan: yalnız CLAUDE.md
        self.assertEqual(kokler, {".claude/CLAUDE.md": Path.home() / ".claude" / "CLAUDE.md"})
        self.assertEqual(gizli, set())
        kokler, gizli = cihaz.senk_ayari({"senk": {"a": "~/a", "../x": "/x", "/mutlak": "/y", "b/../c": "/z", "goreli": "x/y",
                                                   "c": "/srv/c"}, "senk_gizli": ["c"]})
        self.assertEqual(kokler, {"a": Path.home() / "a", "c": Path("/srv/c")})   # geçersiz ad ve göreli yol elenir
        self.assertEqual(gizli, {"c"})
        self.assertEqual(cihaz.senk_ayari({"senk": {}})[0], {})       # boş sözlük: senkron yok


class CihazSohbetTest(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.d = Path(self.gecici.name)
        (self.d / "ev").mkdir()
        os.environ["SAHTE_CLAUDE_KAYIT"] = str(self.d / "arg.jsonl")
        self.yon = sohbet.Yonetici(self.d / "sohbetler")
        self.cz = cihaz.Cihazlar(self.d / "cihazlar.json", cevrimici_oldu=self.yon.cihaz_baglandi)
        self.yon.cihazlar = self.cz
        i = self.cz.istek_ac("MacBook", "macos", "1.1.1.1")
        self.cid = self.cz.onayla(i["kod"])["id"]
        self.cihaz = None

    def tearDown(self):
        os.environ.pop("SAHTE_CLAUDE_KAYIT", None)
        if self.cihaz:
            self.cihaz.durdu.set()
            for p in list(self.cihaz.surecler.values()):
                p.kill()
        self.gecici.cleanup()

    def baglan(self):
        self.cihaz = SahteCihaz(self.cz, self.cid, self.d / "ev")
        self.cihaz.start()
        bitis = time.monotonic() + 5
        while not self.cz.cevrimici(self.cid) and time.monotonic() < bitis:
            time.sleep(0.05)

    def test_cihazda_calisir_ve_sira_surer(self):
        self.baglan()
        s = self.yon.olustur("cihaz denemesi", "~/proje", cihaz=self.cid)
        self.assertEqual(s["dizin"], "~/proje")
        self.assertEqual(self.yon.ozet(s)["cihaz"], self.cid)
        self.yon.gonder(s["id"], "merhaba yavaş")
        self.yon.gonder(s["id"], "ikinci")                 # çalışırken sıraya girer, aynı uzak sürece gider
        olaylar = bekle_bitsin(self.yon, s["id"], 20)
        s = self.yon.getir(s["id"])
        self.assertEqual(s["durum"], "hazir", s["mesajlar"][-1])
        yanitlar = [m["metin"] for m in s["mesajlar"] if m["rol"] == "claude"]
        self.assertIn("Merhaba", yanitlar)
        self.assertTrue(any(o["tur"] == "basladi" for o in olaylar))
        is_ = self.cihaz.argler[0]
        self.assertEqual(is_["dizin"], "~/proje")
        self.assertEqual(is_["arg"][0], "claude")
        self.assertNotIn("--settings", is_["arg"])            # sunucunun kancaları cihaza gitmez
        self.assertIn("notlar (sunucuda /olmayan/notlar)", is_["arg"][is_["arg"].index("--append-system-prompt") + 1])
        self.assertEqual(is_["ortam"]["WEBKONSOL_SOHBET"], s["id"])

    def test_durdur(self):
        self.baglan()
        s = self.yon.olustur("dur", None, cihaz=self.cid)
        self.yon.gonder(s["id"], "uyu")
        time.sleep(1)
        self.yon.durdur(s["id"])
        bekle_bitsin(self.yon, s["id"], 15)
        self.assertEqual(self.yon.getir(s["id"])["durum"], "hazir")

    def test_cevrimdisi_bekler_baglaninca_surer(self):
        s = self.yon.olustur("bekle", None, cihaz=self.cid)
        self.yon.gonder(s["id"], "selam")
        s = self.yon.getir(s["id"])
        self.assertTrue(s["sira_bekliyor"])
        self.assertTrue(s.get("cihaz_bekliyor"))
        self.assertIn("çevrimdışı", s["mesajlar"][-1]["metin"])
        self.baglan()
        bitis = time.monotonic() + 20
        while time.monotonic() < bitis and not any(m["rol"] == "claude" for m in self.yon.getir(s["id"])["mesajlar"]):
            time.sleep(0.1)
        bekle_bitsin(self.yon, s["id"], 20, sonra=0)
        s = self.yon.getir(s["id"])
        self.assertFalse(s.get("cihaz_bekliyor"))
        self.assertTrue(any(m["rol"] == "claude" for m in s["mesajlar"]), s["mesajlar"])

    def test_kisitlar(self):
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.olustur("x", None, cihaz="000000000000")
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.olustur("x", "goreli/yol", cihaz=self.cid)
        s = self.yon.olustur("x", "C:\\Users\\k", cihaz=self.cid)
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.geri_al(s["id"])
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.screene_hazirla(s["id"])


if __name__ == "__main__":
    unittest.main()
