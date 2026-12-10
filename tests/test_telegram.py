import hashlib
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

KOK_DIZIN = Path(__file__).resolve().parent.parent
os.environ.pop("WEBKONSOL_SOHBET", None)
os.environ["PANO_PROJELER"] = "genel:Genel,web:Web,api:API,analiz:Analiz,altyapi:Altyapı"   # örnek projeler
sys.path.insert(0, str(KOK_DIZIN))
import pano  # noqa: E402
import rutin  # noqa: E402
import sohbet  # noqa: E402
import telegram_bot  # noqa: E402

SAHTE = str(Path(__file__).resolve().parent / "sahte_claude.py")
SAHIP = 4242


class SahteBot(telegram_bot.Bot):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.cagrilar = []

    def _api(self, yontem, veri=None, zaman_asimi=20):
        self.cagrilar.append((yontem, veri or {}))
        if yontem == "sendMessage":
            return {"message_id": 1000 + len(self.cagrilar)}
        return [] if yontem == "getUpdates" else True

    def _dosya(self, file_id, sinir=0):
        if file_id.startswith("pdf"):
            return b"%PDF-1.4 " + file_id.encode()
        return b"\x89PNG\r\n\x1a\n" + file_id.encode()

    def _api_dosya(self, yontem, alanlar, alan, isim, veri):
        self.cagrilar.append((yontem, {**alanlar, alan: (isim, veri)}))
        return {"message_id": 5000 + len(self.cagrilar)}

    def mesajlar(self):
        return [v for y, v in self.cagrilar if y == "sendMessage"]


class SahteSunucu:
    def __init__(self, dizin):
        self.sohbet = None
        self.dizin = dizin
        self.ayar = type("Ayar", (), {"oku": staticmethod(lambda: {"kullanici": "yonetici"})})()

    def sohbet_listesi(self):
        return sohbet.zenginlestir(self.sohbet.liste(), pano.oku(), [])

    def kart_sohbeti(self, kart):
        return next((s for s in self.sohbet.liste() if s.get("kart") == kart["id"]), None)

    def karti_gonder(self, kart_id, yazan, kaynak, metin=""):
        kart = next(k for k in pano.oku()["kartlar"] if k["id"] == int(kart_id))
        if metin:
            s = self.kart_sohbeti(kart)
            self.sohbet.gonder(s["id"], sohbet.kart_mesaji(kart, metin), kaynak=kaynak)
            return s
        s = self.sohbet.olustur(f"#{kart['id']} {kart['baslik']}", "/tmp", kart=kart["id"], kaynak=kaynak)
        self.sohbet.gonder(s["id"], sohbet.gorev_metni(kart, kart["proje"]), kaynak=kaynak)
        return self.sohbet.ozet(self.sohbet.getir(s["id"]))


def guncelleme(metin, sohbet_id=SAHIP, tur="private"):
    return {"update_id": 1, "message": {"chat": {"id": sohbet_id, "type": tur}, "text": metin}}


def geri_cagri(veri, sohbet_id=SAHIP):
    return {"update_id": 2, "callback_query": {"id": "q1", "data": veri,
                                               "message": {"message_id": 7, "chat": {"id": sohbet_id}}}}


