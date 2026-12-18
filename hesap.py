"""Webkonsol üye hesapları (yönetici dışındaki hesaplar).

Her üye ayrı bir Linux kullanıcısıdır (wk-<ad>): root ve sudo yok, ev klasörü 700. Üyenin screen'leri ve Claude'u
systemd geçici birimlerinde çalışır: ProtectProc=invisible ile başkalarının süreçlerini (komut satırları dahil)
göremez, /tmp'si ayrıdır, yetki yükseltemez. Panosu, hafızası ve ekleri kendi evinde durur
(~/.webkonsol/pano.json, ~/hafiza). Yönetici üyenin her şeyini görür; üye yöneticininkileri göremez.
Claude yöneticinin aboneliğiyle çalışır: `claude setup-token` ile alınan uzun ömürlü belirteç TOKEN_YOLU'nda (600)
durur ve yalnız üyenin süreçlerine ortam değişkeni olarak verilir.
"""
from __future__ import annotations

import json
import os
import pwd
import re
import shutil
import subprocess
import time
from pathlib import Path

import guvenlik as g
import oturum
import pano

ONEK = "wk-"
LINUX_ADI = re.compile(r"wk-[a-z0-9-]{1,28}")
TOKEN_YOLU = Path(os.environ.get("WEBKONSOL_UYE_TOKEN", "/etc/webkonsol/claude-uye-token"))
CLAUDE = os.environ.get("WEBKONSOL_CLAUDE", "/usr/local/bin/claude")
KORUMA = ("ProtectProc=invisible", "PrivateTmp=yes", "NoNewPrivileges=yes", "ProtectSystem=full",
          "RestrictSUIDSGID=yes", "ProtectKernelTunables=yes", "ProtectKernelModules=yes", "ProtectControlGroups=yes",
          "ProtectClock=yes", "MemoryMax=4G", "TasksMax=1024")


class HesapHatasi(ValueError):
    pass


def linux_adi(ad: str) -> str:
    return ONEK + re.sub(r"[^a-z0-9-]", "-", ad.lower())[:28].strip("-")


def ev(linux: str) -> Path:
    if not LINUX_ADI.fullmatch(linux or ""):
        raise HesapHatasi("geçersiz hesap")
    try:
        return Path(pwd.getpwnam(linux).pw_dir)
    except KeyError:
        raise HesapHatasi("hesabın Linux kullanıcısı yok") from None


def var_mi(linux: str) -> bool:
    try:
        pwd.getpwnam(linux)
        return True
    except KeyError:
        return False


def sahiplen(yol: Path, linux: str) -> None:
    p = pwd.getpwnam(linux)
    os.chown(yol, p.pw_uid, p.pw_gid)


def yollar(linux: str) -> pano.Yollar:
    """Üyenin pano yolları. Dizinler gerçek dizin olmalı (bağ değil) — root bu dosyalara kaydeder."""
    e = ev(linux)
    for ad in (".webkonsol", "hafiza"):
        try:
            os.close(_uye_dizini(linux, ad))
        except OSError:
            raise HesapHatasi(f"~/{ad} geçerli bir dizin değil") from None
    return pano.Yollar(e / ".webkonsol" / "pano.json", e / ".webkonsol" / "pano-olaylar.jsonl",
                       e / "hafiza" / "proje-durum-panosu.md")


