import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KOK_DIZIN = Path(__file__).resolve().parent.parent
os.environ.pop("WEBKONSOL_SOHBET", None)
os.environ["PANO_PROJELER"] = "genel:Genel,web:Web,api:API,analiz:Analiz,altyapi:Altyapı"   # örnek projeler
sys.path.insert(0, str(KOK_DIZIN))
import pano  # noqa: E402


class PanoOrtami(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        d = Path(self.gecici.name)
        self.ortam = {"PANO_DOSYA": str(d / "pano.json"), "PANO_OLAY_DOSYA": str(d / "olaylar.jsonl"),
                      "PANO_HAFIZA_DOSYA": str(d / "hafiza.md")}
        self.eski = {k: os.environ.get(k) for k in self.ortam}
        os.environ.update(self.ortam)

    def tearDown(self):
        for k, v in self.eski.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.gecici.cleanup()

    def olaylar(self):
        return [json.loads(s) for s in Path(self.ortam["PANO_OLAY_DOSYA"]).read_text().splitlines()]


class PanoTest(PanoOrtami):
    def test_ekle_varsayilanlar_ve_dogrulama(self):
        veri, k = pano.kart_ekle({"proje": "Web", "baslik": "  Deneme kartı "}, "test")
        self.assertEqual((k["id"], k["proje"], k["baslik"], k["durum"], k["oncelik"]),
                         (1, "web", "Deneme kartı", "sirada", "orta"))
        self.assertEqual(veri["rev"], 1)
        self.assertEqual(oct(Path(self.ortam["PANO_DOSYA"]).stat().st_mode & 0o777), "0o600")
        for hatali in ({"proje": "web"}, {"baslik": "x"}, {"proje": "yok", "baslik": "x"},
                       {"proje": "web", "baslik": "x", "durum": "uydurma"},
                       {"proje": "web", "baslik": "x", "oturum": "a b"},
                       {"proje": "web", "baslik": "x", "renk": "mavi"},
                       {"proje": "web", "baslik": "x" * 201}):
            with self.assertRaises(pano.PanoHatasi):
                pano.kart_ekle(hatali, "test")
        self.assertEqual(len(pano.oku()["kartlar"]), 1)          # hatalı işlem hiçbir şey yazmaz

    def test_guncelle_yalniz_verilen_alanlar(self):
        _, k = pano.kart_ekle({"proje": "api", "baslik": "B", "ozet": "özet kalsın"}, "test")
        _, k = pano.kart_guncelle(k["id"], {"durum": "yapiliyor"}, "test")
        self.assertEqual((k["durum"], k["ozet"]), ("yapiliyor", "özet kalsın"))
        pano.kart_guncelle(k["id"], {"baslik": "Yeni başlık", "oncelik": "yuksek"}, "test")
        turler = [(o["tur"], o.get("metin")) for o in self.olaylar()]
        self.assertEqual(turler[1], ("durum", "Sırada → Yapılıyor"))
        self.assertEqual(turler[2], ("guncelle", "baslik, oncelik"))

    def test_karar_siraya_gecer_ve_kayda_girer(self):
        _, k = pano.kart_ekle({"proje": "web", "baslik": "Tazeleme sıklığı", "durum": "karar",
                               "secenekler": ["12 saat", "24 saat"]}, "Claude-1")
        uzun = "24 saat — " + "gerekçe " * 40
        veri, k = pano.karar_ver(k["id"], uzun, "yonetici (web)")
        self.assertEqual((k["durum"], k["karar"]), ("sirada", uzun.strip()))
        self.assertEqual(veri["kararlar"][-1]["karar"], uzun.strip())
        self.assertEqual(self.olaylar()[-1]["metin"], uzun.strip())           # karar metni tam
        with self.assertRaises(pano.PanoHatasi):
            pano.karar_ver(k["id"], "   ", "test")

    def test_not_silme_zaman_dogrular(self):
        _, k = pano.kart_ekle({"proje": "web", "baslik": "N"}, "test")
        pano.not_ekle(k["id"], "birinci", "test")
        veri, k = pano.not_ekle(k["id"], "ikinci", "test")
        with self.assertRaises(pano.PanoHatasi):
            pano.not_sil(k["id"], 0, "1999-01-01T00:00:00+00:00", "test")
        _, k = pano.not_sil(k["id"], 0, k["notlar"][0]["zaman"], "test")
        self.assertEqual([n["metin"] for n in k["notlar"]], ["ikinci"])

    def test_deneme_alani_ve_sonucu(self):
        _, k = pano.kart_ekle({"proje": "web", "baslik": "Denenecek", "durum": "test", "deneme": "1. Aç\n2. Bas", "adres": "/pano"}, "Claude")
        self.assertEqual((k["deneme"], k["adres"]), ("1. Aç\n2. Bas", "/pano"))
        for adres in ("javascript:alert(1)", "//kotu.example", "ftp://x", "https://a b"):
            with self.assertRaises(pano.PanoHatasi):
                pano.kart_guncelle(k["id"], {"adres": adres}, "t")
        with self.assertRaises(pano.PanoHatasi):                                          # sorun varsa ne olduğu yazılmalı
            pano.deneme_sonucu(k["id"], False, " ", "yonetici")
        _, k2 = pano.deneme_sonucu(k["id"], False, "Düğme yok", "yonetici")
        self.assertEqual((k2["durum"], k2["notlar"][-1]["metin"]), ("sirada", "Denendi, sorun var: Düğme yok"))
        with self.assertRaises(pano.PanoHatasi):
            pano.deneme_sonucu(k["id"], True, "", "yonetici")                             # artık Test'te değil
        pano.kart_guncelle(k["id"], {"durum": "test"}, "Claude")
        self.assertEqual(pano.deneme_sonucu(k["id"], True, "", "yonetici")[1]["durum"], "bitti")

    def test_proje_rengi_ve_simgesi(self):
        ilk = {p["id"]: (p["renk"], p["simge"]) for p in pano.oku()["projeler"]}
        self.assertEqual(len({r for r, _ in ilk.values()}), len(ilk))                    # hepsi farklı renk
        _, p = pano.proje_ekle("İnce işler", "test")
        self.assertNotIn(p["renk"], {r for r, _ in ilk.values()})
        self.assertEqual(p["simge"], "İİ")
        _, p2 = pano.proje_ekle("Kaba işler", "test", kimlik=p["id"])                    # ad değişir, renk kalır
        self.assertEqual((p2["renk"], p2["simge"]), (p["renk"], "Kİ"))
        _, p3 = pano.proje_ekle("Kaba işler", "test", kimlik=p["id"], renk="gri", simge="★")
        self.assertEqual((p3["renk"], p3["simge"]), ("gri", "★"))
        _, p4 = pano.proje_ekle("Başka", "test", kimlik=p["id"])                         # elle verilen simge kalır
        self.assertEqual((p4["renk"], p4["simge"]), ("gri", "★"))
        self.assertEqual(pano.proje_ekle("Başka", "test", kimlik=p["id"], simge="")[1]["simge"], "Ba")
        self.assertEqual({p["id"]: (p["renk"], p["simge"]) for p in pano.oku()["projeler"] if p["id"] in ilk}, ilk)
        for hatali in ({"renk": "pembe"}, {"simge": "ABC"}):
            with self.assertRaises(pano.PanoHatasi):
                pano.proje_ekle("Başka", "test", kimlik=p["id"], **hatali)
        for i in range(12):                                                              # paletten çok proje de olur
            self.assertIn(pano.proje_ekle(f"Proje {i}", "test")[1]["renk"], pano.RENKLER)

    def test_sil_ve_projeler(self):
        _, k = pano.kart_ekle({"proje": "web", "baslik": "Silinecek"}, "test")
        pano.kart_sil(k["id"], "test")
        self.assertEqual(pano.oku()["kartlar"], [])
        with self.assertRaises(pano.PanoHatasi):
            pano.kart_sil(k["id"], "test")
        _, p = pano.proje_ekle("Yeni İş Çizelgesi", "test")
        self.assertEqual(p["id"], "yeni-is-cizelgesi")
        with self.assertRaises(pano.PanoHatasi):
            pano.proje_ekle("yeni iş çizelgesi", "test")
        _, p = pano.proje_ekle("Çizelge", "test", kimlik="yeni-is-cizelgesi")
        self.assertEqual(p["ad"], "Çizelge")
        _, k = pano.kart_ekle({"proje": "Çizelge", "baslik": "x"}, "test")          # adla da bulunur
        self.assertEqual(k["proje"], "yeni-is-cizelgesi")

    def test_hafiza_dosyasi_sirasi(self):
        pano.kart_ekle({"proje": "web", "baslik": "Düşük karar", "durum": "karar", "oncelik": "dusuk"}, "t")
        pano.kart_ekle({"proje": "api", "baslik": "Yüksek karar", "durum": "karar", "oncelik": "yuksek",
                        "secenekler": ["A", "B"]}, "t")
        pano.kart_ekle({"proje": "web", "baslik": "Süren iş", "durum": "yapiliyor", "oturum": "web"}, "t")
        pano.kart_ekle({"proje": "web", "baslik": "Biten iş", "durum": "bitti"}, "t")
        metin = Path(self.ortam["PANO_HAFIZA_DOSYA"]).read_text()
        self.assertIn("elle düzenleme", metin)
        self.assertLess(metin.index("## Karar bekleyenler"), metin.index("## Yapılıyor"))
        self.assertLess(metin.index("Yüksek karar"), metin.index("Düşük karar"))
        self.assertIn("seçenekler: A / B", metin)
        self.assertIn("oturum `web`", metin)
        self.assertIn("#4 Web — Biten iş", metin)
        self.assertNotIn("http", metin)                                            # gizli yol yazılmaz
        ozet = pano.ozet_metni(pano.oku())
        self.assertLess(ozet.index("Karar bekliyor (2)"), ozet.index("Yapılıyor (1)"))

    def test_eszamanli_yazim_bozulmaz(self):
        betik = ("import sys; sys.path.insert(0, sys.argv[1]); import pano\n"
                 "for i in range(20): pano.kart_ekle({'proje': 'web', 'baslik': sys.argv[2] + str(i)}, sys.argv[2])")
        surecler = [subprocess.Popen([sys.executable, "-c", betik, str(KOK_DIZIN), ad], env=os.environ.copy())
                    for ad in ("a", "b")]
        for s in surecler:
            self.assertEqual(s.wait(timeout=60), 0)
        veri = pano.oku()
        self.assertEqual(len(veri["kartlar"]), 40)
        self.assertEqual(sorted(k["id"] for k in veri["kartlar"]), list(range(1, 41)))
        self.assertEqual(veri["rev"], 40)
        self.assertEqual(len(self.olaylar()), 40)

    def test_komut_satiri(self):
        def calistir(*arg):
            cikti = io.StringIO()
            with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(io.StringIO()):
                kod = pano.main(["--yazan", "Claude-test", *arg])
            return kod, cikti.getvalue()
        self.assertEqual(calistir("ekle", "--proje", "api", "--baslik", "CLI kartı", "--durum", "karar",
                                  "--secenek", "Evet", "--secenek", "Hayır")[0], 0)
        kod, cikti = calistir("bekleyen")
        self.assertIn("#1 [API] Karar bekliyor", cikti)
        self.assertEqual(calistir("sil", "1")[0], 2)                               # --evet şart
        self.assertEqual(calistir("kararver", "1", "Evet")[0], 0)
        kod, cikti = calistir("goster", "1")
        self.assertIn("karar: Evet", cikti)
        self.assertIn("yazan: Claude-test", cikti)
        kod, cikti = calistir("olaylar", "--tur", "karar")
        self.assertIn("Evet", cikti)
        self.assertEqual(calistir("ekle", "--proje", "olmayan", "--baslik", "x")[0], 2)




class SohbetBagiTest(PanoOrtami):
    """Bir sohbetten çok görev, kendiliğinden bağlama ve tur sonu denetimi."""
    SID = "ab12cd34"

    def setUp(self):
        super().setUp()
        os.environ["WEBKONSOL_SOHBET"] = self.SID
        self.hafiza = Path(self.gecici.name) / "memory"
        self.hafiza.mkdir()

    def tearDown(self):
        os.environ.pop("WEBKONSOL_SOHBET", None)
        super().tearDown()

    def kart(self, no):
        return next(k for k in pano.oku()["kartlar"] if k["id"] == no)

    def girdi(self, *araclar, **ek):
        yol = Path(self.gecici.name) / "konusma.jsonl"
        satirlar = [{"type": "user", "timestamp": "2020-01-01T00:00:00Z", "message": {"content": "eski mesaj"}},
                    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Write", "input": {}}]}},
                    {"type": "user", "timestamp": pano.simdi(), "message": {"content": "yeni mesaj"}}]
        for ad, girdi in araclar:
            satirlar += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": ad, "input": girdi}]}},
                         {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}]
        yol.write_text("\n".join(json.dumps(s) for s in satirlar) + "\n")
        return {"transcript_path": str(yol), "stop_hook_active": False, **ek}

    def denetle(self, *araclar, **ek):
        return pano.tur_sonu(self.girdi(*araclar, **ek), hafiza_dizini=self.hafiza)

    def test_bir_sohbet_cok_kart(self):
        for b in ("bir", "iki"):
            pano.kart_ekle({"proje": "web", "baslik": b}, "Claude")
        os.environ.pop("WEBKONSOL_SOHBET")
        pano.kart_ekle({"proje": "web", "baslik": "elle"}, "yonetici")
        self.assertEqual([k["id"] for k in pano.sohbet_kartlari(pano.oku(), self.SID)], [1, 2])
        os.environ["WEBKONSOL_SOHBET"] = self.SID
        pano.kart_guncelle(3, {"durum": "yapiliyor"}, "Claude")     # işi üstlenince bağlanır ve öne geçer
        self.assertEqual([k["id"] for k in pano.sohbet_kartlari(pano.oku(), self.SID)][0], 3)
        self.assertEqual(self.olaylar()[-1]["sohbet"], self.SID)

    def test_ara_ver_ve_surdur(self):
        for b in ("bir", "iki", "üç"):
            pano.kart_ekle({"proje": "web", "baslik": b, "durum": "yapiliyor"}, "Claude")
        pano.kart_guncelle(3, {"durum": "test"}, "Claude")
        pano.ara_ver(self.SID, "yanıt durduruldu")
        self.assertEqual([self.kart(i)["durum"] for i in (1, 2, 3)], ["sirada", "sirada", "test"])
        pano.kart_guncelle(2, {"durum": "sirada"}, "yonetici")          # kullanıcı elle sıraya koydu: geri dönmez
        pano.surdur(self.SID)
        self.assertEqual([self.kart(i)["durum"] for i in (1, 2, 3)], ["yapiliyor", "sirada", "test"])
        rev = pano.oku()["rev"]
        pano.surdur(self.SID)
        self.assertEqual(pano.oku()["rev"], rev)

    def test_tur_sonu(self):
        self.assertEqual(self.denetle(), "")                        # yalnız konuşma (önceki turun aracı sayılmaz)
        self.assertEqual(self.denetle(("Bash", {"command": "ls"})), "")
        u = self.denetle(("Edit", {"file_path": "/x"}))
        self.assertIn("Pano'ya işlenmedi", u)
        self.assertIn("hafızaya yazılmadı", u)
        self.assertEqual(self.denetle(("Edit", {}), stop_hook_active=True), "")
        for komut in ("printf 'x' > a.txt", "sed -i s/a/b/ f", "ssh k 'systemctl restart x'", "git commit -m x", "cat <<E >> f\nE"):
            self.assertIn("işlenmedi", self.denetle(("Bash", {"command": komut})), komut)
        for komut in ("ls 2>/dev/null", "grep x f 2>&1 | head", "git status", "systemctl status x", "cat a > /dev/null",
                      "pano ekle --baslik 'a -> b'", "awk '$1 >= 3' f", "python3 -c \"re.findall('<w:t[^>]*>x</w:t>', s)\""):
            self.assertEqual(self.denetle(("Bash", {"command": komut})), "", komut)
        g = self.girdi(("Edit", {"file_path": str(self.hafiza / "proje-x.md")}))
        (self.hafiza / "proje-x.md").write_text("not")
        pano.kart_ekle({"proje": "web", "baslik": "iş", "durum": "yapiliyor"}, "Claude")
        u = pano.tur_sonu(g, hafiza_dizini=self.hafiza)
        self.assertIn("#1 iş", u)
        self.assertNotIn("hafızaya", u)
        self.assertNotIn("işlenmedi", u)
        self.assertEqual(pano.tur_sonu({**g, "background_tasks": [{"id": "x"}]}, hafiza_dizini=self.hafiza), "")
        pano.kart_guncelle(1, {"durum": "bitti"}, "Claude")
        self.assertEqual(pano.tur_sonu(g, hafiza_dizini=self.hafiza), "")
        os.environ.pop("WEBKONSOL_SOHBET")
        self.assertEqual(self.denetle(("Edit", {})), "")            # terminaldeki oturumlara karışmaz


if __name__ == "__main__":
    unittest.main()
