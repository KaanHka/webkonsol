#!/usr/bin/env python3
"""Webkonsol ayar komutları (root olarak çalışır, sır yazdırmaz):

  ayar.py kurulum-linki [--dakika 120]   tek kullanımlık kurulum bağlantısı: kullanıcı adı, şifre ve
                                         Google Authenticator tarayıcıda belirlenir. Kurulum varsa onu
                                         değiştirir (kayıp telefon / şifre yenileme).
  ayar.py durum                          kurulum, 2FA, açık oturum ve engel sayısı
  ayar.py engelleri-sifirla              hatalı giriş engellerini kaldırır
  ayar.py oturumlari-kapat               bütün tarayıcı oturumlarını kapatır (giris servisini yeniden başlat)
  ayar.py telegram-eslestir [--dakika 15] Telegram botu için tek kullanımlık eşleştirme kodu (/start <kod>)
  ayar.py hesap-linki                    yeni hesap daveti: süresiz, hesap açılınca geçersiz olur. Açılan hesap
                                         ayrı bir Linux kullanıcısıdır; yalnız kendi screen/sohbet/panosunu görür.
  ayar.py hesaplar                       üye hesaplarının listesi
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guvenlik as g  # noqa: E402

AYAR_YOLU = Path(os.environ.get("WEBKONSOL_AYAR", "/etc/webkonsol/ayar.json"))
VERI = Path(os.environ.get("WEBKONSOL_VERI", "/var/lib/webkonsol"))
VARSAYILAN_ALAN = "webkonsol.example.com"
KOK_HARFLERI = "abcdefghijkmnpqrstuvwxyz23456789"
TELEGRAM = AYAR_YOLU.parent / "telegram.json"


def ayar_oku() -> dict:
    return g.json_oku(AYAR_YOLU, {})


def ayar_yaz(veri: dict) -> None:
    AYAR_YOLU.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(AYAR_YOLU.parent, 0o700)
    g.json_yaz(AYAR_YOLU, veri)


def kurulum_linki(dakika: int, alan: str = "") -> None:
    ayar = ayar_oku()
    if alan:
        ayar["alan"] = alan
    ayar.setdefault("kok", "/" + "".join(secrets.choice(KOK_HARFLERI) for _ in range(12)))
    ayar.setdefault("alan", VARSAYILAN_ALAN)
    belirtec = secrets.token_hex(20)    # yalnız harf/rakam: bağlantı tanıyıcıları sondaki _ - karakterini düşürebiliyor
    ayar["kurulum"] = {"ozet": hashlib.sha256(belirtec.encode()).hexdigest(),
                       "anahtar": g.totp_yeni_anahtar(), "bitis": int(time.time()) + dakika * 60}
    ayar_yaz(ayar)
    if ayar.get("hash"):
        print("Uyarı: kurulum zaten var. Bu bağlantı kullanılınca şifre ve Google Authenticator değişir.")
    print(f"Kurulum bağlantısı ({dakika} dk geçerli, tek kullanımlık):")
    print(f"https://{ayar['alan']}{ayar['kok']}/kurulum?t={belirtec}")


def hesap_linki() -> None:
    ayar = ayar_oku()
    if not ayar.get("kok") or not ayar.get("hash"):
        sys.exit("Önce yönetici kurulumu: ayar.py kurulum-linki")
    belirtec = secrets.token_hex(20)
    eski = ayar.get("davet")
    ayar["davet"] = {"ozet": hashlib.sha256(belirtec.encode()).hexdigest(), "anahtar": g.totp_yeni_anahtar(),
                     "olusturma": int(time.time())}
    ayar_yaz(ayar)
    if eski:
        print("Not: önceki kullanılmamış davet bağlantısı geçersiz oldu.")
    print("Hesap oluşturma bağlantısı (süresiz, hesap açılınca geçersiz olur):")
    print(f"https://{ayar.get('alan', VARSAYILAN_ALAN)}{ayar['kok']}/kayit?t={belirtec}")


def hesaplari_yaz() -> None:
    hesaplar = ayar_oku().get("hesaplar") or {}
    if not hesaplar:
        print("Üye hesabı yok.")
    for ad, h in sorted(hesaplar.items()):
        print(f"{ad:20} {h.get('linux', '?'):24} açılış {h.get('olusturma', '?')}")
    if ayar_oku().get("davet"):
        print("(kullanılmamış bir davet bağlantısı var)")


def telegram_eslestir(dakika: int) -> None:
    """Botu sahibiyle eşleştirmek için tek kullanımlık 6 haneli kod (eski eşleşme kaldırılır)."""
    t = g.json_oku(TELEGRAM, {})
    if not t.get("token"):
        sys.exit(f"{TELEGRAM}: bot anahtarı yok")
    kod = f"{secrets.randbelow(10 ** 6):06d}"
    t["eslestirme"] = {"ozet": hashlib.sha256(kod.encode()).hexdigest(), "bitis": int(time.time()) + dakika * 60}
    t["sohbet"] = None
    g.json_yaz(TELEGRAM, t)
    print(f"Eşleştirme kodu ({dakika} dk geçerli, tek kullanımlık): {kod}")
    print(f"Bota şunu yaz: /start {kod}")


def durum() -> None:
    ayar = ayar_oku()
    if not ayar:
        print(f"{AYAR_YOLU} yok: önce kurulum-linki")
        return
    kurulum = ayar.get("kurulum")
    print(f"adres     : https://{ayar.get('alan', VARSAYILAN_ALAN)}{ayar.get('kok', '?')}/")
    print(f"kullanıcı : {ayar.get('kullanici') or '(tanımsız)'}")
    print(f"şifre     : {'var' if ayar.get('hash') else 'yok'}")
    print(f"2FA       : {'etkin' if (ayar.get('totp') or {}).get('anahtar') else 'yok'}")
    if kurulum:
        kalan = int(kurulum.get("bitis", 0) - time.time())
        print(f"kurulum   : bağlantı bekliyor ({max(0, kalan) // 60} dk kaldı)" if kalan > 0
              else "kurulum   : bağlantının süresi dolmuş")
    oturumlar = g.Oturumlar(VERI / "oturumlar.json")
    kilit = g.Kilit(VERI / "engeller.json")
    engelli = sum(1 for ip in kilit.kayit if kilit.kalan(ip))
    print(f"oturum    : {oturumlar.sayi()} açık")
    print(f"engel     : {engelli} IP engelli")


def main() -> None:
    p = argparse.ArgumentParser(description="Webkonsol ayarları")
    alt = p.add_subparsers(dest="komut", required=True)
    k = alt.add_parser("kurulum-linki", help="tek kullanımlık kurulum bağlantısı")
    k.add_argument("--dakika", type=int, default=120)
    k.add_argument("--alan", default="", help="alan adı, ör. konsol.ornek.com (bir kez verilir)")
    t = alt.add_parser("telegram-eslestir", help="Telegram botu için eşleştirme kodu")
    t.add_argument("--dakika", type=int, default=15)
    alt.add_parser("durum")
    alt.add_parser("hesap-linki")
    alt.add_parser("hesaplar")
    alt.add_parser("engelleri-sifirla")
    alt.add_parser("oturumlari-kapat")
    a = p.parse_args()
    if os.geteuid() != 0 and "WEBKONSOL_AYAR" not in os.environ:
        sys.exit("root olarak çalıştır")
    if a.komut == "kurulum-linki":
        if a.alan and not re.fullmatch(r"[a-z0-9.-]{3,253}", a.alan):
            sys.exit("geçersiz alan adı")
        kurulum_linki(max(5, min(a.dakika, 24 * 60)), a.alan)
    elif a.komut == "telegram-eslestir":
        telegram_eslestir(max(2, min(a.dakika, 120)))
    elif a.komut == "durum":
        durum()
    elif a.komut == "hesap-linki":
        hesap_linki()
    elif a.komut == "hesaplar":
        hesaplari_yaz()
    elif a.komut == "engelleri-sifirla":
        print(f"{g.Kilit(VERI / 'engeller.json').hepsini_kaldir()} kayıt silindi")
    elif a.komut == "oturumlari-kapat":
        print(f"{g.Oturumlar(VERI / 'oturumlar.json').hepsini_kapat()} oturum kapatıldı; "
              "giris servisini yeniden başlat: systemctl restart webkonsol-giris")


if __name__ == "__main__":
    main()