def olustur(linux: str) -> Path:
    """Linux kullanıcısını, ev klasörünü, boş panosunu ve hafıza klasörünü açar."""
    if not LINUX_ADI.fullmatch(linux):
        raise HesapHatasi("geçersiz hesap adı")
    if var_mi(linux):
        raise HesapHatasi("Bu adla bir kullanıcı zaten var.")
    try:
        subprocess.run(["/usr/sbin/useradd", "--create-home", "--home-dir", f"/home/{linux}", "--shell", "/bin/bash",
                        "--user-group", "--key", "UMASK=077", linux], check=True, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as h:
        raise HesapHatasi(f"Kullanıcı açılamadı: {h}") from None
    # aynı adla silinmiş eski bir hesabın screen soket klasörü kalmış olabilir (yeni kullanıcı sahibi değil → screen açılmaz)
    shutil.rmtree(f"/run/screen/S-{linux}", ignore_errors=True)
    e = ev(linux)
    os.chmod(e, 0o700)
    for d in (e / ".webkonsol", e / ".webkonsol" / "ekler", e / "hafiza"):
        d.mkdir(mode=0o700, exist_ok=True)
        sahiplen(d, linux)
    (e / "hafiza" / "kurallar.md").write_text(
        "# Çalışma notları\n\nBu klasör senin kalıcı hafızan: her işte ne istendi, ne yapıldı, ne kaldı buraya yazılır.\n",
        encoding="utf-8")
    sahiplen(e / "hafiza" / "kurallar.md", linux)
    (e / "hafiza" / PROFIL).write_text(PROFIL_BASI, encoding="utf-8")
    sahiplen(e / "hafiza" / PROFIL, linux)
    pano_hazirla(linux)
    return e


def pano_hazirla(linux: str) -> pano.Yollar:
    """Üyenin panosu: yöneticinin projeleri görünmesin diye tek "Genel" projeyle başlar."""
    y = yollar(linux)
    if not y.dosya.exists():
        bos = pano.bos_pano()
        bos["projeler"] = [{"id": "genel", "ad": "Genel"}]
        g.json_yaz(y.dosya, bos)
        sahiplen(y.dosya, linux)
    return y


PROFIL, GECMIS = "kullanici.md", "sohbet-gecmisi.md"
PROFIL_BASI = ("# Kullanıcı\n\nBu hesabın sahibi hakkında kalıcı bilgiler: kim olduğu, nasıl çalışmak istediği, "
               "projeleri, tercihleri. Claude her sohbette okur ve yeni öğrendiğini buraya işler.\n")
GECMIS_BASI = "# Sohbet geçmişi\n\nBütün sohbetler tur tur buraya otomatik yazılır.\n"


def _uye_dizini(linux: str, ad: str) -> int:
    """Üyenin evindeki alt dizin; root olarak açılırken hiçbir adımda sembolik bağ izlenmez (üye `~/hafiza`'yı
    başka yere yönlendirirse root oraya yazmasın/okumasın). Çağıran kapatır."""
    bayrak = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    efd = os.open(ev(linux), bayrak)
    try:
        dfd = os.open(ad, bayrak, dir_fd=efd)
        sahip = os.fstat(efd).st_uid                  # ev klasörü üyenindir (useradd)
    finally:
        os.close(efd)
    if os.fstat(dfd).st_uid != sahip:
        os.close(dfd)
        raise OSError("dizin üyenin değil")
    return dfd


def _guvenli_oku(linux: str, ad: str, son: int) -> str:
    """~/hafiza altındaki dosyanın son `son` karakteri; bağ izlenmez."""
    try:
        dfd = _uye_dizini(linux, "hafiza")
        try:
            fd = os.open(ad, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=dfd)
        finally:
            os.close(dfd)
    except OSError:
        return ""
    with os.fdopen(fd, "rb") as f:
        boy = os.fstat(f.fileno()).st_size
        f.seek(max(0, boy - son * 4))
        return f.read().decode("utf-8", "replace")[-son:]


def kullanici_baglami(linux: str) -> str:
    """Her sohbetin sistem notuna eklenir: profil ve son sohbetlerin özeti."""
    profil = _guvenli_oku(linux, PROFIL, 6000).strip()
    gecmis = _guvenli_oku(linux, GECMIS, 5000).strip()
    parca = [f"Bu hesabın kullanıcısını tanı ve hatırla. Profili ~/hafiza/{PROFIL}: yeni öğrendiğin kalıcı bilgiyi "
             f"(kim olduğu, tercihleri, projeleri, kararları) oraya işle. Bütün sohbetler ~/hafiza/{GECMIS} "
             "dosyasına otomatik yazılıyor; geçmiş bir konu sorulursa oraya bak."]
    if profil:
        parca.append("Kullanıcı profili:\n" + profil)
    if gecmis:
        parca.append("Son sohbetlerden:\n" + gecmis)
    return "\n\n".join(parca)


def gecmise_yaz(linux: str, sohbet_adi: str, tur: list[dict], zaman: str | None = None) -> None:
    """Biten turu kullanıcının sohbet geçmişine ekler (kullanıcının yazdıkları + Claude'un yanıtları)."""
    satir = []
    for m in tur:
        metin = " ".join(str(m.get("metin") or "").split()) if m.get("rol") == "kullanici" else str(m.get("metin") or "").strip()
        if not metin or m.get("rol") not in ("kullanici", "claude"):
            continue
        metin = metin if len(metin) <= 2000 else metin[:2000].rstrip() + "…"
        satir.append(f"**{'Kullanıcı' if m['rol'] == 'kullanici' else 'Claude'}:** {metin}")
    if not satir:
        return
    zaman = zaman or time.strftime("%Y-%m-%d %H:%M")
    kayit = f"\n### {zaman} · {' '.join(sohbet_adi.split())[:80]}\n\n" + "\n\n".join(satir) + "\n"
    try:
        dfd = _uye_dizini(linux, "hafiza")
        st = os.fstat(dfd)
        try:
            fd = os.open(GECMIS, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600, dir_fd=dfd)
        finally:
            os.close(dfd)
    except OSError:
        return
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        os.fchown(f.fileno(), st.st_uid, st.st_gid)
        if os.fstat(f.fileno()).st_size == 0:
            f.write(GECMIS_BASI)
        f.write(kayit)


ROOT_OTURUMU = Path("/root/.claude/.credentials.json")


def token() -> str:
    """Üyenin Claude'u yöneticinin aboneliğiyle çalışır. Ayrı uzun süreli anahtar varsa o; yoksa makinedeki
    oturumun o anki erişim anahtarı (yenileme anahtarı asla verilmez: kopyalanırsa iki taraf birbirini düşürür).
    Erişim anahtarı birkaç saatlik; her yeni tur/screen açılışında güncelini alır."""
    try:
        return TOKEN_YOLU.read_text(encoding="utf-8").strip()
    except OSError:
        pass
    try:
        o = json.loads(ROOT_OTURUMU.read_text(encoding="utf-8")).get("claudeAiOauth") or {}
    except (OSError, ValueError):
        return ""
    if o.get("accessToken") and float(o.get("expiresAt") or 0) / 1000 > time.time() + 300:
        return str(o["accessToken"])
    return ""


def _kok_oturumu() -> dict:
    try:
        return json.loads(ROOT_OTURUMU.read_text(encoding="utf-8")).get("claudeAiOauth") or {}
    except (OSError, ValueError):
        return {}


def _uyeye_yaz(linux: str, dizin: str, ad: str, icerik: str, yalniz_yoksa: bool = False) -> bool:
    """Üyenin evine root olarak güvenli yazım: bağ izlenmez, geçici dosya + yeniden adlandırma, sahibi üye, 600."""
    bayrak = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    efd = os.open(ev(linux), bayrak)
    try:
        st = os.fstat(efd)
        if dizin:
            try:
                os.mkdir(dizin, 0o700, dir_fd=efd)
                os.chown(dizin, st.st_uid, st.st_gid, dir_fd=efd, follow_symlinks=False)
            except FileExistsError:
                pass
            dfd = os.open(dizin, bayrak, dir_fd=efd)
        else:
            dfd = os.dup(efd)
    finally:
        os.close(efd)
    try:
        if os.fstat(dfd).st_uid != st.st_uid:
            return False
        try:
            mevcut = os.stat(ad, dir_fd=dfd, follow_symlinks=False)
            if yalniz_yoksa:
                return False
            fd = os.open(ad, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=dfd)
            with os.fdopen(fd, encoding="utf-8") as f:
                if f.read() == icerik:
                    return False
        except FileNotFoundError:
            mevcut = None
        except (OSError, ValueError):
            pass
        gecici = f".{ad}.{os.getpid()}.yeni"
        fd = os.open(gecici, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=dfd)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            os.fchown(f.fileno(), st.st_uid, st.st_gid)
            f.write(icerik)
        os.replace(gecici, ad, src_dir_fd=dfd, dst_dir_fd=dfd)
        return True
    finally:
        os.close(dfd)


def anahtari_dagit(linux: str) -> bool:
    """Makinedeki Claude oturumunun o anki erişim anahtarını üyenin ~/.claude/.credentials.json'una kaydeder.
    Yenileme anahtarı verilmez (kopyalanırsa iki taraf birbirini düşürür). Çalışan Claude dosya değişince
    yeni anahtarı kendisi okur: uzun açık screen/sohbet yeniden açılmadan sürer."""
    o = _kok_oturumu()
    if not o.get("accessToken"):
        return False
    kayit = {"claudeAiOauth": {"accessToken": o["accessToken"], "refreshToken": None, "expiresAt": o.get("expiresAt"),
                               "scopes": o.get("scopes") or [], "subscriptionType": o.get("subscriptionType"),
                               "rateLimitTier": o.get("rateLimitTier")}}
    try:
        _uyeye_yaz(linux, "", ".claude.json", json.dumps(        # ilk açılış ekranları ve klasör güven sorusu çıkmasın
            {"hasCompletedOnboarding": True, "projects": {str(ev(linux)): {"hasTrustDialogAccepted": True}}}),
            yalniz_yoksa=True)
        return _uyeye_yaz(linux, ".claude", ".credentials.json", json.dumps(kayit))
    except (OSError, HesapHatasi):
        return False


_son_tazeleme = 0.0


def kok_anahtarini_tazele() -> None:
    """Makinede kimse Claude kullanmıyorsa oturumun anahtarı süresi dolunca yenilenmez; üyeler de düşer. Bitmesine
    15 dk kala Claude'a (en küçük modelle, kayıt tutmadan) tek kısa istek atılır, yenilemeyi Claude kendisi yapar."""
    global _son_tazeleme
    kalan = float(_kok_oturumu().get("expiresAt") or 0) / 1000 - time.time()
    if kalan > 15 * 60 or time.time() - _son_tazeleme < 10 * 60:
        return
    _son_tazeleme = time.time()
    try:
        subprocess.run([CLAUDE, "-p", "--model", "haiku", "--no-session-persistence", "Yalnız 'tamam' yaz."],
                       cwd="/tmp", capture_output=True, timeout=120,
                       env={"HOME": "/root", "PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"})
    except (OSError, subprocess.SubprocessError):
        pass


def ortam(linux: str, sid: str | None = None) -> dict:
    e, y = ev(linux), yollar(linux)
    o = {"HOME": str(e), "USER": linux, "LOGNAME": linux, "SHELL": "/bin/bash", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
         "TERM": "xterm-256color", "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
         "PANO_DOSYA": str(y.dosya), "PANO_OLAY_DOSYA": str(y.olay), "PANO_HAFIZA_DOSYA": str(y.hafiza),
         "WEBKONSOL_HAFIZA": str(e / "hafiza")}
    if TOKEN_YOLU.exists():                         # ayrı uzun süreli anahtar verilmişse o
        o["CLAUDE_CODE_OAUTH_TOKEN"] = token()
    else:                                           # yoksa ~/.claude/.credentials.json (sunucu güncel tutar)
        anahtari_dagit(linux)
    if sid:
        o["WEBKONSOL_SOHBET"] = sid
    return o


def calistir(linux: str, komut: list[str], dizin: str, birim: str, ortam_: dict, boru: bool = True) -> list[str]:
    """Komutu üyenin kullanıcısıyla korumalı geçici birimde çalıştıran systemd-run komut satırı."""
    arg = ["/usr/bin/systemd-run", "--quiet", "--collect", f"--unit={birim}", f"--working-directory={dizin}",
           "-p", f"User={linux}", "-p", f"Group={linux}"]
    for p in KORUMA:
        arg += ["-p", p]
    for k, v in ortam_.items():
        arg += ["-E", f"{k}={v}"]
    if boru:
        arg += ["--pipe", "--wait"]
    return arg + ["--", *komut]


def durdur(birim: str) -> None:
    subprocess.run(["/usr/bin/systemctl", "stop", "--no-block", birim], capture_output=True, timeout=10)


def dizin_dogrula(linux: str, dizin: str | None) -> str:
    """Üye yalnız kendi evinde çalışır."""
    e = ev(linux)
    yol = Path(dizin or e).expanduser()
    try:
        gercek = yol.resolve(strict=True)
    except OSError:
        raise HesapHatasi(f"Dizin yok: {yol}") from None
    if gercek != e and e not in gercek.parents or not gercek.is_dir():
        raise HesapHatasi(f"Yalnız kendi klasöründe ({e}) çalışabilirsin.")
    return str(gercek)


# ---------------------------------------------------------------- screen

def _kullanici_olarak(linux: str, *komut: str, **ek):
    return subprocess.run(["/usr/sbin/runuser", "-u", linux, "--", *komut], capture_output=True, text=True, timeout=10,
                          env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C", "LANG": "C", "HOME": str(ev(linux))}, **ek)


def screenler(linux: str, ad: str = "") -> list[dict]:
    """Üyenin screen'leri; hedef "wk-ad:oturum" biçiminde (terminal bağlantısı bu adla kurulur)."""
    try:
        cikti = _kullanici_olarak(linux, "screen", "-ls").stdout
    except (OSError, subprocess.SubprocessError, HesapHatasi):
        return []
    sonuc = oturum.screen_ayristir(cikti)
    for o in sonuc:
        o.update({"yerel": o["hedef"], "hedef": f"{linux}:{o['hedef']}", "hesap": ad or linux[len(ONEK):], "linux": linux})
    return sonuc


def screen_ac(linux: str, ad: str, *, claude: bool = False, dizin: str | None = None) -> dict:
    ad = (ad or "").strip()
    if not oturum.OTURUM_ADI.fullmatch(ad):
        raise HesapHatasi("Oturum adı 1–64 karakter olmalı: harf, rakam, nokta, alt çizgi, tire.")
    if any(o["ad"] == ad for o in screenler(linux)):
        raise HesapHatasi(f"“{ad}” adında bir oturum zaten var.")
    dizin = dizin_dogrula(linux, dizin)
    kabuk = (f"{CLAUDE}; exec bash -l" if claude else "exec bash -l")
    birim = f"wk-screen-{linux[len(ONEK):]}-{re.sub(r'[^A-Za-z0-9-]', '-', ad)[:40]}-{int(time.time())}"
    try:
        subprocess.run(calistir(linux, ["/usr/bin/screen", "-DmS", ad, "bash", "-lc", kabuk], dizin, birim,
                                ortam(linux), boru=False), check=True, capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as h:
        raise HesapHatasi(f"Oturum açılamadı: {h}") from None
    for _ in range(100):                            # yeni kullanıcının ilk screen'i (soket dizini) birkaç sn sürebilir
        o = next((x for x in screenler(linux) if x["ad"] == ad), None)
        if o:
            return o
        time.sleep(0.05)
    raise HesapHatasi("Oturum açıldı ama listede görünmedi.")


def screen_kapat(linux: str, yerel: str) -> dict:
    o = next((x for x in screenler(linux) if yerel in (x["yerel"], f"{x['pid']}.{x['ad']}")), None)
    if not o:
        raise HesapHatasi("Bu adla açık bir oturum yok.")
    _kullanici_olarak(linux, "screen", "-S", f"{o['pid']}.{o['ad']}", "-X", "quit")
    for _ in range(40):
        if not any(x["pid"] == o["pid"] for x in screenler(linux)):
            return o
        time.sleep(0.05)
    raise HesapHatasi("Kapatma komutu gitti ama oturum hâlâ listede.")
