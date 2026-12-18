import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
import gzip
import tarfile
import zipfile
from pathlib import Path

KOK_DIZIN = Path(__file__).resolve().parent.parent
os.environ.pop("WEBKONSOL_SOHBET", None)
os.environ["PANO_PROJELER"] = "genel:Genel,web:Web,api:API,analiz:Analiz,altyapi:Altyapı"   # örnek projeler
sys.path.insert(0, str(KOK_DIZIN))
import dosya  # noqa: E402
import sohbet  # noqa: E402

SAHTE = str(Path(__file__).resolve().parent / "sahte_claude.py")


def bekle_bitsin(yon, sid, sure=15, sonra=0):
    bitis = time.monotonic() + sure
    olaylar = []
    while time.monotonic() < bitis:
        yeni, sonra, durum = yon.olaylari_bekle(sid, sonra, 1.0)
        olaylar += yeni
        if any(o["tur"] == "bitti" for o in yeni):
            return olaylar
    raise AssertionError(f"yanıt bitmedi: {[o['tur'] for o in olaylar]}")


class SohbetTest(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.d = Path(self.gecici.name)
        self.eski_claude = sohbet.CLAUDE
        sohbet.CLAUDE = SAHTE
        os.chmod(SAHTE, 0o755)
        self.kayit = self.d / "arg.jsonl"
        os.environ["SAHTE_CLAUDE_KAYIT"] = str(self.kayit)
        os.environ["SAHTE_CLAUDE_KONUSMA"] = str(self.d / "konusma")
        self.eski_kayitlar, sohbet.CLAUDE_KAYITLARI = sohbet.CLAUDE_KAYITLARI, self.d / "konusma"
        self.bildirimler = []
        self.yon = sohbet.Yonetici(self.d / "sohbetler", bildir=lambda s, k, o: self.bildirimler.append((s["id"], k, o)))

    def tearDown(self):
        sohbet.CLAUDE = self.eski_claude
        os.environ.pop("SAHTE_CLAUDE_KAYIT", None)
        os.environ.pop("SAHTE_CLAUDE_KONUSMA", None)
        sohbet.CLAUDE_KAYITLARI = self.eski_kayitlar
        for c in list(self.yon.calisan.values()):
            try:
                os.killpg(c.surec.pid, 9)
            except OSError:
                pass
        bitis = time.monotonic() + 5
        while self.yon.calisan and time.monotonic() < bitis:
            time.sleep(0.02)
        self.gecici.cleanup()

    def test_mesaj_akisi_ve_kayit(self):
        s = self.yon.olustur("Deneme", "/tmp")
        self.yon.gonder(s["id"], "selam", "web")
        olaylar = bekle_bitsin(self.yon, s["id"])
        turler = [o["tur"] for o in olaylar]
        self.assertEqual(turler[:2], ["kullanici", "basladi"])
        self.assertIn("parca", turler)
        self.assertEqual("".join(o["metin"] for o in olaylar if o["tur"] == "parca"), "Merhaba")
        k = self.yon.getir(s["id"])
        self.assertEqual(k["durum"], "hazir")
        self.assertEqual([m["rol"] for m in k["mesajlar"]], ["kullanici", "claude", "arac", "claude"])
        arac = k["mesajlar"][2]
        self.assertEqual((arac["ad"], arac["metin"], arac["sonuc"]), ("Bash", "ls /tmp", "dosya1\ndosya2"))
        self.assertAlmostEqual(k["maliyet"], 0.01)
        self.assertTrue(k["baslatildi"])
        disk = json.loads((self.d / "sohbetler" / f"{s['id']}.json").read_text())
        self.assertEqual(len(disk["mesajlar"]), 4)
        self.assertEqual(oct((self.d / "sohbetler" / f"{s['id']}.json").stat().st_mode & 0o777), "0o600")
        self.assertEqual(self.bildirimler[-1][1], "web")

    def test_arka_plan_isi_bitene_kadar_surec_acik_kalir(self):
        s = self.yon.olustur("Deneme", "/tmp")
        self.yon.gonder(s["id"], "arka plan araçsız", "pano")
        olaylar = bekle_bitsin(self.yon, s["id"])
        self.assertIn("arka_plan", [o["tur"] for o in olaylar])
        k = self.yon.getir(s["id"])
        self.assertEqual(k["durum"], "hazir")
        metinler = [m.get("metin", "") for m in k["mesajlar"]]
        self.assertTrue(any(m.startswith("Arka planda 1 iş sürüyor") for m in metinler))
        self.assertIn("Arka plan işi tamamlandı.", metinler)          # bildirim turu aynı süreçte koştu
        self.assertEqual(len(self.kayit.read_text().splitlines()), 1)
        ara = [o for _, _, o in self.bildirimler if o.get("tur") == "tur_bitti"]
        self.assertEqual(ara[0]["durum"], "calisiyor")                  # bildirim: ilk tur bitti, iş sürüyor

    def test_arka_plan_beklerken_yazilan_mesaj_ayni_surecte(self):
        s = self.yon.olustur("Deneme", "/tmp")
        self.yon.gonder(s["id"], "uzun arka plan araçsız", "web")
        bitis = time.monotonic() + 10
        while not any(m.get("metin", "").startswith("Arka planda") for m in self.yon.getir(s["id"])["mesajlar"]):
            self.assertLess(time.monotonic(), bitis)
            time.sleep(0.05)
        self.yon.gonder(s["id"], "yankı araçsız ara soru", "web")
        bekle_bitsin(self.yon, s["id"])
        metinler = [m.get("metin", "") for m in self.yon.getir(s["id"])["mesajlar"]]
        self.assertTrue(any("ara soru" in m and m.startswith("Aldım") for m in metinler))
        self.assertIn("Arka plan işi tamamlandı.", metinler)
        self.assertEqual(len(self.kayit.read_text().splitlines()), 1)

    def test_arka_plan_suresi_dolunca_surec_kapanir(self):
        eski, sohbet.ARKA_PLAN_AZAMI_SN = sohbet.ARKA_PLAN_AZAMI_SN, 0.3
        try:
            s = self.yon.olustur("Deneme", "/tmp")
            self.yon.gonder(s["id"], "uzun arka plan araçsız", "web")
            bekle_bitsin(self.yon, s["id"])
            k = self.yon.getir(s["id"])
            self.assertEqual(k["durum"], "hazir")
            self.assertNotIn("Arka plan işi tamamlandı.", [m.get("metin", "") for m in k["mesajlar"]])
        finally:
            sohbet.ARKA_PLAN_AZAMI_SN = eski

    def test_ikinci_mesaj_resume(self):
        s = self.yon.olustur("Deneme", "/tmp")
        self.yon.gonder(s["id"], "bir", "web")
        bekle_bitsin(self.yon, s["id"])
        sonra = self.yon.getir(s["id"])["olay_sonraki"]      # ilk yanıtın "bitti" olayını yeniden okuma
        self.yon.gonder(s["id"], "iki", "pano")
        bekle_bitsin(self.yon, s["id"], sonra=sonra)
        argler = [json.loads(x) for x in self.kayit.read_text().splitlines()]
        self.assertIn("--session-id", argler[0])
        self.assertIn("--resume", argler[1])
        self.assertEqual(argler[0][argler[0].index("--session-id") + 1], argler[1][argler[1].index("--resume") + 1])
        self.assertIn("--permission-mode", argler[0])
        self.assertEqual(argler[0][argler[0].index("--permission-mode") + 1], "auto")
        self.assertEqual(self.yon.getir(s["id"])["mesajlar"][-4]["kaynak"], "pano")

    def test_durdurma_sirayi_geri_verir(self):
        s = self.yon.olustur("Uzun", "/tmp")
        self.assertEqual(self.yon.gonder(s["id"], "uyu biraz", "web")["sirada"], 0)
        self.assertEqual(self.yon.gonder(s["id"], "araya", "web")["sirada"], 1)
        self.assertEqual(self.yon.gonder(s["id"], "bir daha", "pano")["sirada"], 2)
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.sil(s["id"])
        time.sleep(0.4)
        self.assertEqual([m["metin"] for m in self.yon.durdur(s["id"])], ["araya", "bir daha"])
        bekle_bitsin(self.yon, s["id"])
        k = self.yon.getir(s["id"])
        self.assertEqual(k["durum"], "hazir")
        self.assertIn("durduruldu", k["mesajlar"][-1]["metin"])
        self.assertEqual(k["sira"], [])
        self.assertEqual(len(self.kayit.read_text().splitlines()), 1)           # sıradakiler için süreç açılmadı

    def bekle(self, kosul, sure=10):
        bitis = time.monotonic() + sure
        while time.monotonic() < bitis:
            if kosul():
                return
            time.sleep(0.03)
        self.fail("koşul gerçekleşmedi")

    def kullanici(self, sid):
        return [m["metin"] for m in self.yon.getir(sid)["mesajlar"] if m["rol"] == "kullanici"]

    def test_calisirken_yazilan_mesaj_is_arasinda_okunur(self):
        s = self.yon.olustur("Sıra", "/tmp")
        self.yon.gonder(s["id"], "yavaş iş", "web")
        self.yon.gonder(s["id"], "ek bilgi", "pano")
        disk = json.loads((self.d / "sohbetler" / f"{s['id']}.json").read_text())
        self.assertEqual([m["metin"] for m in disk["sira"]], ["ek bilgi"])       # okunmadan önce diskte
        self.bekle(lambda: self.bildirimler)
        k = self.yon.getir(s["id"])
        self.assertEqual([m["rol"] for m in k["mesajlar"]], ["kullanici", "claude", "arac", "kullanici", "claude"])
        self.assertEqual((k["sira"], k["durum"]), ([], "hazir"))
        self.assertEqual([b[1] for b in self.bildirimler], ["pano"])          # tek yanıt
        self.assertEqual(len(self.kayit.read_text().splitlines()), 1)

    def test_yanit_bitince_siradakiler_sirayla(self):
        s = self.yon.olustur("Sıra", "/tmp")
        self.yon.gonder(s["id"], "yavaş araçsız", "web")
        for m in ("iki", "üç"):
            self.yon.gonder(s["id"], m, "pano")
        self.bekle(lambda: len(self.bildirimler) == 2)
        self.assertEqual(self.kullanici(s["id"]), ["yavaş araçsız", "iki", "üç"])
        self.assertEqual([(b[1], b[2]["tur"]) for b in self.bildirimler], [("web", "tur_bitti"), ("pano", "bitti")])
        self.assertAlmostEqual(self.yon.getir(s["id"])["maliyet"], 0.01)          # süreç toplamı, tur başına değil
        self.assertEqual(self.yon.calisan, {})

    def test_siradan_cikar(self):
        s = self.yon.olustur("Sıra", "/tmp")
        self.yon.gonder(s["id"], "yavaş araçsız", "web")
        mid = self.yon.gonder(s["id"], "vazgeçtim", "web")["id"]
        self.yon.siradan_cikar(s["id"], mid)
        self.assertEqual(self.yon.getir(s["id"])["sira"], [])
        self.bekle(lambda: self.bildirimler)
        self.assertEqual(self.kullanici(s["id"]), ["yavaş araçsız"])
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.siradan_cikar(s["id"], mid)

    # ------------------------------------------------ hemen gönderme

    def test_hemen_yaniti_keser_siranin_onune_gecer(self):
        s = self.yon.olustur("Hemen", "/tmp")
        self.yon.gonder(s["id"], "uyu", "web")
        self.yon.gonder(s["id"], "sıradaki araçsız", "web")
        time.sleep(0.5)
        bas = time.monotonic()
        self.yon.gonder(s["id"], "acil araçsız", "web", hemen=True)
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertLess(time.monotonic() - bas, 5)
        k = self.yon.getir(s["id"])
        self.assertEqual(self.kullanici(s["id"]), ["uyu", "acil araçsız", "sıradaki araçsız"])
        self.assertEqual((k["durum"], k["sira"]), ("hazir", []))
        self.assertEqual(sum("yarıda kesildi" in m["metin"] for m in k["mesajlar"]), 1)
        self.assertEqual(len(self.kayit.read_text().splitlines()), 1)            # aynı süreçte

    def test_siradaki_mesaj_one_alinir(self):
        s = self.yon.olustur("Hemen", "/tmp")
        self.yon.gonder(s["id"], "uyu", "web")
        self.yon.gonder(s["id"], "bir araçsız", "web")
        mid = self.yon.gonder(s["id"], "iki araçsız", "pano")["id"]
        time.sleep(0.5)
        self.yon.hemen(s["id"], mid)
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertEqual(self.kullanici(s["id"]), ["uyu", "iki araçsız", "bir araçsız"])
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.hemen(s["id"], mid)

    def test_hemen_bostayken_normal_gonderir(self):
        s = self.yon.olustur("Hemen", "/tmp")
        self.assertEqual(self.yon.gonder(s["id"], "selam", "web", hemen=True)["sirada"], 0)
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertEqual(self.yon.getir(s["id"])["durum"], "hazir")

    def test_sure_sayaci(self):
        self.assertEqual([sohbet.sure_metni(x) for x in (0.4, 59.9, 252, 3900)], ["0 sn", "59 sn", "4 dk 12 sn", "1 sa 5 dk"])
        s = self.yon.olustur("Süre", "/tmp")
        self.assertIsNone(self.yon.getir(s["id"])["calisma_basi"])
        bas = time.time()
        self.yon.gonder(s["id"], "yavaş araçsız", "web")
        self.yon.gonder(s["id"], "ikinci", "web")
        self.assertAlmostEqual(self.yon.liste()[0]["calisma_basi"], bas, delta=1)
        self.bekle(lambda: "ikinci" in self.kullanici(s["id"]))
        self.assertGreater(self.yon.getir(s["id"])["calisma_basi"], bas + 1.4)    # yeni turda sayaç sıfırlandı
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        k = self.yon.getir(s["id"])
        sureler = [m["tur_sn"] for m in k["mesajlar"] if "tur_sn" in m]
        self.assertEqual((len(sureler), k["calisma_basi"]), (2, None))
        self.assertGreater(sureler[0], 1.4)
        self.assertIn("sn", next(m for m in k["mesajlar"] if m["rol"] == "arac"))
        self.yon.gonder(s["id"], "uyu", "web")
        time.sleep(0.4)
        self.yon.durdur(s["id"])
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertEqual(sum("tur_sn" in m for m in self.yon.getir(s["id"])["mesajlar"]), 3)   # durdurulunca da yazılır

    # ------------------------------------------------ geri alma

    def yolla(self, sid, metin):
        self.yon.gonder(sid, metin, "web")
        self.bekle(lambda: sid not in self.yon.calisan)

    def argler(self):
        return [json.loads(x) for x in self.kayit.read_text().splitlines()]

    def test_geri_al_konusmayi_sarar(self):
        s = self.yon.olustur("Geri", "/tmp")
        self.yolla(s["id"], "bir")
        uzunluk = len(self.yon.getir(s["id"])["mesajlar"])
        kayit = next((self.d / "konusma").glob("*/*.jsonl"))
        son = json.loads(kayit.read_text().splitlines()[-1])["uuid"]
        self.yolla(s["id"], "iki")
        self.assertEqual(self.yon.geri_al(s["id"]), [{"metin": "iki", "gorseller": []}])
        k = self.yon.getir(s["id"])
        self.assertEqual((len(k["mesajlar"]), k["kes"]), (uzunluk, son))
        self.yolla(s["id"], "iki yeni")
        a = self.argler()[-1]
        self.assertEqual(a[a.index("--resume-session-at") + 1], son)
        self.assertIsNone(self.yon.getir(s["id"])["kes"])
        self.yolla(s["id"], "üç")
        self.assertNotIn("--resume-session-at", self.argler()[-1])               # yeni dal kayıtta: düz --resume
        self.assertEqual(self.kullanici(s["id"]), ["bir", "iki yeni", "üç"])

    def test_geri_al_ilk_mesaj_temiz_oturum(self):
        s = self.yon.olustur("Geri", "/tmp")
        eski = s["oturum_id"]
        self.yolla(s["id"], "bir")
        self.yon.geri_al(s["id"])
        k = self.yon.getir(s["id"])
        self.assertEqual((k["mesajlar"], k["baslatildi"]), ([], False))
        self.assertNotEqual(k["oturum_id"], eski)
        self.yolla(s["id"], "yeni")
        self.assertIn("--session-id", self.argler()[-1])

    def test_geri_al_calisirken_durdurur_sirayi_verir(self):
        s = self.yon.olustur("Geri", "/tmp")
        self.yolla(s["id"], "bir")
        self.yon.gonder(s["id"], "uyu", "web")
        self.yon.gonder(s["id"], "sıradaki", "web")
        time.sleep(0.4)
        self.assertEqual([m["metin"] for m in self.yon.geri_al(s["id"])], ["uyu", "sıradaki"])
        k = self.yon.getir(s["id"])
        self.assertEqual((self.kullanici(s["id"]), k["sira"], k["durum"]), (["bir"], [], "hazir"))
        self.assertEqual(self.yon.calisan, {})

    def test_geri_al_kayda_gecmeden(self):
        s = self.yon.olustur("Geri", "/tmp")
        self.yolla(s["id"], "bir")
        self.yon.gonder(s["id"], "uyu", "web")
        self.yon.geri_al(s["id"])                                                # süreç daha okumadan
        self.assertEqual(self.kullanici(s["id"]), ["bir"])
        self.yolla(s["id"], "iki")
        self.assertEqual(self.kullanici(s["id"]), ["bir", "iki"])

    def test_duzenle_ve_yeniden_uret(self):
        s = self.yon.olustur("Düzenle", "/tmp")
        self.yolla(s["id"], "bir")
        self.yolla(s["id"], "iki")
        ikinci = [m for m in self.yon.getir(s["id"])["mesajlar"] if m["rol"] == "kullanici"][1]
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.mesaji_duzenle(s["id"], ikinci["id"], "  ")                    # boş metin: hiçbir şey silinmez
        self.assertEqual(self.kullanici(s["id"]), ["bir", "iki"])
        r = self.yon.mesaji_duzenle(s["id"], ikinci["id"], "iki düzeltilmiş")
        self.assertEqual((r["sirada"], r["geri"]), (0, []))
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertEqual(self.kullanici(s["id"]), ["bir", "iki düzeltilmiş"])
        a = self.argler()[-1]
        self.assertIn("--resume-session-at", a)                                  # konuşma o mesajın öncesinden sürdü
        yanit = lambda: [m["metin"] for m in self.yon.getir(s["id"])["mesajlar"] if m["rol"] == "claude"]
        once = len(yanit())
        self.yon.mesaji_duzenle(s["id"], None)                                          # yeniden üret: aynı metin
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertEqual(self.kullanici(s["id"]), ["bir", "iki düzeltilmiş"])
        self.assertEqual(len(yanit()), once)

    def test_once_sonra(self):
        s = self.yon.olustur("G", "/tmp")
        for ad in ("a", "b"):
            (self.d / f"{ad}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + ad.encode() * 40)
        self.yolla(s["id"], f"önce sonra: {self.d}/a.png {self.d}/b.png")
        self.assertIn("Önce/sonra görseli", (a := self.argler()[-1])[a.index("--append-system-prompt") + 1])
        m = next(x for x in self.yon.getir(s["id"])["mesajlar"] if x.get("karsi"))
        k = m["karsi"][0]
        self.assertEqual((m["metin"], k["baslik"], m["gorseller"]), ("Sayfa yenilendi.", "Giriş sayfası", [k["once"], k["sonra"]]))
        self.assertTrue(self.yon.gorsel_yolu(s["id"], k["once"]).read_bytes().endswith(b"aaaa"))
        self.yon.once_sonra_karar(s["id"], k["sonra"], False)
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertIn("geri al", self.kullanici(s["id"])[-1])
        self.assertIn("Önce/sonra görseli: Giriş sayfası (geri alınması istendi)", self.yon.disa_aktar(s["id"]))
        with self.assertRaises(sohbet.SohbetHatasi):                              # ikinci kez yanıtlanmaz
            self.yon.once_sonra_karar(s["id"], k["sonra"], True)
        (self.d / "c.png").write_text("görsel değil")                             # görsel olmayan ya da olmayan dosya: kart yok, not var
        for kotu in ("c.png", "yok.png"):
            self.yolla(s["id"], f"önce sonra: {self.d}/a.png {self.d}/{kotu}")
            son = [x for x in self.yon.getir(s["id"])["mesajlar"] if "Sayfa yenilendi" in x["metin"]][-1]
            self.assertNotIn("karsi", son)
            self.assertIn("eklenemedi", son["metin"])

    def test_dallandir(self):
        s = self.yon.olustur("Ana", "/tmp")
        for x in ("bir", "iki", "üç"):
            self.yolla(s["id"], x)
        asil = json.dumps(self.yon.getir(s["id"])["mesajlar"])
        iki, uc = [m for m in self.yon.getir(s["id"])["mesajlar"] if m["rol"] == "kullanici"][1:]
        d = self.yon.dallandir(s["id"], iki["id"])
        self.assertEqual((d["metin"], self.kullanici(d["id"])), ("iki", ["bir"]))
        self.assertEqual(self.yon.getir(d["id"])["ad"], "Ana · dal")
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.screene_hazirla(d["id"])                                     # dal henüz kurulmadı
        self.yolla(d["id"], "başka iki")
        a = self.argler()[-1]
        self.assertEqual(a[a.index("--resume") + 1], s["oturum_id"])
        self.assertIn("--fork-session", a)
        self.assertEqual(a[a.index("--session-id") + 1], self.yon.getir(d["id"])["oturum_id"])
        self.yolla(d["id"], "devam")
        a = self.argler()[-1]
        self.assertNotIn("--fork-session", a)                                     # sonraki mesaj kendi kaydından sürer
        self.assertEqual(a[a.index("--resume") + 1], self.yon.getir(d["id"])["oturum_id"])
        self.assertEqual(json.dumps(self.yon.getir(s["id"])["mesajlar"]), asil)   # asıl sohbet değişmedi
        # sondan dal, sonra dalda (kurulmadan) geri alma: kesme yeri asıl oturumda bulunur
        e = self.yon.dallandir(s["id"])
        self.assertEqual((e["metin"], self.kullanici(e["id"])), ("", ["bir", "iki", "üç"]))
        self.assertEqual(self.yon.getir(e["id"])["ad"], "Ana · dal 2")
        once = self.yon.getir(e["id"])["dal"]["kes"]
        self.yon.geri_al(e["id"], uc["id"])
        self.assertNotEqual(self.yon.getir(e["id"])["dal"]["kes"], once)
        self.yolla(e["id"], "dört")
        self.assertEqual(self.kullanici(e["id"]), ["bir", "iki", "dört"])
        self.assertIn("--fork-session", self.argler()[-1])
        # ilk mesajdan dal: temiz sohbet, metin yazma alanına
        ilk = next(m for m in self.yon.getir(s["id"])["mesajlar"] if m["rol"] == "kullanici")
        f = self.yon.dallandir(s["id"], ilk["id"])
        self.assertEqual((f["metin"], self.yon.getir(f["id"])["mesajlar"]), ("bir", []))
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.dallandir(s["id"], "yok")

    def test_geri_alinamayanlar(self):
        s = self.yon.olustur("Geri", "/tmp")
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.geri_al(s["id"])
        self.yolla(s["id"], "bir")
        self.yolla(s["id"], "iki")
        kayit = next((self.d / "konusma").glob("*/*.jsonl"))
        with open(kayit, "a") as f:
            f.write(json.dumps({"type": "system", "subtype": "compact_boundary", "uuid": "x", "parentUuid": None}) + "\n")
        with self.assertRaisesRegex(sohbet.SohbetHatasi, "özetlendi"):
            self.yon.geri_al(s["id"])
        self.assertEqual(self.kullanici(s["id"]), ["bir", "iki"])                # hata konuşmayı bozmaz
        self.yon.sohbetler[s["id"]]["mesajlar"][0].pop("id")                     # eski sürümden kalan mesaj
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.geri_al(s["id"], "yok")

    def test_kesme_noktasi_araya_okunan_mesaj(self):
        yol = self.d / "konusma" / "p" / "o1.jsonl"
        yol.parent.mkdir(parents=True)
        yol.write_text("\n".join(json.dumps(x) for x in (
            {"type": "attachment", "uuid": "h", "parentUuid": None}, {"type": "user", "uuid": "m1", "parentUuid": "h"},
            {"type": "user", "uuid": "sonuc", "parentUuid": "m1"},
            {"type": "attachment", "uuid": "a", "parentUuid": "sonuc", "attachment": {"type": "queued_command", "source_uuid": "m2"}})))
        self.assertEqual(sohbet.kesme_noktasi("o1", "m2"), "sonuc")
        self.assertIsNone(sohbet.kesme_noktasi("o1", "m1"))                      # öncesinde yalnız kanca çıktısı var

    # ------------------------------------------------ görseller

    PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50

    def test_claude_dosya_verir(self):
        """Yanıttaki [[dosya: …]] satırı sohbete indirilebilir ek olur; satır metinden silinir."""
        rapor, resim, kotu = self.d / "Rapor-2026.pdf", self.d / "grafik.png", self.d / "betik.sh"
        rapor.write_bytes(b"%PDF-1.4 deneme")
        resim.write_bytes(self.PNG)
        kotu.write_text("rm -rf /")
        s = self.yon.olustur("Dosyalı", "/tmp")
        self.yon.gonder(s["id"], f"dosyayı ver: {rapor} {resim} {kotu} {self.d}/yok.pdf {self.d} goreli.pdf", "web")
        olaylar = bekle_bitsin(self.yon, s["id"])
        m = [x for x in self.yon.getir(s["id"])["mesajlar"] if x["rol"] == "claude" and x.get("gorseller")][-1]
        self.assertNotIn("[[dosya:", m["metin"])
        self.assertIn(f"[[ek:{m['gorseller'][0]}]]\n[[ek:{m['gorseller'][1]}]]", m["metin"])   # web karta çevirir
        self.assertTrue(m["metin"].startswith("Hazırladım."))
        for parca in ("betik.sh eklenemedi", "yok.pdf eklenemedi: bulunamadı", "eklenemedi: düz dosya değil",
                      "goreli.pdf eklenemedi: yol mutlak olmalı"):
            self.assertIn(parca, m["metin"])
        belge, gorsel = m["gorseller"]
        self.assertRegex(belge, r"^[0-9a-f]{16}-Rapor-2026\.pdf$")
        self.assertRegex(gorsel, r"^[0-9a-f]{16}\.png$")
        self.assertEqual(self.yon.gorsel_yolu(s["id"], belge).read_bytes(), b"%PDF-1.4 deneme")
        self.assertTrue(any(o["tur"] == "claude" and o.get("gorseller") == [belge, gorsel] for o in olaylar))
        self.assertIn("[[dosya: /mutlak/yol]]", sohbet.SISTEM_NOTU)

    def test_gorsel(self):
        s = self.yon.olustur("Görsel", "/tmp")
        ad = self.yon.gorsel_ekle(s["id"], self.PNG)
        yol = self.yon.gorsel_yolu(s["id"], ad)
        self.assertEqual((oct(yol.stat().st_mode & 0o777), oct(yol.parent.stat().st_mode & 0o777)), ("0o600", "0o700"))
        self.yon.gonder(s["id"], "", "web", [ad])                                 # metinsiz de olur
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertEqual(self.yon.getir(s["id"])["mesajlar"][0]["gorseller"], [ad])
        self.assertIn("image/png", next((self.d / "konusma").glob("*/*.jsonl")).read_text())
        self.assertEqual(self.yon.geri_al(s["id"]), [{"metin": "", "gorseller": [ad]}])
        self.yon.sil(s["id"])
        self.assertFalse(yol.parent.exists())

    @staticmethod
    def zip(**dosyalar):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for ad, veri in dosyalar.items():
                z.writestr(ad.replace("__", "/").replace("_ct", "[Content_Types].xml"), veri)
        return b.getvalue()

    def test_belge(self):
        s = self.yon.olustur("Belgeli", "/tmp")
        docx = self.zip(_ct="<x/>", word__document="<x/>")
        ad = self.yon.dosya_ekle(s["id"], "../../etc/Teklif \u202e (son).DOCX", docx)
        self.assertRegex(ad, r"^[0-9a-f]{16}-Teklif _ \(son\)\.docx$")
        yol = self.yon.gorsel_yolu(s["id"], ad)
        self.assertEqual((yol.read_bytes(), yol.stat().st_mode & 0o777, yol.parent.name), (docx, 0o600, f"{s['id']}.gorsel"))
        metin = self.yon._icerik(s["id"], {"metin": "özetle", "gorseller": [ad]})
        self.assertTrue(metin.startswith("özetle\n\n[webkonsol"))
        self.assertIn(str(yol), metin)
        self.yon.gonder(s["id"], "", "web", [ad])
        bekle_bitsin(self.yon, s["id"])
        self.assertEqual(self.yon.getir(s["id"])["mesajlar"][0]["gorseller"], [ad])
        for iyi, veri in (("a.pdf", b"%PDF-1.7 x"), ("a.csv", "ş;1".encode()), ("a.txt", "selam".encode("utf-16")),
                          ("a.xlsx", self.zip(_ct="", xl__workbook=""))):
            self.yon.dosya_ekle(s["id"], iyi, veri)

    @staticmethod
    def tar(kip="w", **dosyalar):
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode=kip) as t:
            for ad, veri in dosyalar.items():
                bilgi = tarfile.TarInfo(ad.replace("__", "/").replace("_up", ".."))
                if veri is None:
                    bilgi.type, bilgi.linkname = tarfile.SYMTYPE, "/etc/passwd"
                    t.addfile(bilgi)
                else:
                    bilgi.size = len(veri)
                    t.addfile(bilgi, io.BytesIO(veri))
        return b.getvalue()

    def test_arsiv(self):
        s = self.yon.olustur("Arşivli", "/tmp")
        for ad, veri in (("proje.zip", self.zip(src__a_py="print(1)", README_md="x")),
                         ("yedek.tar", self.tar(a__b_txt=b"x")),
                         ("yedek.tar.gz", self.tar("w:gz", a_txt=b"x")),
                         ("yedek.tgz", self.tar("w:gz", a_txt=b"x")),
                         ("log.gz", gzip.compress(b"satir\n" * 100))):
            with self.subTest(ad=ad):
                kayit = self.yon.dosya_ekle(s["id"], ad, veri)
                self.assertTrue(kayit.endswith(ad), kayit)
        metin = self.yon._icerik(s["id"], {"metin": "", "gorseller": [kayit]})
        self.assertIn("Arşivi", metin)
        eski = dosya.ACILMIS_BOYUT
        dosya.ACILMIS_BOYUT = 1_000_000
        self.addCleanup(setattr, dosya, "ACILMIS_BOYUT", eski)
        bomba = gzip.compress(b"0" * 2_000_000)
        sembolik = io.BytesIO()
        with zipfile.ZipFile(sembolik, "w") as z:
            bilgi = zipfile.ZipInfo("bag")
            bilgi.external_attr = (0o120777 << 16)
            z.writestr(bilgi, "/etc/passwd")
        for ad, veri in (("a.zip", b"PK bozuk"), ("a.zip", b"%PDF-"), ("a.zip", self.zip(**{"..__x": "x"})),
                         ("a.zip", self.zip(a="0" * 2_000_000)), ("a.zip", sembolik.getvalue()),
                         ("a.tar", self.tar(_up__x=b"x")), ("a.tar", self.tar(bag=None)), ("a.tar", b"x" * 600),
                         ("a.tgz", self.tar("w:gz", a=b"0" * 2_000_000)), ("a.gz", bomba), ("a.gz", b"\x1f\x8bbozuk"),
                         ("a.rar", b"Rar!"), ("a.7z", b"7z")):
            with self.subTest(ad=ad, veri=veri[:20]), self.assertRaises(sohbet.SohbetHatasi):
                self.yon.dosya_ekle(s["id"], ad, veri)

    def test_belge_reddi(self):
        s = self.yon.olustur("Belgeli", "/tmp")
        eski = dosya.ACILMIS_BOYUT
        dosya.ACILMIS_BOYUT = 1_000_000
        self.addCleanup(setattr, dosya, "ACILMIS_BOYUT", eski)
        for ad, veri in (("a.exe", b"MZ"), ("a.sh", b"#!/bin/sh"), ("a.html", b"<script>"), ("a.docm", b"PK"), ("uzantisiz", b"%PDF-"),
                         ("a.pdf", b"MZ\x90"), ("a.docx", b"PK bozuk"), ("a.docx", self.zip(_ct="", xl__w="")), ("a.txt", b"\x7fELF\0"),
                         ("a.docx", self.zip(_ct="", word__document="", word__vbaProject="").replace(b"word/vbaProject", b"w/vbaProject.bin")),
                         ("a.docx", self.zip(_ct="", word__document="0" * 2_000_000)), ("a.txt", b""),
                         ("a.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + "_VBA_PROJECT".encode("utf-16-le")),
                         ("a.txt", b"x" * (dosya.BOYUT + 1))):
            with self.subTest(ad=ad, veri=veri[:20]), self.assertRaises(sohbet.SohbetHatasi):
                self.yon.dosya_ekle(s["id"], ad, veri)
        for ad in ("0123456789abcdef-../x.pdf", "../x.pdf", "0123456789abcdef-x.pdf"):
            with self.assertRaises(sohbet.SohbetHatasi):
                self.yon.gorsel_yolu(s["id"], ad)

    def test_gorsel_reddi(self):
        s = self.yon.olustur("Görsel", "/tmp")
        baska = self.yon.olustur("Başka", "/tmp")
        for kotu in (b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"<html>", b"", b"%PDF-1.4"):
            with self.assertRaises(sohbet.SohbetHatasi):
                self.yon.gorsel_ekle(s["id"], kotu)
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.gorsel_ekle(s["id"], self.PNG + b"0" * sohbet.GORSEL_BOYUTU)
        ad = self.yon.gorsel_ekle(s["id"], self.PNG)
        for sid, kotu in ((s["id"], "../" + s["id"] + ".json"), (s["id"], "0" * 16 + ".png"), (baska["id"], ad), (s["id"], ad + "\n")):
            with self.assertRaises(sohbet.SohbetHatasi):
                self.yon.gonder(sid, "x", "web", [kotu])
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.gonder(s["id"], "x", "web", [ad] * 6)

    # ------------------------------------------------ gruplama

    def test_gruplama(self):
        a = self.yon.olustur("A", "/tmp", kart=1)
        b = self.yon.olustur("B", "/tmp")
        c = self.yon.olustur("C", "/tmp", kart=1, screen="elle")
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.duzenle(b["id"], {"screen": "kötü ad; rm"})
        veri = {"projeler": [{"id": "p", "ad": "Proje"}], "kartlar": [{"id": 1, "proje": "p", "baslik": "K", "durum": "test", "oturum": "kartinki"}]}
        liste = lambda: sohbet.zenginlestir(self.yon.liste(), veri, ["elle"])
        ozet = lambda gore: {ad: {s["ad"] for s in ss} for ad, ss in sohbet.grupla(liste(), gore)}
        self.assertEqual(ozet("gorev"), {"Proje": {"A", "C"}, "Görevsiz": {"B"}})
        self.assertEqual(ozet("screen"), {"kartinki": {"A"}, "elle": {"C"}, "Screen'siz": {"B"}})
        self.assertTrue(next(s for s in liste() if s["id"] == c["id"])["screen_acik"])
        self.yon.duzenle(a["id"], {"ad": "Yeni ad", "kart": None})
        self.assertEqual(ozet("gorev")["Görevsiz"], {"B", "Yeni ad"})

    def test_hafiza_kurali_her_sohbette(self):
        s = self.yon.olustur("Kural", "/tmp")
        self.yolla(s["id"], "bir")
        a = self.argler()[0]
        self.assertIn("her aşamada hafızaya yaz", a[a.index("--append-system-prompt") + 1])

    def test_beklerken_silinen_sohbet(self):
        s, sonuc = self.yon.olustur("Silinecek", "/tmp"), []

        def bekleyen():
            try:
                sonuc.append(self.yon.olaylari_bekle(s["id"], 10**6, 5.0))
            except Exception as h:
                sonuc.append(h)
        t = threading.Thread(target=bekleyen)
        t.start()
        time.sleep(0.2)
        self.yon.sil(s["id"])
        t.join(8)
        self.assertIsInstance(sonuc[0], sohbet.SohbetHatasi)

    def test_hatada_sira_bekletilir_devam_edilir(self):
        s = self.yon.olustur("Sıra", "/tmp")
        self.yon.gonder(s["id"], "hata ver", "web")
        self.yon.gonder(s["id"], "sonraki", "web")
        self.bekle(lambda: self.bildirimler)
        k = self.yon.getir(s["id"])
        self.assertEqual((k["durum"], k["sira_bekliyor"], len(k["sira"])), ("hata", True, 1))
        yeni = sohbet.Yonetici(self.d / "sohbetler")                              # yeniden başlayınca sıra kaybolmaz
        self.assertEqual((len(yeni.getir(s["id"])["sira"]), yeni.calisan), (1, {}))
        self.yon.devam(s["id"])
        self.bekle(lambda: len(self.bildirimler) == 2)
        self.assertEqual(self.kullanici(s["id"]), ["hata ver", "sonraki"])
        self.assertEqual(self.yon.getir(s["id"])["durum"], "hazir")

    def test_toplam_sinir_dolunca_sirada_bekler(self):
        dolu = [self.yon.olustur(f"D{i}", "/tmp")["id"] for i in range(sohbet.EN_COK_CALISAN)]
        for sid in dolu:
            self.yon.gonder(sid, "uyu", "web")
        s = self.yon.olustur("Bekleyen", "/tmp")
        g = self.yon.gonder(s["id"], "selam", "web")
        self.assertEqual((g["sirada"], g["calisiyor"]), (1, False))
        self.assertNotIn(s["id"], self.yon.calisan)
        self.yon.durdur(dolu[0])
        self.bekle(lambda: any(b[0] == s["id"] for b in self.bildirimler))
        self.assertEqual(self.kullanici(s["id"]), ["selam"])

    def test_hata(self):
        s = self.yon.olustur("Hatalı", "/tmp")
        self.yon.gonder(s["id"], "hata ver", "web")
        bekle_bitsin(self.yon, s["id"])
        k = self.yon.getir(s["id"])
        self.assertEqual(k["durum"], "hata")
        self.assertTrue(k["mesajlar"][-1]["metin"].startswith("Hata:"))
        self.assertIn("ters gitti", k["mesajlar"][-1]["metin"])

    def test_yeniden_baslayinca_kesildi(self):
        s = self.yon.olustur("Yarım", "/tmp")
        yol = self.d / "sohbetler" / f"{s['id']}.json"
        veri = json.loads(yol.read_text())
        veri["durum"] = "calisiyor"
        yol.write_text(json.dumps(veri))
        yeni = sohbet.Yonetici(self.d / "sohbetler")
        k = yeni.getir(s["id"])
        self.assertEqual(k["durum"], "kesildi")
        self.assertIn("yarıda", k["mesajlar"][-1]["metin"])

    def screen_penceresi_ac(self, sid):
        self.yon.screene_hazirla(sid)
        p = subprocess.Popen([sys.executable, str(KOK_DIZIN / "sohbet_screen.py"), str(self.d / "sohbetler"), sid],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True,
                             env={**os.environ, "WEBKONSOL_CLAUDE": SAHTE, "WEBKONSOL_CLAUDE_KAYITLARI": str(self.d / "konusma")})

        def kapat():
            c = (self.yon.screen_penceresi(sid) or {}).get("claude")
            p.kill()
            if c:
                os.kill(c, 9)
            p.stdin.close()
            p.wait()
        self.addCleanup(kapat)
        self.bekle(lambda: (self.yon.screen_penceresi(sid) or {}).get("claude"))
        return p

    def yaz_screen(self, p, metin):
        p.stdin.write(metin + "\n")
        p.stdin.flush()

    def test_screen_ile_ayni_konusma(self):
        s = self.yon.olustur("Ortak", "/tmp")
        sid = s["id"]
        self.yon.gonder(sid, "webden bir", "web")
        bekle_bitsin(self.yon, sid)
        p = self.screen_penceresi_ac(sid)
        self.yaz_screen(p, "screenden iki")

        def aktarildi():
            self.yon.screenleri_tara()
            return self.yon.getir(sid)["mesajlar"][-1]["metin"] == "Screen yanıtı"
        self.bekle(aktarildi)
        self.assertEqual(self.kullanici(sid), ["webden bir", "screenden iki"])     # web satırları ikinci kez gelmez
        self.assertEqual(self.yon.getir(sid)["mesajlar"][-2]["kaynak"], "screen")
        self.assertEqual(self.yon.getir(sid)["screende"], "bosta")
        # web'den yazınca screen'deki Claude kapanır, konuşma web'de sürer
        self.yon.gonder(sid, "webden üç", "web")
        self.assertNotIn("claude", self.yon.screen_penceresi(sid))
        self.bekle(lambda: sid not in self.yon.calisan)
        # Enter: güncel hâliyle yeniden açılır
        self.yaz_screen(p, "")
        self.bekle(lambda: (self.yon.screen_penceresi(sid) or {}).get("claude"))
        self.yaz_screen(p, "uyu")

        def mesgul():
            self.yon.screenleri_tara()
            return self.yon.getir(sid)["screende"] == "calisiyor"
        self.bekle(mesgul)
        with self.assertRaisesRegex(sohbet.SohbetHatasi, "screen'de çalışıyor"):
            self.yon.gonder(sid, "bekleyemem", "web")
        self.assertEqual(self.yon.getir(sid)["sira"], [])
        self.yon.gonder(sid, "bekleyemem", "web", hemen=True)
        self.bekle(lambda: sid not in self.yon.calisan)
        self.assertEqual(self.kullanici(sid), ["webden bir", "screenden iki", "webden üç", "uyu", "bekleyemem"])

    def test_screende_baslayan_sohbet(self):
        s = self.yon.olustur("Terminalde başladı", "/tmp")
        (self.d / "konusma" / "p").mkdir(parents=True, exist_ok=True)
        p = self.screen_penceresi_ac(s["id"])
        self.yaz_screen(p, "ilk mesaj")
        self.bekle(lambda: self.yon.screenleri_tara() or len(self.yon.getir(s["id"])["mesajlar"]) == 2)
        self.yon.gonder(s["id"], "webden", "web")
        self.bekle(lambda: s["id"] not in self.yon.calisan)
        self.assertIn("--resume", json.loads(self.kayit.read_text().splitlines()[-1]))

    def test_tur_sonu_denetimi_bilgi_satiri(self):
        s = self.yon.olustur("Denetim", "/tmp")
        self.yon.gonder(s["id"], "denetim araçsız", "web")
        bekle_bitsin(self.yon, s["id"])
        self.assertEqual([(m["rol"], m["metin"]) for m in self.yon.getir(s["id"])["mesajlar"]][-2:],
                         [("claude", "Bitti: **iki** dosya var."), ("sistem", "Pano: #1 bitti")])

    def test_screen_mesgul_mu(self):
        def k(tur, icerik, sn=100, **ek):
            return {"type": tur, "timestamp": f"1970-01-01T00:{sn // 60:02}:{sn % 60:02}Z", **ek,
                    "message": {"content": icerik, "stop_reason": ek.get("son")}}
        arac = k("assistant", [{"type": "tool_use"}], son="tool_use")
        for beklenen, kayitlar in (
                (False, []), (True, [k("user", "iş")]), (False, [k("user", "eski", sn=10)]), (True, [arac]),
                (True, [arac, k("user", [{"type": "tool_result"}])]), (False, [k("user", "iş"), k("assistant", [], son="end_turn")]),
                (False, [arac, k("user", [{"type": "text", "text": "[Request interrupted by user]"}])]),
                (False, [k("assistant", [], son="end_turn"), k("user", "<command-name>/model</command-name>")])):
            self.assertEqual(sohbet.kayit_suruyor(kayitlar, 50), beklenen, kayitlar)

    def test_dogrulamalar(self):
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.olustur("x", "/yok/boyle/dizin")
        s = self.yon.olustur("", "/tmp")
        self.assertTrue(s["ad"].startswith("Sohbet "))
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.gonder(s["id"], "   ", "web")
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.gonder("00000000", "selam", "web")
        self.yon.sil(s["id"])
        self.assertEqual(self.yon.liste(), [])

    def test_ajan_profili(self):
        profil = {"ad": "Gözden geçirici", "aciklama": "", "istem": "Değişiklik yapma, yalnız incele.",
                  "model": "sonnet", "efor": "high", "izin": "salt_okunur"}
        guncel = dict(profil)
        self.yon.profil_bul = lambda ad: guncel if ad == guncel["ad"] else None
        s = self.yon.olustur("P", "/tmp", ek={"profil": profil})
        self.assertEqual(self.yon.ozet(s)["profil"], "Gözden geçirici")
        self.yolla(s["id"], "bir")
        a = self.argler()[-1]
        self.assertIn("Değişiklik yapma, yalnız incele.", a[a.index("--append-system-prompt") + 1])
        self.assertEqual(a[a.index("--model") + 1], "sonnet")
        self.assertEqual(a[a.index("--effort") + 1], "high")
        self.assertIn("--disallowedTools=Edit,MultiEdit,Write,NotebookEdit,Bash", a)
        guncel.update(izin="tam", istem="Yeni talimat.")                       # Ayarlar'da değişti: sonraki turdan geçerli
        self.yon.duzenle(s["id"], {"model": "haiku"})                          # sohbette seçilen model profilinkini ezer
        self.yolla(s["id"], "iki")
        a = self.argler()[-1]
        self.assertIn("Yeni talimat.", a[a.index("--append-system-prompt") + 1])
        self.assertFalse(any(x.startswith("--disallowedTools") for x in a))
        self.assertEqual(a[a.index("--model") + 1], "haiku")
        self.yon.ozellik = lambda ad: ad != "profiller"                        # özellik kapalı: profil yok sayılır
        self.yolla(s["id"], "üç")
        self.assertNotIn("Yeni talimat.", self.argler()[-1][self.argler()[-1].index("--append-system-prompt") + 1])
        import ozellik
        with self.assertRaises(ValueError):
            ozellik.profilleri_temizle([{"ad": "a", "izin": "kök"}], sohbet.MODELLER, sohbet.EFORLAR)
        with self.assertRaises(ValueError):
            ozellik.profilleri_temizle([{"ad": "A"}, {"ad": "a"}], sohbet.MODELLER, sohbet.EFORLAR)
        self.assertEqual(ozellik.profilleri_temizle([{"ad": " x  y "}, {}], sohbet.MODELLER, sohbet.EFORLAR)[0]["ad"], "x y")

    def test_beceri_onerisi(self):
        becdir = self.d / "beceriler"; becdir.mkdir()
        eski = sohbet.BECERI_DIZINI
        sohbet.BECERI_DIZINI = becdir
        try:
            s = self.yon.olustur("B", "/tmp")
            self.yolla(s["id"], "beceri öner")
            self.assertIn("Öğrenen beceriler", (a := self.argler()[-1])[a.index("--append-system-prompt") + 1])
            m = next(x for x in self.yon.getir(s["id"])["mesajlar"] if x["rol"] == "claude" and "Sorunu çözdüm" in x["metin"])
            self.assertNotIn("[[beceri-oner", m["metin"])
            self.assertEqual(m["beceri"], {"ad": "nginx-502-teshisi", "aciklama": "502 hatasında upstream ve log sırasıyla teşhis"})
            with self.assertRaises(sohbet.SohbetHatasi):
                self.yon.beceri_karar(s["id"], "baska", True)
            self.yon.beceri_karar(s["id"], "nginx-502-teshisi", True)
            self.bekle(lambda: s["id"] not in self.yon.calisan)
            k = self.yon.getir(s["id"])
            self.assertIn(f"{becdir}/nginx-502-teshisi/SKILL.md", [x for x in k["mesajlar"] if x["rol"] == "kullanici"][-1]["metin"])
            self.assertEqual([x for x in k["mesajlar"] if x.get("beceri")][0]["beceri"]["durum"], "kaydediliyor")
            with self.assertRaises(sohbet.SohbetHatasi):                                 # ikinci kez yanıtlanmaz
                self.yon.beceri_karar(s["id"], "nginx-502-teshisi", False)
            (becdir / "nginx-502-teshisi").mkdir()                                       # zaten varsa yeniden önerilmez
            self.yolla(s["id"], "beceri öner")
            self.assertNotIn("beceri", [x for x in self.yon.getir(s["id"])["mesajlar"] if x["rol"] == "claude" and "Sorunu çözdüm" in x["metin"]][-1])
            self.yon.ozellik = lambda ad: ad != "beceriler"                              # kapalı: kural da yok
            self.yolla(s["id"], "selam")
            self.assertNotIn("Öğrenen beceriler", (a := self.argler()[-1])[a.index("--append-system-prompt") + 1])
        finally:
            sohbet.BECERI_DIZINI = eski

    def test_karsilastir(self):
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.karsilastir("soru", "/tmp", ["opus", "opus"])
        with self.assertRaises(sohbet.SohbetHatasi):
            self.yon.karsilastir("", "/tmp", ["opus", "sonnet"])
        r = self.yon.karsilastir("hangisi hızlı", "/tmp", ["opus", "sonnet"], "low")
        self.assertEqual(len(r["sohbetler"]), 2)
        for sid in r["sohbetler"]:
            self.bekle(lambda: sid not in self.yon.calisan)
        argler = self.argler()[-2:]
        self.assertEqual(sorted(a[a.index("--model") + 1] for a in argler), ["opus", "sonnet"])
        for a in argler:
            self.assertIn("--disallowedTools=Edit,MultiEdit,Write,NotebookEdit", a)         # varsayılan: dosya düzenlemez
            self.assertEqual(a[a.index("--effort") + 1], "low")
        ozetler = [self.yon.ozet(self.yon.getir(sid)) for sid in r["sohbetler"]]
        self.assertEqual({o["karsilastirma"] for o in ozetler}, {r["grup"]})
        self.assertEqual([self.kullanici(sid) for sid in r["sohbetler"]], [["hangisi hızlı"]] * 2)

    def test_varsayilan_model(self):
        with tempfile.TemporaryDirectory() as d:
            ev = Path(d)
            self.assertEqual(sohbet.varsayilan_model(ev), "")                  # ayar yok: yalnız "Oto"
            (ev / ".claude").mkdir()
            for deger, beklenen in (("opus", "Opus"), ("claude-sonnet-4-5-20250929", "Sonnet 4.5"), ("opus[1m]", "Opus")):
                (ev / ".claude" / "settings.json").write_text(json.dumps({"model": deger}))
                self.assertEqual(sohbet.varsayilan_model(ev), beklenen)

    def test_gorev_metni(self):
        kart = {"id": 82, "proje": "analiz", "baslik": "ilk 11", "ozet": "kadro", "aciklama": "Ne: x",
                "karar": "Yapalım bunu", "notlar": [{"yazan": "yonetici", "metin": "acele yok"}]}
        m = sohbet.gorev_metni(kart, "analiz")
        for parca in ("#82", "ilk 11", "Yapalım bunu", "acele yok", "pano guncelle 82", "kurallar.md"):
            self.assertIn(parca, m)
        self.assertEqual(sohbet.arac_ozeti("Bash", {"command": "ls   -la\n/tmp"}), "ls -la /tmp")
        self.assertEqual(sohbet.arac_ozeti("Edit", {"file_path": "/a/b.py", "old_string": "x"}), "/a/b.py")


if __name__ == "__main__":
    unittest.main()