class TelegramTest(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        d = Path(self.gecici.name)
        self.ortam = {"PANO_DOSYA": str(d / "pano.json"), "PANO_OLAY_DOSYA": str(d / "olay.jsonl"),
                      "PANO_HAFIZA_DOSYA": str(d / "hafiza.md")}
        self.eski = {k: os.environ.get(k) for k in self.ortam}
        os.environ.update(self.ortam)
        self.eski_claude, sohbet.CLAUDE = sohbet.CLAUDE, SAHTE
        self.eski_kayitlar, sohbet.CLAUDE_KAYITLARI = sohbet.CLAUDE_KAYITLARI, d / "konusma"
        os.environ["SAHTE_CLAUDE_KONUSMA"] = str(d / "konusma")
        self.ayar = d / "telegram.json"
        self.ayar.write_text(json.dumps({"token": "1:test", "sohbet": None, "eslestirme": {
            "ozet": hashlib.sha256(b"123456").hexdigest(), "bitis": time.time() + 600}}))
        self.sv = SahteSunucu(d)
        self.bot = SahteBot(self.sv, self.ayar, d / "durum.json", "webkonsol.test", "/kok-deneme")
        self.sv.sohbet = sohbet.Yonetici(d / "sohbetler", bildir=lambda s, k, o: self.bot.sohbet_bitti(s, k, o))

    def tearDown(self):
        for sid in list(self.sv.sohbet.calisan):
            try:
                self.sv.sohbet.durdur(sid)
            except sohbet.SohbetHatasi:
                pass
        self.bekle(lambda: not self.sv.sohbet.calisan)
        sohbet.CLAUDE = self.eski_claude
        sohbet.CLAUDE_KAYITLARI = self.eski_kayitlar
        os.environ.pop("SAHTE_CLAUDE_KONUSMA", None)
        for k, v in self.eski.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.gecici.cleanup()

    def eslestir(self):
        self.bot.isle(guncelleme("/start 123456"))
        self.bot.cagrilar.clear()

    def bekle(self, kosul, sure=10):
        bitis = time.monotonic() + sure
        while time.monotonic() < bitis:
            if kosul():
                return True
            time.sleep(0.05)
        return False

    # ------------------------------------------------ eşleştirme ve sahiplik

    def test_eslestirme(self):
        self.bot.isle(guncelleme("/start 000000"))
        self.bot.isle(guncelleme("merhaba"))
        self.assertEqual(self.bot.mesajlar(), [])                              # eşleşmemişken yanıt yok
        self.bot.isle(guncelleme("/start 123456"))
        self.assertEqual(self.bot.sahip, SAHIP)
        self.assertIn("Eşleşme tamam", self.bot.mesajlar()[-1]["text"])
        disk = json.loads(self.ayar.read_text())
        self.assertEqual(disk["sohbet"], SAHIP)
        self.assertNotIn("eslestirme", disk)
        self.bot.cagrilar.clear()
        self.bot.isle(guncelleme("/ozet", sohbet_id=999))                       # yabancı
        self.bot.isle(guncelleme("/ozet", tur="group"))                         # grup
        self.assertEqual(self.bot.cagrilar, [])

    def test_kod_tahmini_ve_sure(self):
        for _ in range(5):
            self.bot.isle(guncelleme("/start 111111"))
        self.assertNotIn("eslestirme", json.loads(self.ayar.read_text()))      # 5 hatada kod geçersiz
        self.bot.isle(guncelleme("/start 123456"))
        self.assertIsNone(self.bot.sahip)
        veri = json.loads(self.ayar.read_text())
        veri["eslestirme"] = {"ozet": hashlib.sha256(b"654321").hexdigest(), "bitis": time.time() - 1}
        self.ayar.write_text(json.dumps(veri))
        self.bot.isle(guncelleme("/start 654321"))                               # süresi dolmuş
        self.assertIsNone(self.bot.sahip)

    # ------------------------------------------------ Pano

    def test_pano_komutlari(self):
        self.eslestir()
        self.bot.isle(guncelleme("/ekle analiz Telegram'dan kart"))
        kart = pano.oku()["kartlar"][-1]
        self.assertEqual((kart["proje"], kart["baslik"], kart["yazan"]), ("analiz", "Telegram'dan kart", "yonetici (telegram)"))
        self.bot.isle(guncelleme(f"/not {kart['id']} telefondan not"))
        self.bot.isle(guncelleme(f"/karar {kart['id']} böyle olsun"))
        kart = pano.oku()["kartlar"][-1]
        self.assertEqual((kart["notlar"][-1]["metin"], kart["karar"], kart["durum"]), ("telefondan not", "böyle olsun", "sirada"))
        self.bot.isle(guncelleme(f"/kart {kart['id']}"))
        son = self.bot.mesajlar()[-1]
        self.assertIn("Telegram&#x27;dan kart", son["text"])
        self.assertIn("inline_keyboard", son["reply_markup"])
        self.bot.isle(guncelleme("/ekle olmayan-proje x"))
        self.assertIn("Hata", self.bot.mesajlar()[-1]["text"])

    def test_karar_dugmesi_iki_adim(self):
        self.eslestir()
        _, k = pano.kart_ekle({"proje": "web", "baslik": "Seç", "durum": "karar", "secenekler": ["A", "B"]}, "Claude")
        self.bot.isle(geri_cagri(f"s:{k['id']}:1"))
        duzenle = [v for y, v in self.bot.cagrilar if y == "editMessageReplyMarkup"][-1]
        self.assertEqual(duzenle["reply_markup"]["inline_keyboard"][0][0]["callback_data"], f"o:{k['id']}:1")
        self.assertEqual(pano.oku()["kartlar"][-1]["durum"], "karar")            # ilk dokunuş yazmaz
        self.bot.isle(geri_cagri(f"o:{k['id']}:1"))
        kart = pano.oku()["kartlar"][-1]
        self.assertEqual((kart["karar"], kart["durum"]), ("B", "sirada"))
        self.assertTrue(any(y == "answerCallbackQuery" for y, _ in self.bot.cagrilar))
        self.bot.isle(geri_cagri(f"o:{k['id']}:0", sohbet_id=999))               # yabancı geri çağrı
        self.assertEqual(pano.oku()["kartlar"][-1]["karar"], "B")

    def test_pano_bildirimleri_yalniz_claude(self):
        self.eslestir()
        yol = pano.yollar().olay
        pano.kart_ekle({"proje": "web", "baslik": "eski olay"}, "Claude")   # bot açılmadan önceki olay
        self.bot.durum["olay_ofset"] = yol.stat().st_size
        pano.kart_ekle({"proje": "web", "baslik": "Kullanıcının kartı"}, "yonetici (web)")
        _, k = pano.kart_ekle({"proje": "web", "baslik": "Hangisi?", "durum": "karar", "secenekler": ["X"]}, "Claude-gorev")
        self.bot.pano_olaylarini_isle(yol)          # gerçekte 3 sn'de bir işlenir: her adımdan sonra
        pano.not_ekle(k["id"], "**ilerleme** notu", "Claude-gorev")
        self.bot.pano_olaylarini_isle(yol)
        pano.kart_guncelle(k["id"], {"durum": "test"}, "Claude-gorev")
        self.bot.pano_olaylarini_isle(yol)
        metinler = [m["text"] for m in self.bot.mesajlar()]
        self.assertEqual(len(metinler), 3, metinler)
        self.assertIn("Ajan karar soruyor", metinler[0])
        self.assertIn("<b>ilerleme</b>", metinler[1])
        self.assertIn("→ Test", metinler[2])
        self.assertFalse(any("eski olay" in m or "Kullanıcının" in m for m in metinler))

    # ------------------------------------------------ Claude sohbetleri

    def test_metin_sohbete_gider_yanit_doner(self):
        self.eslestir()
        self.bot.isle(guncelleme("merhaba claude"))
        sid = self.bot.ayar["aktif_sohbet"]
        self.assertTrue(self.bekle(lambda: any("Merhaba" in m["text"] for m in self.bot.mesajlar())))
        yanit = next(m for m in self.bot.mesajlar() if "Merhaba" in m["text"])
        self.assertIn("<b>iki</b>", yanit["text"])
        self.assertIn("1 araç", yanit["text"])
        self.assertTrue(yanit["reply_markup"]["inline_keyboard"][0][0]["url"].endswith(f"/kok-deneme/sohbet#{sid}"))
        self.assertEqual(self.sv.sohbet.getir(sid)["mesajlar"][0]["kaynak"], "telegram")

    def test_claude_dosyasi_belge_olarak_gelir(self):
        self.eslestir()
        pdf = Path(self.gecici.name) / "sunum.pdf"
        pdf.write_bytes(b"%PDF-1.4 sunum")
        self.bot.isle(guncelleme(f"dosyayı ver: {pdf}"))
        sid = self.bot.ayar["aktif_sohbet"]
        self.assertTrue(self.bekle(lambda: any(y == "sendDocument" for y, _ in self.bot.cagrilar)))
        yanit = next(m for m in self.bot.mesajlar() if "Hazırladım" in m["text"])
        self.assertNotIn("[[dosya:", yanit["text"])
        self.assertIn("📎 sunum.pdf", yanit["text"])
        self.assertNotIn("[[ek:", yanit["text"])
        belge = next(v for y, v in self.bot.cagrilar if y == "sendDocument")
        self.assertEqual((belge["chat_id"], belge["document"]), (str(SAHIP), ("sunum.pdf", b"%PDF-1.4 sunum")))
        self.assertFalse(any(y == "sendPhoto" for y, _ in self.bot.cagrilar))
        num = max(int(k) for k in self.bot.durum["yanit"])
        self.assertEqual(self.bot.durum["yanit"][str(num)], sid)       # belgeyi yanıtlayınca o sohbete gider

    def test_claude_gorseli_foto_olarak_gelir(self):
        self.eslestir()
        png = Path(self.gecici.name) / "grafik.png"
        png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 50)
        self.bot.isle(guncelleme(f"dosyayı ver: {png}"))
        self.assertTrue(self.bekle(lambda: any(y == "sendPhoto" for y, _ in self.bot.cagrilar)))
        foto = next(v for y, v in self.bot.cagrilar if y == "sendPhoto")
        self.assertEqual(foto["photo"][0], "gorsel.png")

    def test_calisirken_yazilan_siraya_girer(self):
        self.eslestir()
        self.bot.isle(guncelleme("yavaş araçsız"))
        self.bot.isle(guncelleme("ikinci"))
        self.assertIn("Sıraya alındı (1.)", self.bot.mesajlar()[-1]["text"])
        self.bot.isle(guncelleme("üçüncü"))
        dugme = self.bot.mesajlar()[-1]["reply_markup"]["inline_keyboard"][0][1]["callback_data"]
        self.assertLessEqual(len(dugme.encode()), 64)                            # Telegram sınırı
        self.bot.isle(guncelleme("/aktif"))
        self.assertIn("1. ikinci\n2. üçüncü", self.bot.mesajlar()[-1]["text"])
        self.bot.isle(geri_cagri(dugme))
        self.assertTrue(any(y == "editMessageText" for y, _ in self.bot.cagrilar))
        self.assertTrue(self.bekle(lambda: sum("Bitti:" in m["text"] for m in self.bot.mesajlar()) == 2))
        sid = self.bot.ayar["aktif_sohbet"]
        self.assertEqual([m["metin"] for m in self.sv.sohbet.getir(sid)["mesajlar"] if m["rol"] == "kullanici"],
                         ["yavaş araçsız", "ikinci"])

    def test_dur_okunmayanlari_geri_verir(self):
        self.eslestir()
        self.bot.isle(guncelleme("uyu"))
        self.bot.isle(guncelleme("okunmayan <mesaj>"))
        self.bot.isle(guncelleme("/dur"))
        self.assertTrue(any("Durduruldu." in m["text"] and "okunmayan &lt;mesaj&gt;" in m["text"] for m in self.bot.mesajlar()))

    def test_gonder_komutu(self):
        self.eslestir()
        _, k = pano.kart_ekle({"proje": "analiz", "baslik": "ilk 11"}, "yonetici (web)")
        self.bot.isle(guncelleme(f"/gonder {k['id']}"))
        self.assertIn("ajana gönderildi", self.bot.mesajlar()[0]["text"])
        sid = self.bot.ayar["aktif_sohbet"]
        self.assertEqual(self.sv.sohbet.getir(sid)["kart"], k["id"])
        self.assertTrue(self.bekle(lambda: len(self.bot.mesajlar()) >= 2))     # yanıt bota döndü

    def dugmeler(self, cagri):
        return [b for satir in cagri["reply_markup"]["inline_keyboard"] for b in satir]

    def bitsin(self, sid):
        self.assertTrue(self.bekle(lambda: sid not in self.sv.sohbet.calisan))

    def test_sohbet_listesi_gruplu_ve_icine_girme(self):
        self.eslestir()
        _, k = pano.kart_ekle({"proje": "analiz", "baslik": "ilk 11", "oturum": "deneme"}, "yonetici (web)")
        a = self.sv.sohbet.olustur("Görevli", "/tmp", kart=k["id"])
        b = self.sv.sohbet.olustur("Serbest", "/tmp")
        self.sv.sohbet.gonder(a["id"], "web sorusu", "web")
        self.bitsin(a["id"])
        self.bot.isle(guncelleme("/sohbetler"))
        liste = self.dugmeler(self.bot.mesajlar()[-1])
        self.assertEqual([x["callback_data"] for x in liste], ["-", f"c:{a['id']}", "-", f"c:{b['id']}", "l:screen:0"])
        self.assertIn("Görevsiz", liste[2]["text"])
        olay = geri_cagri("l:screen:0")
        olay["callback_query"]["message"]["text"] = "Sohbetler (2)"
        self.bot.isle(olay)
        duzenlenen = [v for y, v in self.bot.cagrilar if y == "editMessageText"][-1]
        self.assertIn("deneme", self.dugmeler(duzenlenen)[0]["text"])
        self.bot.isle(geri_cagri(f"c:{a['id']}"))
        gorunum = self.bot.mesajlar()[-1]
        self.assertEqual(self.bot.ayar["aktif_sohbet"], a["id"])
        self.assertIn("<b>Sen:</b> web sorusu", gorunum["text"])
        self.assertIn("<b>iki</b>", gorunum["text"])
        self.assertIn(f"k:{k['id']}", [x.get("callback_data") for x in self.dugmeler(gorunum)])
        self.bot.isle(guncelleme("buradan devam"))
        self.bitsin(a["id"])
        self.assertIn("buradan devam", [m["metin"] for m in self.sv.sohbet.getir(a["id"])["mesajlar"]])

    def test_liste_sayfalanir(self):
        self.eslestir()
        for i in range(10):
            self.sv.sohbet.olustur(f"S{i}", "/tmp")
        self.bot.isle(guncelleme("/sohbetler"))
        d = [x["callback_data"] for x in self.dugmeler(self.bot.mesajlar()[-1])]
        self.assertEqual((sum(x.startswith("c:") for x in d), "l:gorev:1" in d), (8, True))
        self.bot.isle(geri_cagri("l:gorev:99"))                                  # taşan sayfa son sayfaya iner
        self.assertEqual(sum(x["callback_data"].startswith("c:") for x in self.dugmeler(self.bot.mesajlar()[-1])), 2)

    def test_calisan_sohbete_girince_yanit_gelir(self):
        self.eslestir()
        s = self.sv.sohbet.olustur("Web", "/tmp")
        self.sv.sohbet.gonder(s["id"], "yavaş", "web")
        self.bot.isle(geri_cagri(f"c:{s['id']}"))
        self.assertRegex(self.bot.mesajlar()[-1]["text"], r"Ajan çalışıyor, \d+ sn")
        self.assertIn("Ajan çalışıyor", self.bot.mesajlar()[-1]["text"])
        self.assertTrue(self.bekle(lambda: "Bitti:" in self.bot.mesajlar()[-1]["text"]))
        self.assertRegex(self.bot.mesajlar()[-1]["text"], r"1 araç · \d+ sn")

    def test_eski_mesaji_yanitlayinca_o_sohbete_gecer(self):
        self.eslestir()
        a, b = (self.sv.sohbet.olustur(x, "/tmp") for x in "AB")
        self.bot.isle(geri_cagri(f"c:{a['id']}"))
        no = next(int(n) for n, sid in self.bot.durum["yanit"].items() if sid == a["id"])
        self.bot.isle(geri_cagri(f"c:{b['id']}"))
        olay = guncelleme("A'ya yanıt")
        olay["message"]["reply_to_message"] = {"message_id": no}
        self.bot.isle(olay)
        self.bitsin(a["id"])
        self.assertEqual(self.bot.ayar["aktif_sohbet"], a["id"])
        self.assertEqual(self.sv.sohbet.getir(a["id"])["mesajlar"][0]["metin"], "A'ya yanıt")
        self.assertEqual(self.sv.sohbet.getir(b["id"])["mesajlar"], [])

    def test_gorevler_ve_karttan_sohbete(self):
        self.eslestir()
        _, k = pano.kart_ekle({"proje": "analiz", "baslik": "Test edilecek", "durum": "test"}, "yonetici (web)")
        pano.kart_ekle({"proje": "analiz", "baslik": "Biten", "durum": "bitti"}, "yonetici (web)")
        s = self.sv.sohbet.olustur("Kart sohbeti", "/tmp", kart=k["id"])
        self.bot.isle(guncelleme("/gorevler"))
        yazilar = [x["text"] for x in self.dugmeler(self.bot.mesajlar()[-1])]
        self.assertTrue(any("Test edilecek (sohbet var)" in x for x in yazilar))
        self.assertFalse(any("Biten" in x for x in yazilar))
        self.bot.isle(geri_cagri(f"k:{k['id']}"))
        self.assertIn(f"c:{s['id']}", [x.get("callback_data") for x in self.dugmeler(self.bot.mesajlar()[-1])])
        durum = lambda: next(x for x in pano.oku()["kartlar"] if x["id"] == k["id"])["durum"]
        self.bot.isle(geri_cagri(f"b:{k['id']}"))
        self.assertEqual(durum(), "test")                                        # ilk dokunuş yazmaz
        self.bot.isle(geri_cagri(f"bo:{k['id']}"))
        self.assertEqual(durum(), "bitti")

    def test_hemen_ve_geri(self):
        self.eslestir()
        self.bot.isle(guncelleme("uyu"))
        sid = self.bot.ayar["aktif_sohbet"]
        self.bot.isle(guncelleme("sıradaki araçsız"))
        time.sleep(0.4)
        dugme = self.dugmeler(self.bot.mesajlar()[-1])[0]["callback_data"]
        self.assertTrue(dugme.startswith("h:") and len(dugme) <= 64)
        self.bot.isle(geri_cagri(dugme))
        self.bitsin(sid)
        kullanici = lambda: [m["metin"] for m in self.sv.sohbet.getir(sid)["mesajlar"] if m["rol"] == "kullanici"]
        self.assertEqual(kullanici(), ["uyu", "sıradaki araçsız"])
        self.bot.isle(guncelleme("/geri"))
        dugme = self.dugmeler(self.bot.mesajlar()[-1])[0]["callback_data"]
        self.assertLessEqual(len(dugme), 64)
        self.assertEqual(len(kullanici()), 2)                                    # onaysız silinmez
        self.bot.isle(geri_cagri(dugme))
        self.assertEqual(kullanici(), ["uyu"])
        self.assertIn("sıradaki araçsız", [v for y, v in self.bot.cagrilar if y == "editMessageText"][-1]["text"])

    def foto(self, kimlik, **ek):
        return {"update_id": 3, "message": {"chat": {"id": SAHIP, "type": "private"}, "photo": [
            {"file_id": "kucuk", "width": 90, "height": 90, "file_size": 900},
            {"file_id": kimlik, "width": 1280, "height": 900, "file_size": 90000}], **ek}}

    def test_fotograf_ve_album(self):
        self.eslestir()
        eski, telegram_bot.ALBUM_BEKLEME = telegram_bot.ALBUM_BEKLEME, 0.2
        self.addCleanup(setattr, telegram_bot, "ALBUM_BEKLEME", eski)
        yabanci = self.foto("f0")
        yabanci["message"]["chat"]["id"] = 999
        self.bot.isle(yabanci)
        self.assertNotIn("aktif_sohbet", self.bot.ayar)
        self.bot.isle(self.foto("f1", caption="bu ne"))
        sid = self.bot.ayar["aktif_sohbet"]
        self.bitsin(sid)
        self.bot.isle(self.foto("f2", media_group_id="g", caption="albüm"))
        self.bot.isle(self.foto("f3", media_group_id="g"))
        mesaj = lambda: [m for m in self.sv.sohbet.getir(sid)["mesajlar"] if m["rol"] == "kullanici"]
        self.assertTrue(self.bekle(lambda: len(mesaj()) == 2))
        self.assertEqual([(m["metin"], len(m["gorseller"])) for m in mesaj()], [("bu ne", 1), ("albüm", 2)])
        self.assertTrue(self.sv.sohbet.gorsel_yolu(sid, mesaj()[0]["gorseller"][0]).read_bytes().endswith(b"f1"))
        self.bitsin(sid)

    def test_belge(self):
        self.eslestir()
        belge = lambda kimlik, ad, **ek: {"update_id": 1, "message": {"chat": {"id": SAHIP, "type": "private"}, "caption": "oku",
                                          "document": {"file_id": kimlik, "file_name": ad, "mime_type": "application/pdf", **ek}}}
        self.bot.isle(belge("pdf1", "Sözleşme.pdf"))
        sid = self.bot.ayar["aktif_sohbet"]
        self.bitsin(sid)
        self.assertTrue(self.sv.sohbet.getir(sid)["mesajlar"][0]["gorseller"][0].endswith("-Sözleşme.pdf"))
        for kotu in (belge("x", "virus.exe"), belge("pdf2", "dev.pdf", file_size=30_000_000), belge("png", "sahte.pdf")):
            self.bot.isle(kotu)
            self.assertIn("Gönderilemedi", self.bot.mesajlar()[-1]["text"])

    def test_web_kaynakli_yanit_bildirilmez(self):
        self.eslestir()
        s = self.sv.sohbet.olustur("Web", "/tmp")
        self.sv.sohbet.gonder(s["id"], "web'den", "web")
        self.bekle(lambda: self.sv.sohbet.getir(s["id"])["durum"] != "calisiyor")
        time.sleep(0.2)
        self.assertEqual(self.bot.mesajlar(), [])

    def test_sessiz_rutin_yalniz_sorun_varsa_bildirir(self):
        self.eslestir()
        for metin, sessiz, beklenen in (("araçsız sorunsuz", True, 0), ("araçsız sorunlu", True, 1),
                                        ("araçsız sorunsuz", False, 1)):
            self.bot.cagrilar.clear()
            s = self.sv.sohbet.olustur("Rutin", "/tmp", kaynak="rutin", ek={"sessiz": True} if sessiz else None)
            self.sv.sohbet.gonder(s["id"], rutin.gorev_metni({"ad": "x", "metin": metin, "sessiz": sessiz}), "rutin")
            self.bekle(lambda: self.sv.sohbet.getir(s["id"])["durum"] != "calisiyor")
            time.sleep(0.2)
            self.assertEqual(len(self.bot.mesajlar()), beklenen, (metin, sessiz, self.bot.mesajlar()))
        self.assertIn('"SORUN YOK"', rutin.gorev_metni({"ad": "x", "metin": "y", "sessiz": True}))
        self.assertNotIn("SORUN YOK", rutin.gorev_metni({"ad": "x", "metin": "y"}))

    # ------------------------------------------------ biçim

    def test_md_html_ve_parcalama(self):
        h = telegram_bot.md_html("**kalın** `x<y>` [a](https://ornek.com) [b](javascript:alert(1))\n"
                                 "| a | b |\n|---|---|\n| 1 | 2 |\n```\n<kod>\n```")
        self.assertIn("<b>kalın</b>", h)
        self.assertIn("<code>x&lt;y&gt;</code>", h)
        self.assertIn('<a href="https://ornek.com">a</a>', h)
        self.assertNotIn("javascript:alert(1)\">", h)
        self.assertIn("<pre>| a | b |", h)
        self.assertIn("<pre>&lt;kod&gt;</pre>", h)
        parcalar = telegram_bot.parcala(("x" * 1000 + "\n\n") * 10)
        self.assertTrue(all(len(p) <= 3500 for p in parcalar))
        self.assertEqual(sum(p.count("x") for p in parcalar), 10000)


if __name__ == "__main__":
    unittest.main()
