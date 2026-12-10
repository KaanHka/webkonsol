"""Telegram botu (webkonsol): Pano'yu yönetme, Claude sohbetleri, bildirimler.

Uzun yoklama (getUpdates); dışarıya bağlantı açılmaz, gelen bağlantı gerekmez. Yalnız standart kütüphane.
Yalnız eşleştirilmiş tek sohbetle konuşur: eşleştirme `ayar.py telegram-eslestir` kodu ile (/start <kod>).
Anahtar /etc/webkonsol/telegram.json'da (600) durur; hiçbir günlüğe ve hata metnine yazılmaz.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import guvenlik as g
import pano
import dosya as belgeler  # noqa: E402
import rutin
import sohbet as sohbetler

KOMUTLAR = """<b>Webkonsol botu</b>
/sohbetler ile bir sohbete gir; yazdığın her şey oraya gider, yanıtı buraya gelir. Ajan çalışırken de yazabilirsin, mesajın sıraya girer. Fotoğraf da gönderebilirsin. Botun eski bir sohbet mesajını yanıtlarsan o sohbete geçip oradan devam edersin.

<b>Sohbetler</b>
/sohbetler — göreve ya da screen'e göre gruplu liste, dokununca içine gir
/aktif — seçili sohbet: son mesajlar, sıra, düğmeler
/yeni ad — yeni sohbet (/root'ta) ve onu seç
/hemen metin — sırayı beklemeden gönder (süren yanıtı ve çalışan komutu keser)
/geri — son mesajını geri al (onay sorar)
/dur — çalışan yanıtı durdur, sırayı boşalt
/devam — hata yüzünden bekleyen sırayı başlat

<b>Görevler</b>
/gorevler — açık görevler, dokununca kartı aç, sohbetine gir
/bekleyen — karar bekleyen kartlar
/ozet — pano özeti
/kart 12 — kart ayrıntısı ve düğmeleri
/ekle proje Başlık — yeni kart (sırada)
/not 12 metin — karta not
/karar 12 metin — karar ver
/gonder 12 — kartı Claude'a görev olarak gönder"""

MENU = (("sohbetler", "Sohbetler: seç ve içine gir"), ("gorevler", "Açık görevler"), ("aktif", "Seçili sohbet"),
        ("yeni", "Yeni sohbet"), ("hemen", "Sırayı beklemeden gönder"), ("geri", "Son mesajını geri al"),
        ("dur", "Yanıtı durdur"), ("bekleyen", "Karar bekleyenler"), ("ozet", "Pano özeti"), ("yardim", "Bütün komutlar"))
SAYFA = 8                                           # listede sayfa başına sohbet/kart
GECMIS = 6                                          # sohbete girince gösterilen mesaj
YANIT_HARITASI = 300                                # yanıtlanınca sohbeti bulunabilen son bot mesajı sayısı
ALBUM_BEKLEME = 1.5


class TelegramHatasi(Exception):
    pass


EK_SATIRI = re.compile(r"\[\[ek:([0-9a-f]{16})(?:-([^\]\n]+)|\.\w+)\]\]")


def md_html(metin: str) -> str:
    """Claude'un markdown'ını Telegram HTML'ine çevirir (önce kaçış, sonra sınırlı biçim)."""
    metin = EK_SATIRI.sub(lambda m: "📎 " + (m.group(2) or "görsel"), metin or "")   # dosyanın kendisi ayrıca gider
    parcalar = re.split(r"(```[\s\S]*?(?:```|$))", metin or "")
    cikti = []
    for p in parcalar:
        if p.startswith("```"):
            ic = re.sub(r"^```[^\n]*\n?", "", p)
            ic = re.sub(r"```$", "", ic)
            cikti.append("<pre>" + html.escape(ic.rstrip("\n"), quote=False) + "</pre>")
            continue
        satirlar = []
        tablo: list[str] = []
        for s in p.split("\n"):
            if re.match(r"^\s*\|.*\|\s*$", s):
                tablo.append(s)
                continue
            if tablo:
                satirlar.append("<pre>" + html.escape("\n".join(tablo), quote=False) + "</pre>")
                tablo = []
            e = html.escape(s, quote=False)
            e = re.sub(r"`([^`]+)`", r"<code>\1</code>", e)
            e = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", e)
            e = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', e)
            e = re.sub(r"^#{1,6}\s+(.*)$", r"<b>\1</b>", e)
            e = re.sub(r"^(\s*)[-*]\s+", r"\1• ", e)
            satirlar.append(e)
        if tablo:
            satirlar.append("<pre>" + html.escape("\n".join(tablo), quote=False) + "</pre>")
        cikti.append("\n".join(satirlar))
    return "".join(cikti).strip()


def parcala(metin: str, n: int = 3500) -> list[str]:
    """Uzun metni paragraf sınırlarından ≤ n karakterlik parçalara böler."""
    if len(metin) <= n:
        return [metin]
    parcalar, simdiki = [], ""
    for paragraf in metin.split("\n\n"):
        while len(paragraf) > n:
            if simdiki:
                parcalar.append(simdiki)
                simdiki = ""
            parcalar.append(paragraf[:n])
            paragraf = paragraf[n:]
        if len(simdiki) + len(paragraf) + 2 > n:
            parcalar.append(simdiki)
            simdiki = paragraf
        else:
            simdiki = f"{simdiki}\n\n{paragraf}" if simdiki else paragraf
    if simdiki:
        parcalar.append(simdiki)
    return parcalar


class Bot:
    def __init__(self, sunucu, ayar_yolu: Path, durum_yolu: Path, alan: str, kok: str):
        self.sv = sunucu
        self.ayar_yolu = Path(ayar_yolu)
        self.durum_yolu = Path(durum_yolu)
        self.alan, self.kok = alan, kok
        self._kilit = threading.Lock()
        self.ayar = g.json_oku(self.ayar_yolu, {})
        self.token = self.ayar.get("token", "")
        self.durum = g.json_oku(self.durum_yolu, {})
        self.calisiyor = False
        self._albumler: dict[str, dict] = {}

    @property
    def yazan(self) -> str:
        """Pano'da Telegram'dan yapılan işlerin yazanı: webkonsol kullanıcı adı + (telegram)."""
        try:
            ad = self.sv.ayar.oku().get("kullanici") or "kullanıcı"
        except AttributeError:
            ad = "kullanıcı"
        return f"{ad} (telegram)"

    # ------------------------------------------------ altyapı

    def _api(self, yontem: str, veri: dict | None = None, zaman_asimi: float = 20) -> dict | list | bool:
        istek = urllib.request.Request(f"https://api.telegram.org/bot{self.token}/{yontem}",
                                       data=json.dumps(veri or {}).encode("utf-8"),
                                       headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(istek, timeout=zaman_asimi) as r:
                yanit = json.load(r)
        except urllib.error.HTTPError as h:
            try:
                yanit = json.load(h)
            except Exception:
                raise TelegramHatasi(f"HTTP {h.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as h:
            raise TelegramHatasi(type(h).__name__) from None
        if not yanit.get("ok"):
            raise TelegramHatasi(str(yanit.get("description") or "bilinmeyen hata"))
        return yanit.get("result")

    def _dosya(self, file_id: str, sinir: int = sohbetler.GORSEL_BOYUTU) -> bytes:
        """Telegram'daki dosyayı indirir (sınıra kadar)."""
        yol = self._api("getFile", {"file_id": file_id}).get("file_path") or ""
        try:
            with urllib.request.urlopen(f"https://api.telegram.org/file/bot{self.token}/{urllib.parse.quote(yol)}",
                                        timeout=30) as r:
                veri = r.read(sinir + 1)
        except (urllib.error.URLError, TimeoutError, OSError) as h:      # adres anahtar içerir: hata metnine girmesin
            raise TelegramHatasi(f"dosya indirilemedi ({type(h).__name__})") from None
        return veri

    def _ayar_yaz(self) -> None:
        with self._kilit:
            g.json_yaz(self.ayar_yolu, self.ayar)
            try:
                self._ayar_mtime = self.ayar_yolu.stat().st_mtime
            except OSError:
                pass

    def _durum_yaz(self) -> None:
        with self._kilit:
            g.json_yaz(self.durum_yolu, self.durum)

    def _ayar_tazele(self) -> None:
        """ayar.py telegram-eslestir dosyayı değiştirdiyse yeniden oku (servisi yeniden başlatmak gerekmez)."""
        try:
            mtime = self.ayar_yolu.stat().st_mtime
        except OSError:
            return
        if mtime != getattr(self, "_ayar_mtime", None):
            self._ayar_mtime = mtime
            yeni = g.json_oku(self.ayar_yolu, {})
            if yeni.get("token"):
                self.ayar = yeni

    @property
    def sahip(self) -> int | None:
        return self.ayar.get("sohbet")

    def baglanti(self, yol: str) -> str:
        return f"https://{self.alan}{self.kok}{yol}"

    def yaz(self, metin: str, dugmeler: list | None = None, html_mi: bool = True, sohbet: int | None = None,
            sid: str | None = None) -> None:
        """`sid` verilirse mesaj o Claude sohbetine bağlanır: kullanıcı mesajı yanıtlayınca oraya gider."""
        hedef = sohbet or self.sahip
        if not hedef:
            return
        parcalar = parcala(metin)
        for i, parca in enumerate(parcalar):
            veri = {"chat_id": hedef, "text": parca, "disable_web_page_preview": True}
            if html_mi:
                veri["parse_mode"] = "HTML"
            if dugmeler and i == len(parcalar) - 1:
                veri["reply_markup"] = {"inline_keyboard": dugmeler}
            try:
                giden = self._api("sendMessage", veri)
            except TelegramHatasi as h:
                if html_mi and "parse" in str(h).lower():          # biçim hatası: düz metin olarak yeniden dene
                    veri.pop("parse_mode", None)
                    veri["text"] = re.sub(r"<[^>]+>", "", parca)
                    giden = self._api("sendMessage", veri)
                else:
                    raise
            if sid and isinstance(giden, dict) and giden.get("message_id"):
                harita = self.durum.setdefault("yanit", {})
                harita[str(giden["message_id"])] = sid
                for eski in list(harita)[:-YANIT_HARITASI]:
                    harita.pop(eski, None)
                self._durum_yaz()

    # ------------------------------------------------ döngüler

    def baslat(self) -> None:
        if not self.token:
            return
        self.calisiyor = True
        threading.Thread(target=self._guncelleme_dongusu, daemon=True, name="telegram").start()
        threading.Thread(target=self._pano_dongusu, daemon=True, name="telegram-pano").start()

    def menu_yaz(self) -> None:
        self._api("setMyCommands", {"commands": [{"command": k, "description": a} for k, a in MENU]})

    def _guncelleme_dongusu(self) -> None:
        bekleme = 2
        menu_yazildi = False
        while self.calisiyor:
            try:
                if not menu_yazildi:                    # açılışta ağ hatası olursa sonraki turda yeniden
                    self.menu_yaz()
                    menu_yazildi = True
                guncellemeler = self._api("getUpdates", {"offset": self.durum.get("offset", 0), "timeout": 50,
                                                         "allowed_updates": ["message", "callback_query"]}, 65)
                bekleme = 2
            except TelegramHatasi as h:
                print(f"telegram: bağlantı başarısız ({h}); {bekleme} sn sonra", file=sys.stderr, flush=True)
                time.sleep(bekleme)
                bekleme = min(bekleme * 2, 60)
                continue
            for u in guncellemeler or []:
                self.durum["offset"] = u["update_id"] + 1
                self._durum_yaz()
                try:
                    self.isle(u)
                except Exception as h:  # tek güncelleme botu düşürmesin
                    print(f"telegram: güncelleme işlenemedi: {h!r}", file=sys.stderr, flush=True)

    def _pano_dongusu(self) -> None:
        yol = pano.yollar().olay
        if "olay_ofset" not in self.durum:          # ilk açılışta geçmişi tekrar gönderme
            self.durum["olay_ofset"] = yol.stat().st_size if yol.exists() else 0
            self._durum_yaz()
        while self.calisiyor:
            time.sleep(3)
            try:
                self.pano_olaylarini_isle(yol)
            except Exception as h:
                print(f"telegram: pano olayları okunamadı: {h!r}", file=sys.stderr, flush=True)

    def pano_olaylarini_isle(self, yol: Path) -> None:
        if not self.sahip or not yol.exists():
            return
        boyut = yol.stat().st_size
        ofset = self.durum.get("olay_ofset", 0)
        if boyut < ofset:                             # dosya kırpılmış/yenilenmiş
            ofset = 0
        if boyut == ofset:
            return
        with open(yol, "rb") as f:
            f.seek(ofset)
            ham = f.read()
        son_satir = ham.rfind(b"\n")
        if son_satir < 0:
            return
        self.durum["olay_ofset"] = ofset + son_satir + 1
        self._durum_yaz()
        for satir in ham[: son_satir + 1].decode("utf-8", "replace").splitlines():
            try:
                o = json.loads(satir)
            except ValueError:
                continue
            self.pano_olayi_bildir(o)

    def pano_olayi_bildir(self, o: dict) -> None:
        """Yalnız Claude'un yaptıkları bildirilir (kullanıcının kendi web/Telegram işlemleri değil)."""
        if not str(o.get("yazan", "")).startswith("Claude"):
            return
        kimlik = o.get("kart")
        tur = o.get("tur")
        if tur == "ekle":
            kart = self._kart(kimlik)
            if kart and kart["durum"] == "karar":
                self.yaz("<b>Ajan karar soruyor</b>\n" + self.kart_metni(kart), self.kart_dugmeleri(kart))
            return
        if tur == "durum" and "→ Karar" in str(o.get("metin", "")):
            kart = self._kart(kimlik)
            if kart and kart["durum"] == "karar":
                return self.yaz("<b>Ajan karar soruyor</b>\n" + self.kart_metni(kart), self.kart_dugmeleri(kart))
        if tur == "durum" and any(x in str(o.get("metin", "")) for x in ("→ Test", "→ Bitti", "→ Karar")):
            self.yaz(f"<b>#{kimlik}</b> {html.escape(o.get('baslik', ''))}\n{html.escape(o.get('metin', ''))}",
                     [[{"text": "Kartı aç", "callback_data": f"k:{kimlik}"}]])
            return
        if tur == "not":
            self.yaz(f"<b>#{kimlik}</b> {html.escape(o.get('baslik', ''))}\n" + md_html(str(o.get("metin", ""))[:1500]))

    # ------------------------------------------------ Claude sohbetleri

    def sohbet_bitti(self, s: dict, kaynak: str, olay: dict) -> None:
        """Telegram'dan ya da Pano'dan başlatılan yanıtlar bittiğinde buraya yazılır."""
        if kaynak not in ("telegram", "pano", "rutin") or not self.sahip:
            return
        yanit = [m for m in s["tur"] if m["rol"] == "claude"]
        if kaynak == "rutin" and s.get("sessiz") and yanit and not olay.get("not") \
                and yanit[-1]["metin"].lstrip().startswith(rutin.SORUN_YOK):
            return                                       # "yalnız sorun varsa haber ver" rutini: sorun yok
        araclar = sum(1 for m in s["tur"] if m["rol"] == "arac")
        baslik = f"<b>{html.escape(s['ad'])}</b>" + (f" · {araclar} araç" if araclar else "")
        sn = sum(m.get("tur_sn", 0) for m in s["tur"])
        if sn >= 1:
            baslik += f" · {sohbetler.sure_metni(sn)}"
        govde = md_html("\n\n".join(m["metin"] for m in yanit)) if yanit else "<i>(metin yanıtı yok)</i>"
        for m in s["tur"]:                               # değişiklik özeti: dosya adları ve satır sayıları
            if m["rol"] == "degisiklik" and m.get("dosyalar"):
                d = m["dosyalar"]
                adlar = ", ".join(html.escape(f["yol"].rsplit("/", 1)[-1]) for f in d[:5]) + (f" +{len(d) - 5}" if len(d) > 5 else "")
                govde += (f"\n\n✏️ {len(d)} dosya değişti "
                          f"(+{sum(f['ekle'] for f in d)} −{sum(f['sil'] for f in d)}): {adlar}")
        if olay.get("not"):
            govde += f"\n\n<i>{html.escape(olay['not'])}</i>"
        if olay.get("sira_bekliyor") and s["sira"]:
            govde += f"\n\nSırada {len(s['sira'])} mesaj bekliyor. Göndermek için /devam, boşaltmak için /dur."
        dugmeler = [{"text": "Webkonsol'da aç", "url": self.baglanti(f"/sohbet#{s['id']}")}]
        if s["id"] != self.ayar.get("aktif_sohbet"):
            dugmeler.insert(0, {"text": "Bu sohbete gir", "callback_data": f"c:{s['id']}"})
        self.yaz(f"{baslik}\n{govde}", [dugmeler], sid=s["id"])
        for m in yanit:                                  # Claude'un verdiği dosyalar belge olarak gelir
            for ad in m.get("gorseller") or []:
                try:
                    veri = self.sv.sohbet.gorsel_yolu(s["id"], ad).read_bytes()
                    belge = bool(belgeler.AD.fullmatch(ad))
                    isim = ad[17:] if belge else f"gorsel.{ad.rpartition('.')[2]}"
                    self._dosya_yolla(isim, veri, s["id"], foto=not belge and len(veri) <= 10_000_000)
                except (sohbetler.SohbetHatasi, TelegramHatasi, OSError) as h:
                    self.yaz(f"<i>{html.escape(ad[17:] or ad)} gönderilemedi: {html.escape(str(h))}</i>", sid=s["id"])

    def _dosya_yolla(self, isim: str, veri: bytes, sid: str | None = None, foto: bool = False) -> None:
        """Görsel fotoğraf olarak (sohbette önizlemeli), öteki dosyalar belge olarak gider."""
        if foto:
            try:
                sonuc = self._api_dosya("sendPhoto", {"chat_id": str(self.sahip)}, "photo", isim, veri)
            except TelegramHatasi:                      # Telegram fotoğrafı kabul etmezse (boyut/oran) belge olarak
                foto = False
        if not foto:
            sonuc = self._api_dosya("sendDocument", {"chat_id": str(self.sahip)}, "document", isim, veri)
        if sid and isinstance(sonuc, dict) and sonuc.get("message_id"):
            harita = self.durum.setdefault("yanit", {})
            harita[str(sonuc["message_id"])] = sid
            for eski in list(harita)[:-YANIT_HARITASI]:
                harita.pop(eski, None)
            self._durum_yaz()

    def _api_dosya(self, yontem: str, alanlar: dict, alan: str, isim: str, veri: bytes) -> dict | bool:
        """multipart/form-data ile dosya yükleyen API çağrısı."""
        sinir = "----webkonsol" + hashlib.sha256(veri[:4096] + isim.encode()).hexdigest()[:24]
        govde = b""
        for k, v in alanlar.items():
            govde += (f"--{sinir}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
        guvenli = re.sub(r'["\\\r\n]', "_", isim)                  # ad zaten temizlenmiş; başlığı bozmasın
        govde += (f"--{sinir}\r\nContent-Disposition: form-data; name=\"{alan}\"; filename=\"{guvenli}\"\r\n"
                  "Content-Type: application/octet-stream\r\n\r\n").encode()
        govde += veri + f"\r\n--{sinir}--\r\n".encode()
        istek = urllib.request.Request(f"https://api.telegram.org/bot{self.token}/{yontem}", data=govde,
                                       headers={"Content-Type": f"multipart/form-data; boundary={sinir}"})
        try:
            with urllib.request.urlopen(istek, timeout=120) as r:
                yanit = json.load(r)
        except urllib.error.HTTPError as h:
            try:
                yanit = json.load(h)
            except Exception:
                raise TelegramHatasi(f"HTTP {h.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as h:
            raise TelegramHatasi(type(h).__name__) from None
        if not yanit.get("ok"):
            raise TelegramHatasi(str(yanit.get("description") or "bilinmeyen hata"))
        return yanit.get("result")

    @staticmethod
    def _gecen(s: dict) -> str:
        return sohbetler.sure_metni(time.time() - (s.get("calisma_basi") or time.time()))

    def _sec(self, sid: str) -> None:
        if self.ayar.get("aktif_sohbet") != sid:
            self.ayar["aktif_sohbet"] = sid
            self._ayar_yaz()

    def _duzenle(self, mesaj_id: int | None, metin: str, dugmeler: list) -> None:
        """Liste gezinirken yeni mesaj yığmak yerine aynı mesajı günceller; mesaj yoksa yenisini yazar."""
        if not mesaj_id:
            return self.yaz(metin, dugmeler)
        try:
            self._api("editMessageText", {"chat_id": self.sahip, "message_id": mesaj_id, "text": metin, "parse_mode": "HTML",
                                          "disable_web_page_preview": True, "reply_markup": {"inline_keyboard": dugmeler}})
        except TelegramHatasi as h:
            if "not modified" not in str(h):
                raise

    @staticmethod
    def _sayfalama(onek: str, sayfa: int, toplam: int) -> list:
        son = max(0, (toplam - 1) // SAYFA)
        satir = []
        if sayfa > 0:
            satir.append({"text": "‹ Önceki", "callback_data": f"{onek}:{sayfa - 1}"})
        if sayfa < son:
            satir.append({"text": "Sonraki ›", "callback_data": f"{onek}:{sayfa + 1}"})
        return [satir] if satir else []

    def sohbet_listesi(self, gore: str = "gorev", sayfa: int = 0, mesaj_id: int | None = None) -> None:
        gruplar = sohbetler.grupla(self.sv.sohbet_listesi(), gore)
        duz = [(ad, s) for ad, ss in gruplar for s in ss]
        if not duz:
            return self._duzenle(mesaj_id, "Henüz sohbet yok. /yeni ad ile başlat ya da doğrudan yaz.", [])
        sayfa = min(max(0, sayfa), (len(duz) - 1) // SAYFA)
        aktif, onceki, satirlar = self.ayar.get("aktif_sohbet"), None, []
        for ad, s in duz[sayfa * SAYFA:(sayfa + 1) * SAYFA]:
            if ad != onceki:                            # grup başlığı: dokununca bir şey yapmayan satır
                satirlar.append([{"text": f"— {ad[:40]} —", "callback_data": "-"}])
                onceki = ad
            satirlar.append([{"text": ("● " if s["id"] == aktif else "") + s["ad"][:44]
                              + (f" (çalışıyor, {self._gecen(s)})" if s["durum"] == "calisiyor" else ""), "callback_data": f"c:{s['id']}"}])
        diger = ("screen", "Screen'e göre grupla") if gore == "gorev" else ("gorev", "Göreve göre grupla")
        satirlar += self._sayfalama(f"l:{gore}", sayfa, len(duz))
        satirlar.append([{"text": diger[1], "callback_data": f"l:{diger[0]}:0"}])
        self._duzenle(mesaj_id, f"<b>Sohbetler ({len(duz)})</b>\nİçine girmek için dokun. ● seçili olan.", satirlar)

    def gorev_listesi(self, sayfa: int = 0, mesaj_id: int | None = None) -> None:
        veri = pano.oku()
        sira = {d: i for i, d in enumerate(("yapiliyor", "test", "karar", "sirada", "beklemede"))}
        kartlar = sorted((k for k in pano._sirali(veri["kartlar"]) if k["durum"] in sira), key=lambda k: sira[k["durum"]])
        if not kartlar:
            return self._duzenle(mesaj_id, "Açık görev yok. /ekle proje Başlık ile ekleyebilirsin.", [])
        sayfa = min(max(0, sayfa), (len(kartlar) - 1) // SAYFA)
        sohbetli = {g["id"] for s in self.sv.sohbet_listesi() for g in s["gorevler"]}
        onceki, satirlar = None, []
        for k in kartlar[sayfa * SAYFA:(sayfa + 1) * SAYFA]:
            if k["durum"] != onceki:
                satirlar.append([{"text": f"— {pano.SUTUN_ADI.get(k['durum'], k['durum'])} —", "callback_data": "-"}])
                onceki = k["durum"]
            satirlar.append([{"text": f"#{k['id']} {k['baslik'][:42]}" + (" (sohbet var)" if k["id"] in sohbetli else ""),
                              "callback_data": f"k:{k['id']}"}])
        satirlar += self._sayfalama("t", sayfa, len(kartlar))
        self._duzenle(mesaj_id, f"<b>Açık görevler ({len(kartlar)})</b>\nKartı açmak için dokun.", satirlar)

    def sohbeti_goster(self, sid: str, son: int | None = None) -> None:
        """Sohbetin içi: durum, son mesajlar, sıra ve düğmeler. `son`: geçmişte geriye giderken üst sınır."""
        s = self.sv.sohbet.getir(sid)
        konusma = [m for m in s["mesajlar"] if m["rol"] in ("kullanici", "claude")]
        son = len(konusma) if son is None else max(0, min(son, len(konusma)))
        bas = max(0, son - GECMIS)
        parcalar = []
        for i, m in enumerate(konusma[bas:son], bas):
            sinir = 1800 if i == len(konusma) - 1 else 350    # son mesaj uzun, öncekiler özet
            metin = m["metin"] if len(m["metin"]) <= sinir else m["metin"][:sinir].rstrip() + "…"
            if m.get("gorseller"):
                metin = f"[{len(m['gorseller'])} ek] {metin}".strip()
            parcalar.append(("<b>Sen:</b> " + html.escape(metin, quote=False)) if m["rol"] == "kullanici"
                            else "<b>Ajan:</b> " + md_html(metin))
        calisiyor = s["durum"] == "calisiyor"
        durum = {"calisiyor": f"Ajan çalışıyor, {self._gecen(s)}", "hata": "son yanıtta hata", "kesildi": "yarıda kesildi"}.get(s["durum"], "hazır")
        baslik = f"<b>{html.escape(s['ad'])}</b>\n{html.escape(s['dizin'])} · {durum}"
        govde = "\n\n".join(parcalar) or "<i>Henüz mesaj yok.</i>"
        sira = "".join(f"\n{i}. {html.escape(m['metin'][:150] or 'Görsel')}" for i, m in enumerate(s["sira"], 1))
        alt = f"\n\n<b>Sırada</b>{sira}" if sira else ""
        gorevler = [k for k in pano.sohbet_kartlari(pano.oku(), sid, s.get("kart")) if k["durum"] != "bitti"]
        if gorevler:
            alt += "\n\n<b>Görevler</b>" + "".join(
                f"\n#{k['id']} {html.escape(k['baslik'][:80])} ({pano.SUTUN_ADI[k['durum']]})" for k in gorevler[:8])
        if son == len(konusma):
            alt += "\n\n<i>Yazdıkların bu sohbete gider." + (" Yanıt bitince buraya yazacağım." if calisiyor else "") + "</i>"
        dugmeler = []
        if bas > 0:
            dugmeler.append([{"text": "Daha eski mesajlar", "callback_data": f"e:{sid}:{bas}"}])
        if calisiyor:
            dugmeler.append([{"text": "Yenile", "callback_data": f"c:{sid}"}, {"text": "Durdur", "callback_data": f"d:{sid}"}])
        satir = [{"text": "Sohbetler", "callback_data": "l:gorev:0"}]
        satir += [{"text": f"Kart #{k['id']}", "callback_data": f"k:{k['id']}"} for k in gorevler[:3]]
        dugmeler += [satir, [{"text": "Webkonsol'da aç", "url": self.baglanti(f"/sohbet#{sid}")}]]
        self.yaz(f"{baslik}\n\n{govde}{alt}", dugmeler, sid=sid)

    def _sohbete_gir(self, sid: str) -> None:
        self.sv.sohbet.getir(sid)                        # yoksa hata
        self._sec(sid)
        self.sv.sohbet.takip(sid)                        # web'den başlatılmış yanıt da bitince buraya gelsin
        self.sohbeti_goster(sid)

    def _geri_metni(self, baslik: str, geri: list[dict]) -> str:
        return baslik + "".join("\n\n" + html.escape(m["metin"] or "(görsel)") for m in geri)

    def _durdur(self, sid: str) -> None:
        geri = self.sv.sohbet.durdur(sid)
        self.yaz("Durduruldu." + (self._geri_metni("\n\n<b>Sıradan çıkarılan, okunmamış mesajlar:</b>", geri) if geri else ""),
                 sid=sid)

    def _sohbete_yolla(self, sid: str, metin: str, gorseller: list | None = None, hemen: bool = False) -> None:
        sonuc = self.sv.sohbet.gonder(sid, metin, "telegram", gorseller, hemen=hemen)
        if sonuc["sirada"] and not (hemen and sonuc["calisiyor"]):
            ne_zaman = ("Ajan ilk uygun anda okuyacak." if sonuc["calisiyor"] else
                        "Diğer sohbetler çalışıyor, yer açılınca başlayacak.")
            dugmeler = [{"text": "Sıradan çıkar", "callback_data": f"x:{sid}:{sonuc['id']}"}]
            if sonuc["calisiyor"]:
                dugmeler.insert(0, {"text": "Hemen gönder", "callback_data": f"h:{sid}:{sonuc['id']}"})
            return self.yaz(f"Sıraya alındı ({sonuc['sirada']}.). {ne_zaman}", [dugmeler], sid=sid)
        self._api("sendChatAction", {"chat_id": self.sahip, "action": "typing"})

    # ------------------------------------------------ fotoğraflar

    def _gorsel_mesaji(self, m: dict, dosyalar: list, sid: str) -> None:
        """Albümdeki fotoğraflar ayrı mesajlar olarak gelir: kısa süre toplanıp tek mesaj yapılır."""
        metin = (m.get("caption") or "").strip()
        album = m.get("media_group_id")
        if not album:
            return self._gorselleri_yolla(sid, metin, dosyalar)
        with self._kilit:
            a = self._albumler.get(album)
            if a:
                a["dosyalar"] += dosyalar
                a["metin"] = a["metin"] or metin
                return
            self._albumler[album] = {"dosyalar": list(dosyalar), "metin": metin}

        def bitir():
            with self._kilit:
                a = self._albumler.pop(album)
            self._gorselleri_yolla(sid, a["metin"], a["dosyalar"])
        threading.Timer(ALBUM_BEKLEME, bitir).start()

    def _eki_al(self, sid: str, ek) -> str:
        """ek: görselin file_id'si ya da (file_id, dosya adı) ile belge."""
        if isinstance(ek, tuple):
            return self.sv.sohbet.dosya_ekle(sid, ek[1], self._dosya(ek[0], belgeler.BOYUT))
        return self.sv.sohbet.gorsel_ekle(sid, self._dosya(ek))

    def _gorselleri_yolla(self, sid: str, metin: str, dosyalar: list) -> None:
        try:
            if len(dosyalar) > sohbetler.MESAJ_GORSELI:
                raise ValueError(f"bir mesajda en çok {sohbetler.MESAJ_GORSELI} görsel ya da dosya olabilir")
            self._sohbete_yolla(sid, metin, [self._eki_al(sid, d) for d in dosyalar])
        except Exception as h:
            self.yaz(f"Gönderilemedi: {html.escape(str(h))}")

    @staticmethod
    def _gorsel_kimligi(m: dict) -> str | tuple | None:
        """Sınıra sığan en büyük fotoğraf boyu, dosya olarak gönderilmiş görsel ya da (kimlik, ad) ile belge."""
        uygun = [f for f in m.get("photo") or [] if (f.get("file_size") or 0) <= sohbetler.GORSEL_BOYUTU]
        if uygun:
            return max(uygun, key=lambda f: f.get("width", 0) * f.get("height", 0))["file_id"]
        belge = m.get("document") or {}
        if not belge.get("file_id"):
            return None
        if str(belge.get("mime_type", "")).startswith("image/"):
            return belge["file_id"]
        ad = str(belge.get("file_name") or "")
        belgeler.temiz_ad(ad)                        # tür uygun değilse indirmeden söyle
        if (belge.get("file_size") or 0) > belgeler.BOYUT:
            raise ValueError("dosya çok büyük (en çok 20 MB)")
        return belge["file_id"], ad

    def _aktif_sohbet(self, olustur: bool = True) -> str | None:
        sid = self.ayar.get("aktif_sohbet")
        if sid and any(x["id"] == sid for x in self.sv.sohbet.liste()):
            return sid
        if not olustur:
            return None
        s = self.sv.sohbet.olustur("Telegram", "/root", kaynak="telegram")
        self.ayar["aktif_sohbet"] = s["id"]
        self._ayar_yaz()
        return s["id"]

    # ------------------------------------------------ Pano yardımcıları

    def _kart(self, kimlik) -> dict | None:
        try:
            k = int(kimlik)
        except (TypeError, ValueError):
            return None
        return next((x for x in pano.oku()["kartlar"] if x["id"] == k), None)

    def kart_metni(self, k: dict) -> str:
        veri = pano.oku()
        proje = next((p["ad"] for p in veri["projeler"] if p["id"] == k["proje"]), k["proje"])
        s = [f"<b>#{k['id']} {html.escape(k['baslik'])}</b>",
             f"{html.escape(proje)} · {pano.SUTUN_ADI.get(k['durum'], k['durum'])} · {pano.ONCELIKLER.get(k['oncelik'], '')}"]
        if k.get("ozet"):
            s.append(html.escape(k["ozet"]))
        if k.get("aciklama"):
            s.append(html.escape(k["aciklama"][:1500]))
        if k.get("karar"):
            s.append(f"<b>Karar:</b> {html.escape(k['karar'])}")
        if k.get("notlar"):
            n = k["notlar"][-1]
            s.append(f"<i>Son not ({html.escape(n.get('yazan', ''))}):</i> {html.escape(n['metin'][:500])}")
        return "\n".join(s)

    def kart_dugmeleri(self, k: dict) -> list:
        satirlar = [[{"text": ("Sohbete gir: " + s["ad"])[:60], "callback_data": f"c:{s['id']}"}]
                    for s in self.sv.sohbet_listesi() if any(g["id"] == k["id"] for g in s["gorevler"])][:5]
        if k["durum"] == "karar":
            for i, secenek in enumerate(k.get("secenekler", [])[:8]):
                satirlar.append([{"text": secenek[:60], "callback_data": f"s:{k['id']}:{i}"}])
        if k["durum"] != "bitti":
            satirlar.append([{"text": "Ajana gönder", "callback_data": f"g:{k['id']}"}])
        if k["durum"] == "test":
            satirlar.append([{"text": "Bitti yap", "callback_data": f"b:{k['id']}"}])
        satirlar.append([{"text": "Webkonsol'da aç", "url": self.baglanti(f"/pano#{k['id']}")}])
        return satirlar

    # ------------------------------------------------ güncellemeler

    def isle(self, u: dict) -> None:
        self._ayar_tazele()
        if "callback_query" in u:
            return self._geri_cagri(u["callback_query"])
        m = u.get("message") or {}
        sohbet_id = (m.get("chat") or {}).get("id")
        metin = (m.get("text") or "").strip()
        if not sohbet_id:
            return
        if not self.sahip:
            return self._eslestir(sohbet_id, metin) if metin else None
        if sohbet_id != self.sahip or (m.get("chat") or {}).get("type") != "private":
            return                                   # yabancıya yanıt verilmez
        yanitlanan = (self.durum.get("yanit") or {}).get(str((m.get("reply_to_message") or {}).get("message_id")))
        if yanitlanan and yanitlanan != self.ayar.get("aktif_sohbet") and not metin.startswith("/") \
                and any(x["id"] == yanitlanan for x in self.sv.sohbet.liste()):
            self._sec(yanitlanan)                    # eski sohbet mesajını yanıtladı: oradan devam
            self.yaz(f"Geçildi: <b>{html.escape(self.sv.sohbet.getir(yanitlanan)['ad'])}</b>", sid=yanitlanan)
        if metin.startswith("/"):
            komut, _, arg = metin.partition(" ")
            komut = komut.split("@")[0].lower()
            try:
                return self._komut(komut, arg.strip())
            except (pano.PanoHatasi, ValueError) as h:
                return self.yaz(f"Hata: {html.escape(str(h))}")
        try:
            gorsel = self._gorsel_kimligi(m)
            if gorsel:
                self._gorsel_mesaji(m, [gorsel], self._aktif_sohbet())
            elif metin:
                self._sohbete_yolla(self._aktif_sohbet(), metin)
            else:
                self.yaz("Metin, görsel (en çok 3,5 MB) ve belge (PDF, Word, Excel, metin; en çok 20 MB) gönderebilirsin.")
        except Exception as h:
            self.yaz(f"Gönderilemedi: {html.escape(str(h))}")

    def _eslestir(self, sohbet_id: int, metin: str) -> None:
        es = self.ayar.get("eslestirme") or {}
        kod = metin.partition(" ")[2].strip()
        if not metin.startswith("/start") or not kod or not es or es.get("bitis", 0) < time.time():
            return                                   # eşleşmemiş botta kodsuz mesaja yanıt yok
        ozet = hashlib.sha256(kod.encode()).hexdigest()
        if not hmac.compare_digest(ozet, str(es.get("ozet", ""))):
            es["hata"] = es.get("hata", 0) + 1
            if es["hata"] >= 5:                       # kod tahminine karşı: 5 hatada kod geçersiz
                self.ayar.pop("eslestirme", None)
            self._ayar_yaz()
            return
        self.ayar["sohbet"] = sohbet_id
        self.ayar.pop("eslestirme", None)
        self._ayar_yaz()
        self.yaz("Eşleşme tamam. Bu bot artık yalnız seninle konuşuyor.\n\n" + KOMUTLAR)

    def _komut(self, komut: str, arg: str) -> None:
        yazan = self.yazan
        if komut in ("/start", "/yardim", "/help"):
            return self.yaz(KOMUTLAR)
        if komut == "/ozet":
            return self.yaz("<pre>" + html.escape(pano.ozet_metni(pano.oku())[:3800]) + "</pre>")
        if komut == "/bekleyen":
            kartlar = pano._sirali([k for k in pano.oku()["kartlar"] if k["durum"] == "karar"])
            if not kartlar:
                return self.yaz("Karar bekleyen kart yok.")
            satirlar = "\n".join(f"#{k['id']} {html.escape(k['baslik'])}" for k in kartlar[:30])
            dugmeler = [[{"text": f"#{k['id']}", "callback_data": f"k:{k['id']}"} for k in kartlar[i:i + 5]]
                        for i in range(0, min(len(kartlar), 20), 5)]
            return self.yaz(f"<b>Karar bekleyenler ({len(kartlar)})</b>\n{satirlar}", dugmeler)
        if komut == "/kart":
            k = self._kart(arg)
            if not k:
                return self.yaz("Kart yok. Örnek: /kart 12")
            return self.yaz(self.kart_metni(k), self.kart_dugmeleri(k))
        if komut == "/ekle":
            proje, _, baslik = arg.partition(" ")
            if not baslik.strip():
                return self.yaz("Örnek: /ekle genel Giriş sayfasını sadeleştir")
            _, k = pano.kart_ekle({"proje": proje, "baslik": baslik.strip()}, yazan)
            return self.yaz(f"Eklendi: #{k['id']} {html.escape(k['baslik'])}", self.kart_dugmeleri(k))
        if komut in ("/not", "/karar"):
            kimlik, _, metin = arg.partition(" ")
            if not metin.strip():
                return self.yaz(f"Örnek: {komut} 12 metin")
            if komut == "/not":
                pano.not_ekle(kimlik, metin, yazan)
                return self.yaz(f"#{html.escape(kimlik)} karta not eklendi.")
            _, k = pano.karar_ver(kimlik, metin, yazan)
            return self._karari_ilet(k["id"], k["karar"])
        if komut == "/gonder":
            return self._karti_gonder(arg)
        if komut == "/sohbetler":
            return self.sohbet_listesi("screen" if arg.lower().startswith("screen") else "gorev")
        if komut in ("/gorevler", "/görevler"):
            return self.gorev_listesi()
        if komut == "/yeni":
            s = self.sv.sohbet.olustur(arg or "Telegram", "/root", kaynak="telegram")
            self.ayar["aktif_sohbet"] = s["id"]
            self._ayar_yaz()
            return self.yaz(f"Yeni sohbet: <b>{html.escape(s['ad'])}</b> (/root). Yazdıkların buraya gidecek.")
        if komut == "/aktif":
            sid = self._aktif_sohbet(olustur=False)
            if not sid:
                return self.yaz("Seçili sohbet yok; ilk mesajın yeni bir “Telegram” sohbeti açar.")
            return self._sohbete_gir(sid)
        if komut == "/dur":
            sid = self._aktif_sohbet(olustur=False)
            return self._durdur(sid) if sid else self.yaz("Seçili sohbet yok.")
        if komut == "/hemen":
            if not arg:
                return self.yaz("Örnek: /hemen dur, önce şunu yap")
            return self._sohbete_yolla(self._aktif_sohbet(), arg, hemen=True)
        if komut == "/geri":
            sid = self._aktif_sohbet(olustur=False)
            m = next((x for x in reversed(self.sv.sohbet.getir(sid)["mesajlar"]) if x["rol"] == "kullanici"), None) if sid else None
            if not m or not m.get("id"):
                return self.yaz("Geri alınabilecek bir mesaj yok.")
            return self.yaz("<b>Bu mesaj ve sonrası konuşmadan silinsin mi?</b>\n" + html.escape(m["metin"][:500] or "(görsel)")
                            + "\n\n<i>Ajanın dosyalarda yaptığı değişiklikler geri alınmaz.</i>",
                            [[{"text": "Geri al", "callback_data": f"ga:{sid}:{m['id']}"}, {"text": "Vazgeç", "callback_data": "gv"}]])
        if komut == "/devam":
            sid = self._aktif_sohbet(olustur=False)
            if not sid:
                return self.yaz("Seçili sohbet yok.")
            self.sv.sohbet.devam(sid)
            return self.yaz("Sıradaki mesajlar gönderiliyor.")
        return self.yaz("Bilinmeyen komut. /yardim")

    def _karari_ilet(self, kimlik, karar: str) -> None:
        """Kartı yürüten sohbet varsa karar ona gider ve iş sürer; yoksa kart sırada bekler."""
        bas, kart = f"#{kimlik} karar: <b>{html.escape(karar)}</b>\n", self._kart(kimlik)
        if not kart or not self.sv.kart_sohbeti(kart):
            return self.yaz(bas + "Kart sıraya geçti.", [[{"text": "Ajana gönder", "callback_data": f"g:{kimlik}"}]])
        try:
            self.sv.karti_gonder(kimlik, self.yazan, "telegram", f"Kararım: {karar}")
        except Exception as h:
            return self.yaz(bas + f"Ajana iletilemedi: {html.escape(str(h))}")
        self.yaz(bas + "Ajana iletildi, işe devam ediyor.")

    def _karti_gonder(self, kimlik) -> None:
        try:
            s = self.sv.karti_gonder(kimlik, self.yazan, "telegram")
        except Exception as h:
            return self.yaz(f"Gönderilemedi: {html.escape(str(h))}")
        self.ayar["aktif_sohbet"] = s["id"]
        self._ayar_yaz()
        self.yaz(f"#{html.escape(str(kimlik))} ajana gönderildi (sohbet <b>{html.escape(s['ad'])}</b>). "
                 "Yanıt gelince buraya yazacağım; yazdıkların da bu sohbete gider.",
                 [[{"text": "Webkonsol'da izle", "url": self.baglanti(f"/sohbet#{s['id']}")}]])

    def _geri_cagri(self, q: dict) -> None:
        sohbet_id = ((q.get("message") or {}).get("chat") or {}).get("id")
        if not self.sahip or sohbet_id != self.sahip:
            return
        veri = q.get("data") or ""
        mesaj = q.get("message") or {}
        yanit = ""
        try:
            tur, _, kalan = veri.partition(":")
            if tur == "k":                                           # kartı göster
                k = self._kart(kalan)
                if k:
                    self.yaz(self.kart_metni(k), self.kart_dugmeleri(k))
            elif tur == "s":                                         # seçenek: onay iste
                kimlik, _, i = kalan.partition(":")
                k = self._kart(kimlik)
                if k and k["durum"] == "karar" and int(i) < len(k.get("secenekler", [])):
                    self._api("editMessageReplyMarkup", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                              "reply_markup": {"inline_keyboard": [[
                                  {"text": "Onayla: " + k["secenekler"][int(i)][:40], "callback_data": f"o:{kimlik}:{i}"},
                                  {"text": "Vazgeç", "callback_data": f"v:{kimlik}"}]]}})
                    yanit = "Onaylıyor musun?"
                else:
                    yanit = "Bu kart artık karar beklemiyor."
            elif tur == "o":                                         # seçenek onaylandı
                kimlik, _, i = kalan.partition(":")
                k = self._kart(kimlik)
                if k and k["durum"] == "karar" and int(i) < len(k.get("secenekler", [])):
                    secenek = k["secenekler"][int(i)]
                    pano.karar_ver(kimlik, secenek, self.yazan)
                    self._api("editMessageReplyMarkup", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                                                          "reply_markup": {"inline_keyboard": []}})
                    self._karari_ilet(kimlik, secenek)
                    yanit = "Karar yazıldı"
                else:
                    yanit = "Bu kart artık karar beklemiyor."
            elif tur == "g":                                         # Claude'a gönder: onay iste
                self._api("editMessageReplyMarkup", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                          "reply_markup": {"inline_keyboard": [[
                              {"text": "Onayla: Ajana gönder", "callback_data": f"go:{kalan}"},
                              {"text": "Vazgeç", "callback_data": f"v:{kalan}"}]]}})
                yanit = "Onaylıyor musun?"
            elif tur == "go":
                self._api("editMessageReplyMarkup", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                                                      "reply_markup": {"inline_keyboard": []}})
                self._karti_gonder(kalan)
            elif tur == "v":                                         # vazgeç: kartın düğmelerini geri koy
                k = self._kart(kalan)
                self._api("editMessageReplyMarkup", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                          "reply_markup": {"inline_keyboard": self.kart_dugmeleri(k) if k else []}})
                yanit = "Vazgeçildi"
            elif tur == "x":                                         # mesajı sıradan çıkar
                sid, _, mid = kalan.partition(":")
                self.sv.sohbet.siradan_cikar(sid, mid)
                self._api("editMessageText", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                                              "text": "Sıradan çıkarıldı."})
                yanit = "Sıradan çıkarıldı"
            elif tur == "h":                                         # sıradaki mesajı hemen gönder
                sid, _, mid = kalan.partition(":")
                self.sv.sohbet.hemen(sid, mid)
                self._duzenle(mesaj.get("message_id"), "Sıra beklenmeden gönderildi.", [])
                yanit = "Gönderildi"
            elif tur == "c":                                         # sohbete gir
                self._sohbete_gir(kalan)
                yanit = "Sohbet seçildi"
            elif tur == "e":                                         # daha eski mesajlar
                sid, _, son = kalan.partition(":")
                self.sohbeti_goster(sid, int(son))
            elif tur == "d":
                self._durdur(kalan)
                yanit = "Durduruldu"
            elif tur == "l":                                         # sohbet listesinde gezinme
                gore, _, sayfa = kalan.partition(":")
                self.sohbet_listesi("screen" if gore == "screen" else "gorev", int(sayfa or 0),
                                    mesaj.get("message_id") if "Sohbetler" in (mesaj.get("text") or "")[:12] else None)
            elif tur == "t":
                self.gorev_listesi(int(kalan or 0), mesaj.get("message_id"))
            elif tur == "ga":                                        # geri alma onaylandı
                sid, _, mid = kalan.partition(":")
                geri = self.sv.sohbet.geri_al(sid, mid)
                self._duzenle(mesaj.get("message_id"), self._geri_metni(
                    "<b>Geri alındı.</b> Düzeltip yeniden yazabilirsin:", geri)[:3900], [])
                yanit = "Geri alındı"
            elif tur == "gv":
                self._duzenle(mesaj.get("message_id"), "Vazgeçildi.", [])
            elif tur == "b":                                         # bitti yap: onay iste
                self._api("editMessageReplyMarkup", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                          "reply_markup": {"inline_keyboard": [[{"text": "Onayla: Bitti yap", "callback_data": f"bo:{kalan}"},
                                                                {"text": "Vazgeç", "callback_data": f"v:{kalan}"}]]}})
                yanit = "Onaylıyor musun?"
            elif tur == "bo":
                _, k = pano.kart_guncelle(kalan, {"durum": "bitti"}, self.yazan)
                self._api("editMessageReplyMarkup", {"chat_id": sohbet_id, "message_id": mesaj.get("message_id"),
                                                      "reply_markup": {"inline_keyboard": []}})
                self.yaz(f"#{k['id']} bitti.")
                yanit = "Bitti"
        except (pano.PanoHatasi, ValueError, TelegramHatasi) as h:
            yanit = f"Hata: {h}"[:190]
        try:
            self._api("answerCallbackQuery", {"callback_query_id": q.get("id"), "text": yanit[:190]})
        except TelegramHatasi:
            pass
