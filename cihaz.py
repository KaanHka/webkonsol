"""Masaüstü cihazları (webkonsol uygulaması, macOS / Windows).

Uygulama sunucuya kendisi bağlanır (cihazda gelen bağlantı yok). Eşleşme: uygulama `istek` açar ve kısa bir kod
gösterir; yönetici webkonsolda (2FA'lı oturumla) kodu onaylar; uygulama `istek-durum` ile belirtecini bir kez alır.
Sunucuda yalnız belirtecin SHA-256 özeti durur.

Cihaza bağlı sohbette `claude` süreci cihazda çalışır. Sohbet modülü bunu fark etmez: `UzakSurec`, `subprocess.Popen`
gibi davranır (stdin'e yazılan satırlar cihaza iş olarak gider, cihazın gönderdiği çıktı stdout'tan okunur).

Senkron: ayar.json'daki `senk` kökleri (göreli ad → sunucudaki yol; dosya ya da klasör) cihazda uygulamanın senkron
klasörüne aynı göreli adlarla iner; cihazda değişen dosya sunucuya döner. Çakışmada sunucu kazanır, cihazdaki hâli
`.cakisma-<cihaz>` kopyasıyla saklanır (cihaz tarafı). Cihazda silinen dosya sunucuda silinmez, bir sonraki senkronda
geri iner. `senk_gizli` listesindeki köklerin dosyaları 600 yazılır.

    "senk": {".claude/CLAUDE.md": "~/.claude/CLAUDE.md", "notlar": "/srv/notlar"},
    "senk_gizli": ["notlar"]

`senk` yazılmamışsa yalnız `.claude/CLAUDE.md` senkron edilir. Testler için WEBKONSOL_SENK_JSON ortam değişkeni
aynı biçimde ({"senk": {...}, "senk_gizli": [...]}) ayar.json'un yerine geçer.

Disk: <VERI>/cihazlar.json (600).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import queue
import re
import secrets
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import guvenlik as g

ISTEK_SURESI = 600                 # eşleşme kodunun geçerliliği (sn)
CEVRIMICI_SN = 45                  # son yoklamadan bu kadar sonra cihaz çevrimdışı sayılır
KOPMA_SN = 120                     # süren işte cihaz bu kadar sessiz kalırsa iş kopmuş sayılır
YOKLAMA_SN = 25
DOSYA_SINIRI = 5 * 1024 * 1024
CIHAZ_KIMLIGI = re.compile(r"[0-9a-f]{12}")
KOD_HARF = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ISLETIMLER = {"macos": "macOS", "windows": "Windows", "linux": "Linux"}

AYAR_YOLU = Path(os.environ.get("WEBKONSOL_AYAR", "/etc/webkonsol/ayar.json"))
VARSAYILAN_SENK = {".claude/CLAUDE.md": "~/.claude/CLAUDE.md"}
KOK_ADI = re.compile(r"[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*")


class CihazHatasi(ValueError):
    pass


def simdi_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def ozet(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()


# ---------------------------------------------------------------- senkron (dosya ağacı)

def _kok_adi_gecerli(ad) -> bool:
    return (isinstance(ad, str) and 0 < len(ad) <= 200 and bool(KOK_ADI.fullmatch(ad))
            and not any(p in (".", "..") for p in ad.split("/")))


def senk_ayari(ayar: dict | None = None) -> tuple[dict[str, Path], set[str]]:
    """({göreli kök adı: sunucudaki mutlak yol}, {gizli kök adları}). Kaynak: WEBKONSOL_SENK_JSON ya da ayar.json."""
    ham = os.environ.get("WEBKONSOL_SENK_JSON")
    if ham:
        try:
            kaynak = json.loads(ham)
        except ValueError:
            kaynak = {}
    else:
        kaynak = ayar if ayar is not None else g.json_oku(AYAR_YOLU, {})
    kaynak = kaynak if isinstance(kaynak, dict) else {}
    senk = kaynak.get("senk")
    if not isinstance(senk, dict):
        senk = VARSAYILAN_SENK
    kokler: dict[str, Path] = {}
    for ad, yol in senk.items():
        if not _kok_adi_gecerli(ad) or not isinstance(yol, str) or not yol.strip():
            continue
        tam = Path(os.path.expanduser(yol.strip()))
        if tam.is_absolute():
            kokler[ad] = tam
    gizli = kaynak.get("senk_gizli")
    return kokler, {x for x in gizli if x in kokler} if isinstance(gizli, list) else set()


def _gecerli_yol(yol: str) -> tuple[str, Path]:
    """Göreli senkron yolunu (ör. "notlar/plan.md") sunucudaki gerçek yola çevirir; kök dışına çıkamaz."""
    if not isinstance(yol, str) or not yol or len(yol) > 400 or "\\" in yol or "\x00" in yol:
        raise CihazHatasi("Geçersiz yol.")
    parca = yol.split("/")
    if any(p in ("", ".", "..") for p in parca):
        raise CihazHatasi("Geçersiz yol.")
    kokler, _ = senk_ayari()
    for kok_adi in sorted(kokler, key=len, reverse=True):
        kok = kokler[kok_adi]
        if yol == kok_adi:
            return kok_adi, kok
        if yol.startswith(kok_adi + "/"):
            hedef = kok.joinpath(*yol[len(kok_adi) + 1:].split("/"))
            # sembolik bağ ile kökten kaçış yok
            gercek_kok = kok.resolve()
            gercek = hedef.parent.resolve() / hedef.name
            if gercek_kok not in gercek.parents:
                raise CihazHatasi("Geçersiz yol.")
            if hedef.is_symlink():
                raise CihazHatasi("Geçersiz yol.")
            return kok_adi, hedef
    raise CihazHatasi("Bu yol senkron dışında.")


def senk_ozeti() -> dict:
    """Cihaza giden senk/liste yanıtı: dosyalar, kök adları ve gizli kök adları."""
    kokler, gizli = senk_ayari()
    return {"dosyalar": liste(kokler), "kokler": list(kokler), "gizli": [k for k in kokler if k in gizli]}


def liste(kokler: dict[str, Path] | None = None) -> dict:
    """Senkrondaki bütün dosyalar: göreli yol → {h: sha256, t: mtime, b: boyut}."""
    sonuc = {}
    for kok_adi, kok in (senk_ayari()[0] if kokler is None else kokler).items():
        if kok.is_file() and not kok.is_symlink():
            dosyalar = [(kok_adi, kok)]
        elif kok.is_dir() and not kok.is_symlink():
            dosyalar = []
            for ust, dizinler, adlar in os.walk(kok):
                dizinler[:] = [d for d in dizinler if not os.path.islink(os.path.join(ust, d))]
                for ad in adlar:
                    tam = Path(ust) / ad
                    if tam.is_symlink() or not tam.is_file():
                        continue
                    dosyalar.append((kok_adi + "/" + tam.relative_to(kok).as_posix(), tam))
        else:
            continue
        for goreli, tam in dosyalar:
            try:
                st = tam.stat()
                if st.st_size > DOSYA_SINIRI:
                    continue
                sonuc[goreli] = {"h": ozet(tam.read_bytes()), "t": int(st.st_mtime), "b": st.st_size}
            except OSError:
                continue
    return sonuc


def oku(yol: str) -> dict:
    _, tam = _gecerli_yol(yol)
    if not tam.is_file():
        raise CihazHatasi("Dosya yok.")
    veri = tam.read_bytes()
    if len(veri) > DOSYA_SINIRI:
        raise CihazHatasi("Dosya senkron için büyük.")
    return {"yol": yol, "icerik": base64.b64encode(veri).decode(), "h": ozet(veri), "t": int(tam.stat().st_mtime)}


def yaz(yol: str, icerik_b64: str, taban: str | None) -> dict:
    """Cihazda değişen dosyayı sunucuya kaydeder. `taban`: cihazın en son gördüğü sunucu özeti (yeni dosyada boş).
    Sunucudaki hâl o tabandan sonra değiştiyse yazmaz: {"cakisma": True} (sunucu kazanır)."""
    kok_adi, tam = _gecerli_yol(yol)
    try:
        veri = base64.b64decode(icerik_b64 or "", validate=True)
    except ValueError:
        raise CihazHatasi("Geçersiz içerik.") from None
    if len(veri) > DOSYA_SINIRI:
        raise CihazHatasi("Dosya senkron için büyük.")
    mevcut = ozet(tam.read_bytes()) if tam.is_file() else None
    if mevcut == ozet(veri):
        return {"tamam": True, "h": mevcut}
    if mevcut is not None and mevcut != (taban or None):
        return {"tamam": False, "cakisma": True, "h": mevcut}
    if tam.exists() and not tam.is_file():
        raise CihazHatasi("Hedef dosya değil.")
    tam.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    gecici = tam.with_name(f".{tam.name}.cihaz-{secrets.token_hex(4)}")
    kip = 0o600 if kok_adi in senk_ayari()[1] or not tam.exists() else (tam.stat().st_mode & 0o777)
    fd = os.open(gecici, os.O_WRONLY | os.O_CREAT | os.O_EXCL, kip)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(veri)
        os.chmod(gecici, kip)
        os.replace(gecici, tam)
    except BaseException:
        gecici.unlink(missing_ok=True)
        raise
    return {"tamam": True, "h": ozet(veri)}


# ---------------------------------------------------------------- uzak süreç (Popen yerine)

class _Akis:
    """Cihazdan gelen satırlar; `for satir in akis` bitene kadar bekler."""

    def __init__(self):
        self._q: queue.SimpleQueue = queue.SimpleQueue()
        self._bitti = False

    def ekle(self, satirlar) -> None:
        for s in satirlar:
            self._q.put(s if s.endswith("\n") else s + "\n")

    def bitir(self) -> None:
        if not self._bitti:
            self._bitti = True
            self._q.put(None)

    def __iter__(self):
        while True:
            s = self._q.get()
            if s is None:
                self._q.put(None)                    # ikinci okuyucu da bitsin
                return
            yield s

    def close(self) -> None:
        pass


class _Girdi:
    def __init__(self, surec: "UzakSurec"):
        self._surec = surec
        self._tampon = ""
        self.kapali = False

    def write(self, metin: str) -> int:
        if self.kapali or self._surec.returncode is not None:
            raise OSError("girdi kapalı")
        self._tampon += metin
        satirlar, _, self._tampon = self._tampon.rpartition("\n")
        if satirlar:
            self._surec.cihazlar._is_ekle(self._surec.cid, {"tur": "girdi", "rid": self._surec.rid,
                                                           "satirlar": satirlar.split("\n")})
        return len(metin)

    def flush(self) -> None:
        pass

    def close(self) -> None:
        if not self.kapali:
            self.kapali = True
            if self._surec.returncode is None:
                self._surec.cihazlar._is_ekle(self._surec.cid, {"tur": "girdi_kapat", "rid": self._surec.rid})


class UzakSurec:
    """Cihazda çalışan `claude` sürecinin sunucudaki temsilcisi (`subprocess.Popen` arayüzünün kullanılan kısmı)."""

    pid = None

    def __init__(self, cihazlar: "Cihazlar", cid: str, rid: str):
        self.cihazlar, self.cid, self.rid = cihazlar, cid, rid
        self.returncode: int | None = None
        self.stdout, self.stderr = _Akis(), _Akis()
        self.stdin = _Girdi(self)
        self._bitti = threading.Event()
        self.son_haber = time.monotonic()

    def _sonlan(self, kod: int, neden: str = "") -> None:
        if self.returncode is not None:
            return
        self.returncode = kod
        if neden:
            self.stderr.ekle([neden])
        self.stdout.bitir()
        self.stderr.bitir()
        self._bitti.set()

    def poll(self):
        return self.returncode

    def wait(self, timeout: float | None = None) -> int:
        if not self._bitti.wait(timeout):
            raise subprocess.TimeoutExpired("uzak claude", timeout)
        return self.returncode

    def sonlandir(self) -> None:
        """Cihazdaki süreci durdurur. Cihaz yanıt vermezse süre sonunda sunucu tarafı kapatılır."""
        if self.returncode is not None:
            return
        self.cihazlar._is_ekle(self.cid, {"tur": "sonlandir", "rid": self.rid})

        def bekle():
            if not self._bitti.wait(10):
                self._sonlan(143, "Cihaz durdurma isteğine yanıt vermedi.")
                self.cihazlar._surec_birak(self.rid)
        threading.Thread(target=bekle, daemon=True).start()


# ---------------------------------------------------------------- cihaz kaydı ve iş kuyruğu

class Cihazlar:
    def __init__(self, yol: Path, cevrimici_oldu=None):
        """cevrimici_oldu(cid): cihaz çevrimdışından çevrimiçine geçince (bekleyen sohbetler sürsün diye)."""
        self.yol = Path(yol)
        self.cevrimici_oldu = cevrimici_oldu
        self._kilit = threading.Lock()
        self._kosul = threading.Condition(self._kilit)
        self._istekler: dict[str, dict] = {}      # istek gizlisi → {kod, ad, isletim, bas, ip, durum, belirtec?}
        self._isler: dict[str, list] = {}         # cid → [iş, ...]
        self._son: dict[str, float] = {}          # cid → son yoklama (monotonic)
        self._surecler: dict[str, UzakSurec] = {}  # rid → süreç
        threading.Thread(target=self._kopuklari_kapat, daemon=True).start()

    # ---- kayıt
    def _oku(self) -> dict:
        veri = g.json_oku(self.yol, {})
        veri.setdefault("cihazlar", {})
        return veri

    def _yaz(self, veri: dict) -> None:
        g.json_yaz(self.yol, veri)

    def liste(self) -> list[dict]:
        with self._kilit:
            veri = self._oku()
        return [{"id": cid, "ad": c["ad"], "isletim": c.get("isletim", ""), "eklenme": c.get("eklenme"),
                 "son_gorulme": c.get("son_gorulme"), "ev": c.get("ev", ""), "surum": c.get("surum", ""),
                 "cevrimici": self.cevrimici(cid)} for cid, c in veri["cihazlar"].items()]

    def getir(self, cid: str) -> dict | None:
        with self._kilit:
            c = self._oku()["cihazlar"].get(cid)
        return {"id": cid, **c, "cevrimici": self.cevrimici(cid)} if c else None

    def sil(self, cid: str) -> bool:
        with self._kosul:
            veri = self._oku()
            if veri["cihazlar"].pop(cid, None) is None:
                return False
            self._yaz(veri)
            self._son.pop(cid, None)
            self._isler.pop(cid, None)
            for rid, s in list(self._surecler.items()):
                if s.cid == cid:
                    s._sonlan(1, "Cihaz kaldırıldı.")
                    self._surecler.pop(rid, None)
            self._kosul.notify_all()
            return True

    def cevrimici(self, cid: str) -> bool:
        son = self._son.get(cid)
        return son is not None and time.monotonic() - son < CEVRIMICI_SN

    # ---- eşleşme
    def istek_ac(self, ad: str, isletim: str, ip: str) -> dict:
        ad = " ".join(str(ad or "").split())[:40] or "Cihaz"
        isletim = isletim if isletim in ISLETIMLER else ""
        with self._kilit:
            simdi = time.monotonic()
            for k, i in list(self._istekler.items()):
                if simdi - i["bas"] > ISTEK_SURESI:
                    del self._istekler[k]
            if sum(1 for i in self._istekler.values() if i["ip"] == ip) >= 5 or len(self._istekler) >= 50:
                raise CihazHatasi("Çok fazla eşleşme isteği; biraz sonra dene.")
            kod = "".join(secrets.choice(KOD_HARF) for _ in range(8))
            kod = kod[:4] + "-" + kod[4:]
            gizli = secrets.token_urlsafe(24)
            self._istekler[gizli] = {"kod": kod, "ad": ad, "isletim": isletim, "bas": simdi, "ip": ip,
                                     "durum": "bekliyor"}
            return {"istek": gizli, "kod": kod, "sure": ISTEK_SURESI}

    def istek_bul(self, kod: str) -> dict | None:
        kod = str(kod or "").strip().upper().replace(" ", "")
        if len(kod) == 8:
            kod = kod[:4] + "-" + kod[4:]
        with self._kilit:
            for i in self._istekler.values():
                if hmac.compare_digest(i["kod"], kod) and i["durum"] == "bekliyor" and \
                        time.monotonic() - i["bas"] <= ISTEK_SURESI:
                    return {"kod": i["kod"], "ad": i["ad"], "isletim": i["isletim"], "ip": i["ip"]}
        return None

    def onayla(self, kod: str, ad: str | None = None) -> dict:
        bulunan = self.istek_bul(kod)
        if not bulunan:
            raise CihazHatasi("Kod geçersiz ya da süresi dolmuş.")
        with self._kilit:
            istek = next(i for i in self._istekler.values() if i["kod"] == bulunan["kod"])
            cid = secrets.token_hex(6)
            gizli = secrets.token_urlsafe(32)
            veri = self._oku()
            veri["cihazlar"][cid] = {"ad": " ".join(str(ad or istek["ad"]).split())[:40] or istek["ad"],
                                     "isletim": istek["isletim"], "eklenme": simdi_iso(), "son_gorulme": None,
                                     "belirtec": ozet(gizli.encode())}
            self._yaz(veri)
            istek.update(durum="onaylandi", belirtec=f"{cid}.{gizli}", cid=cid)
            return {"id": cid, "ad": veri["cihazlar"][cid]["ad"]}

    def istek_durumu(self, gizli: str) -> dict:
        with self._kilit:
            i = self._istekler.get(str(gizli or ""))
            if not i or time.monotonic() - i["bas"] > ISTEK_SURESI:
                self._istekler.pop(str(gizli or ""), None)
                return {"durum": "yok"}
            if i["durum"] != "onaylandi":
                return {"durum": "bekliyor", "kod": i["kod"]}
            del self._istekler[gizli]                   # belirteç yalnız bir kez verilir
            return {"durum": "onaylandi", "cihaz": i["cid"], "belirtec": i["belirtec"]}

    def dogrula(self, baslik: str | None) -> str | None:
        """`Authorization: Bearer <cid>.<gizli>` → cid; değilse None."""
        if not baslik or not baslik.startswith("Bearer "):
            return None
        cid, _, gizli = baslik[7:].strip().partition(".")
        if not CIHAZ_KIMLIGI.fullmatch(cid) or not gizli:
            return None
        with self._kilit:
            c = self._oku()["cihazlar"].get(cid)
        if not c or not hmac.compare_digest(c.get("belirtec", ""), ozet(gizli.encode())):
            return None
        return cid

    # ---- iş kuyruğu
    def _is_ekle(self, cid: str, is_: dict) -> None:
        with self._kosul:
            self._isler.setdefault(cid, []).append(is_)
            self._kosul.notify_all()

    def _surec_birak(self, rid: str) -> None:
        with self._kilit:
            self._surecler.pop(rid, None)

    def baslat(self, cid: str, arg: list[str], dizin: str, ortam: dict) -> UzakSurec:
        if not self.getir(cid):
            raise CihazHatasi("Cihaz kayıtlı değil.")
        rid = secrets.token_hex(8)
        s = UzakSurec(self, cid, rid)
        with self._kilit:
            self._surecler[rid] = s
        self._is_ekle(cid, {"tur": "baslat", "rid": rid, "arg": arg, "dizin": dizin, "ortam": ortam})
        return s

    def bekle(self, cid: str, bilgi: dict, calisanlar: list, sure: float = YOKLAMA_SN) -> list[dict]:
        """Cihazın uzun yoklaması: bekleyen işleri verir. Cihazda çalışıp sunucunun bilmediği süreçler için
        `sonlandir` döner (sunucu yeniden başladıysa)."""
        onceden = self.cevrimici(cid)
        self._son[cid] = time.monotonic()
        with self._kosul:
            veri = self._oku()
            c = veri["cihazlar"].get(cid)
            if c is not None:
                degisti = False
                for alan in ("ev", "surum", "isletim", "makine"):
                    deger = str(bilgi.get(alan) or "")[:200]
                    if deger and c.get(alan) != deger:
                        c[alan], degisti = deger, True
                son = c.get("son_gorulme") or ""
                if degisti or son[:16] != simdi_iso()[:16]:   # diske dakikada bir
                    c["son_gorulme"] = simdi_iso()
                    self._yaz(veri)
            for rid in calisanlar or []:
                if isinstance(rid, str) and rid not in self._surecler:
                    self._isler.setdefault(cid, []).append({"tur": "sonlandir", "rid": rid})
            for s in self._surecler.values():
                if s.cid == cid:
                    s.son_haber = time.monotonic()
        if not onceden and self.cevrimici_oldu:
            threading.Thread(target=self.cevrimici_oldu, args=(cid,), daemon=True).start()
        bitis = time.monotonic() + sure
        with self._kosul:
            while not self._isler.get(cid):
                kalan = bitis - time.monotonic()
                if kalan <= 0:
                    break
                self._kosul.wait(kalan)
                self._son[cid] = time.monotonic()
            isler = self._isler.pop(cid, [])
        self._son[cid] = time.monotonic()
        return isler

    def cikti(self, cid: str, rid: str, stdout: list, stderr: list, bitti: bool, kod) -> bool:
        """Cihazdan gelen çıktı. False: sunucu bu süreci tanımıyor (cihaz durdurmalı)."""
        with self._kilit:
            s = self._surecler.get(rid)
            if s is None or s.cid != cid:
                return False
            s.son_haber = time.monotonic()
            self._son[cid] = time.monotonic()
        s.stdout.ekle([str(x) for x in stdout or []][:5000])
        s.stderr.ekle([str(x) for x in stderr or []][:200])
        if bitti:
            s._sonlan(int(kod) if isinstance(kod, int) else 1)
            self._surec_birak(rid)
        return True

    def _kopuklari_kapat(self) -> None:
        while True:
            time.sleep(10)
            with self._kilit:
                kopuk = [s for s in self._surecler.values() if time.monotonic() - s.son_haber > KOPMA_SN]
            for s in kopuk:
                s._sonlan(1, "Cihazla bağlantı koptu (uyku ya da ağ). Cihaz açılınca sıradakiler sürer.")
                self._surec_birak(s.rid)
