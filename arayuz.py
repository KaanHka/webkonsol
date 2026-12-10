"""Webkonsol sayfa şablonları.

Tek CSS, sade arayüz: koyu tema varsayılan, sistem açık temadaysa açık (terminal sayfası hep koyu).
Değişken metinler html.escape'ten geçer, betikler CSP nonce'ıyla çalışır, tarayıcı popup'ı (alert/confirm) yok.
"""
from __future__ import annotations

import html
import json


def e(metin) -> str:
    return html.escape(str(metin), quote=True)


def json_gom(veri) -> str:
    """<script type="application/json"> içine güvenli gömme."""
    return (json.dumps(veri, ensure_ascii=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


STIL = r"""
:root{
  --bg:#0f1115;--yuzey:#15181d;--yuzey2:#1b1f25;--cizgi:#252a31;--cizgi2:#323842;
  --yazi:#e7e9ec;--soluk:#9097a1;--ince:#646b75;
  --dugme:#e7e9ec;--dugme-yazi:#0f1115;--hata:#f0716a;--iyi:#3fb950;--odak:#7aa7ff;
  --mono:ui-monospace,"SF Mono",SFMono-Regular,"JetBrains Mono",Menlo,Consolas,"Liberation Mono",monospace;
  --sans:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  color-scheme:dark;
}
@media (prefers-color-scheme:light){
  :root:not(.koyu){
    --bg:#f7f7f5;--yuzey:#fff;--yuzey2:#f1f1ee;--cizgi:#e6e6e2;--cizgi2:#d4d4cf;
    --yazi:#17181b;--soluk:#62666e;--ince:#9a9ea5;
    --dugme:#17181b;--dugme-yazi:#fff;--hata:#c4392f;--iyi:#1a7f37;--odak:#2b62d9;
    color-scheme:light;
  }
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--bg);color:var(--yazi);font:14px/1.5 var(--sans);-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
button,input,textarea{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--odak);outline-offset:2px}

.ortala{min-height:100dvh;display:grid;place-items:center;padding:24px}
.kutu{width:100%;max-width:340px}
.kutu.genis{max-width:440px}
.marka{font-weight:600;letter-spacing:-.01em}
.kutu h1{font-size:20px;font-weight:600;letter-spacing:-.015em;margin:28px 0 6px}
.aciklama{color:var(--soluk);margin:0 0 24px}
.dikey{display:grid;gap:14px}
.dikey label{display:grid;gap:6px;font-size:13px;color:var(--soluk)}
.alan{background:var(--yuzey);border:1px solid var(--cizgi2);border-radius:7px;height:38px;padding:0 11px;
  color:var(--yazi);font-size:14px;outline:none;width:100%;transition:border-color .12s,box-shadow .12s}
.alan:focus{border-color:var(--odak);box-shadow:0 0 0 3px color-mix(in srgb,var(--odak) 22%,transparent)}
.alan.kod{font-family:var(--mono);letter-spacing:.2em;font-size:15px}
.dugme{height:38px;border:0;border-radius:7px;background:var(--dugme);color:var(--dugme-yazi);
  font-weight:600;cursor:pointer;margin-top:4px}
.dugme:hover{opacity:.92}
.hata{color:var(--hata);font-size:13px;margin:0}
.ince-not{color:var(--ince);font-size:12.5px;margin:0}
.qr{display:grid;grid-template-columns:132px 1fr;gap:16px;align-items:center;padding:14px;
  border:1px solid var(--cizgi);border-radius:9px;background:var(--yuzey)}
.qr svg{width:132px;height:132px;display:block;border-radius:4px}
.qr p{margin:0 0 6px;color:var(--soluk);font-size:12.5px}
.anahtar{font-family:var(--mono);font-size:12.5px;line-height:1.75;color:var(--yazi);word-break:break-all}
.ayrim{border:0;border-top:1px solid var(--cizgi);margin:6px 0}

.ust{height:52px;display:flex;align-items:center;gap:20px;padding:0 24px;border-bottom:1px solid var(--cizgi)}
.ust nav{margin-left:auto;display:flex;align-items:center;gap:20px;color:var(--soluk);min-width:0;overflow-x:auto;
  scrollbar-width:none;white-space:nowrap}
.ust nav::-webkit-scrollbar{display:none}
.ust .marka{flex:none}
.ust{position:relative}
.menu-ac{display:none}
.menu-dugme{display:none;margin-left:auto;width:38px;height:34px;border-radius:9px;border:1px solid var(--cizgi);
  align-items:center;justify-content:center;flex-direction:column;gap:4px;cursor:pointer;flex:none}
.menu-dugme i{display:block;width:16px;height:1.6px;border-radius:1px;background:var(--yazi);transition:transform .15s,opacity .15s}
@media (max-width:760px){
  .menu-dugme{display:inline-flex}
  .ust nav{display:none;position:absolute;top:calc(100% + 6px);right:10px;z-index:60;flex-direction:column;align-items:stretch;
    gap:2px;min-width:200px;padding:6px;margin:0;background:var(--yuzey);border:1px solid var(--cizgi2);border-radius:12px;
    box-shadow:0 14px 40px -12px rgba(0,0,0,.5);overflow:visible}
  .ust nav a,.ust nav .metin-dugme{display:block;padding:9px 12px;border-radius:8px;text-align:left;color:var(--yazi);font-size:15px;line-height:1.35}
  .ust nav a:hover,.ust nav .metin-dugme:hover,.ust nav a[aria-current]{background:var(--yuzey2)}
  .menu-ac:checked ~ nav{display:flex}
  .menu-ac:checked ~ .menu-dugme i:nth-child(1){transform:translateY(5.6px) rotate(45deg)}
  .menu-ac:checked ~ .menu-dugme i:nth-child(2){opacity:0}
  .menu-ac:checked ~ .menu-dugme i:nth-child(3){transform:translateY(-5.6px) rotate(-45deg)}
}
.ust nav a:hover,.metin-dugme:hover{color:var(--yazi)}
.metin-dugme{background:none;border:0;padding:0;color:var(--soluk);cursor:pointer}
.metin-dugme.uyari{color:var(--hata)}
.sayfa{max-width:920px;margin:0 auto;padding:32px 24px 64px}
.sayfa-baslik{display:flex;align-items:baseline;gap:10px;margin-bottom:14px}
.sayfa-baslik h1{margin:0;font-size:18px;font-weight:600;letter-spacing:-.01em}
.sayac{color:var(--ince);font-variant-numeric:tabular-nums}
table.liste{width:100%;border-collapse:collapse}
.liste th{text-align:left;font-weight:500;font-size:12px;color:var(--ince);padding:0 12px 8px;border-bottom:1px solid var(--cizgi)}
.liste td{padding:0;border-bottom:1px solid var(--cizgi)}
.liste td a{display:block;padding:12px}
.liste tbody tr:hover td{background:var(--yuzey)}
.liste .ad{font-family:var(--mono);font-size:13.5px}
.liste td.islem{text-align:right;white-space:nowrap;padding:0 12px}
.liste td.islem .metin-dugme{opacity:0;transition:opacity .12s}
.liste tbody tr:hover td.islem .metin-dugme,.liste td.islem .metin-dugme:focus-visible,.liste td.islem .metin-dugme.uyari{opacity:1}
@media (hover:none){.liste td.islem .metin-dugme{opacity:1}}
.sayfa-baslik .bosluk{flex:1}
.dugme.kucuk{height:32px;padding:0 14px;margin:0;font-size:13px}
.dugme.ikincil{background:transparent;color:var(--yazi);border:1px solid var(--cizgi2)}
.dugme:disabled{opacity:.5;cursor:default}
.mono{font-family:var(--mono)}
.yeni-form{display:none;flex-wrap:wrap;gap:12px;align-items:flex-end;padding:14px;border:1px solid var(--cizgi);
  border-radius:9px;background:var(--yuzey);margin:0 0 16px}
.yeni-form.acik{display:flex}
.yeni-form label{display:grid;gap:5px;font-size:12.5px;color:var(--soluk)}
.yeni-form .alan{height:34px;width:auto}
.yeni-form .alan.ad{width:190px}
.yeni-form .alan.dizin{width:300px}
.yeni-form .dugmeler{display:flex;gap:8px}
.yeni-form .hata{flex-basis:100%}
.hata:empty{display:none}
#liste-hata{margin:0 0 12px}
.durum{color:var(--soluk);display:inline-flex;align-items:center;gap:8px}
.nokta{width:7px;height:7px;border-radius:50%;background:var(--ince);flex:none}
.nokta.bagli{background:var(--iyi)}
.zaman{color:var(--soluk);font-variant-numeric:tabular-nums}
.bos{color:var(--soluk);padding:48px 0;text-align:center}
.mesaj{padding:64px 0;text-align:center}
.mesaj h1{font-size:18px;margin:0 0 8px}
.mesaj p{color:var(--soluk);margin:0 0 20px}
.mesaj a{color:var(--yazi);border-bottom:1px solid var(--cizgi2)}
@media (max-width:560px){
  .ust{padding:0 16px;gap:14px}.ust nav{gap:16px}.sayfa{padding:24px 16px 48px}
  .liste .gizle-dar{display:none}
}

.terminal-sayfasi{overflow:hidden;height:100dvh;background:#0f1115}
.tbar{position:fixed;inset:0 0 auto 0;height:36px;display:flex;align-items:center;gap:10px;padding:0 14px;
  background:#0f1115;border-bottom:1px solid #22262d;color:var(--soluk);font-size:13px;z-index:2}
.tbar a:hover{color:var(--yazi)}
.tbar .ayrac{color:var(--ince)}
.tbar .oturum-adi{font-family:var(--mono);color:var(--yazi);font-size:12.5px}
.tbar .bosluk{flex:1}
#terminal{position:fixed;top:36px;left:0;width:100%;height:calc(100dvh - 36px);border:0;display:block;background:#0f1115}

.notlar{position:fixed;top:0;right:0;bottom:0;width:min(380px,100%);background:var(--yuzey);
  border-left:1px solid var(--cizgi);box-shadow:-16px 0 40px rgba(0,0,0,.28);display:flex;flex-direction:column;
  z-index:10;transform:translateX(100%);visibility:hidden;transition:transform .16s ease,visibility 0s linear .16s}
.notlar.acik{transform:none;visibility:visible;transition:transform .16s ease}
.notlar-ust{height:52px;flex:none;display:flex;align-items:center;gap:18px;padding:0 16px;border-bottom:1px solid var(--cizgi)}
.notlar-ust strong{font-weight:600;margin-right:auto}
.notlar-liste{list-style:none;margin:0;padding:14px 16px;overflow-y:auto;flex:1;display:flex;flex-direction:column;gap:14px}
.notlar-liste time{display:block;color:var(--ince);font-size:11.5px;margin-bottom:2px;font-variant-numeric:tabular-nums}
.notlar-liste p{margin:0;white-space:pre-wrap;word-break:break-word}
.notlar-liste .notlar-bos{color:var(--soluk);margin:auto;text-align:center}
.notlar form{flex:none;border-top:1px solid var(--cizgi);padding:12px 16px 16px}
.notlar textarea{width:100%;min-height:78px;background:var(--bg);border:1px solid var(--cizgi2);border-radius:7px;
  padding:9px 11px;resize:vertical;line-height:1.45;outline:none}
.notlar textarea:focus{border-color:var(--odak)}
.notlar .ipucu{color:var(--ince);font-size:11.5px;margin:6px 0 0}
@media (max-width:768px){.notlar,#notlar-ac{display:none!important}}

.sunucu-durum{display:inline-flex;gap:12px;font-size:12px;color:var(--soluk);font-variant-numeric:tabular-nums;
  padding:3px 10px;border:1px solid var(--cizgi);border-radius:999px;white-space:nowrap}
.sunucu-durum span{display:inline-flex;align-items:center;gap:5px}
.sunucu-durum i{width:6px;height:6px;border-radius:50%;background:var(--iyi);display:inline-block}
.sunucu-durum .orta i{background:#d29922}.sunucu-durum .yuksek i{background:var(--hata)}
.sunucu-durum .yuksek{color:var(--hata)}
@media (max-width:860px){.sunucu-durum .gizle-dar{display:none}}
@media (max-width:560px){.sunucu-durum{display:none!important}}

.ayar-liste{list-style:none;margin:0;padding:0;border:1px solid var(--cizgi);border-radius:10px;background:var(--yuzey)}
.ayar-liste li{display:flex;gap:16px;align-items:center;padding:14px 16px;border-top:1px solid var(--cizgi)}
.ayar-liste li:first-child{border-top:0}
.ayar-liste .ayar-yazi{flex:1;min-width:0}
.ayar-liste strong{display:block;font-weight:550}
.ayar-liste p{margin:2px 0 0;color:var(--soluk);font-size:13px}
.anahtar-dugme{position:relative;flex:none;width:40px;height:23px;border-radius:999px;border:0;background:var(--cizgi2);
  cursor:pointer;transition:background .15s}
.anahtar-dugme::after{content:"";position:absolute;top:3px;left:3px;width:17px;height:17px;border-radius:50%;
  background:#fff;transition:transform .15s}
.anahtar-dugme[aria-checked="true"]{background:var(--iyi)}
.anahtar-dugme[aria-checked="true"]::after{transform:translateX(17px)}
.anahtar-dugme:disabled{opacity:.5;cursor:default}
.ayar-bolum{font-size:12px;color:var(--ince);text-transform:uppercase;letter-spacing:.06em;margin:28px 0 10px}

.rutin-kart{border:1px solid var(--cizgi);border-radius:10px;background:var(--yuzey);padding:14px 16px;margin:0 0 12px}
.rutin-kart.kapali{opacity:.6}
.rutin-ust{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.rutin-ust strong{font-weight:600;font-size:15px}
.rutin-zaman{font-family:var(--mono);font-size:12.5px;color:var(--yazi);background:var(--yuzey2);border-radius:6px;padding:2px 8px}
.rutin-ust .bosluk{flex:1}
.rutin-metin{margin:8px 0 6px;color:var(--soluk);white-space:pre-wrap;word-break:break-word;font-size:13.5px;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.rutin-alt{display:flex;gap:14px;flex-wrap:wrap;color:var(--ince);font-size:12.5px}
.rutin-alt a{color:var(--soluk);border-bottom:1px solid var(--cizgi2)}
.rutin-alt .uyari{color:var(--hata)}
.rutin-etiket{font-size:11.5px;color:var(--soluk);border:1px solid var(--cizgi2);border-radius:999px;padding:1px 8px}
.istem-liste{display:grid;gap:10px;margin:0 0 12px}
.sayfa > .dugmeler{display:flex;gap:10px;align-items:center}
.istem-satir{display:grid;grid-template-columns:180px minmax(0,1fr) auto;gap:10px;align-items:start;padding:12px;border:1px solid var(--cizgi);border-radius:10px;background:var(--yuzey)}
.istem-ad{display:flex;align-items:center;gap:4px}
.istem-on{font-family:var(--mono);color:var(--odak);font-weight:600}
.istem-satir textarea{height:auto;min-height:38px;padding:8px 11px;resize:vertical;line-height:1.45}
.istem-satir .metin-dugme{padding-top:9px}
@media (max-width:560px){.istem-satir{grid-template-columns:minmax(0,1fr) auto}.istem-satir textarea{grid-column:1/-1;grid-row:2}}
.rutin-form{display:grid;gap:12px;border:1px solid var(--cizgi);border-radius:10px;background:var(--yuzey);padding:16px;margin:0 0 18px}
.rutin-form[hidden]{display:none}
.rutin-form label{display:grid;gap:5px;font-size:12.5px;color:var(--soluk)}
.rutin-form textarea.alan{height:auto;min-height:96px;padding:9px 11px;resize:vertical;line-height:1.45}
.rutin-form .satir{display:flex;gap:12px;flex-wrap:wrap;align-items:end}
.rutin-form .satir > label{flex:1;min-width:140px}
.gun-sec{display:flex;gap:6px;flex-wrap:wrap}
.gun-sec button{height:32px;min-width:42px;border-radius:7px;border:1px solid var(--cizgi2);background:transparent;
  color:var(--soluk);cursor:pointer;font-size:13px}
.gun-sec button[aria-pressed="true"]{background:var(--dugme);color:var(--dugme-yazi);border-color:var(--dugme)}
.gun-hizli{display:flex;gap:14px;font-size:12.5px}
.rutin-form .dugmeler{display:flex;gap:8px}
"""


def iskelet(baslik: str, govde: str, nonce: str, kok: str, *, sinif: str = "", koyu: bool = False,
            betikler: str = "") -> str:
    return f"""<!doctype html>
<html lang="tr"{' class="koyu"' if koyu else ''}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow, noarchive">
<link rel="icon" href="data:,">
<title>{e(baslik)}</title>
<style>{STIL}</style>
</head>
<body class="{e(sinif)}" data-kok="{e(kok)}">
{govde}
{betikler}
</body>
</html>"""


def betik(nonce: str, kod: str) -> str:
    return f'<script nonce="{e(nonce)}">{kod}</script>'


# ---------------------------------------------------------------- giriş ve kurulum

def giris_sayfasi(kok: str, nonce: str, *, hata: str = "", kullanici: str = "", kurulu: bool = True) -> str:
    if not kurulu:
        icerik = """<h1>Kurulum bekleniyor</h1>
<p class="aciklama">Henüz kullanıcı tanımlı değil. Sunucuda <code>ayar.py kurulum-linki</code> ile
tek kullanımlık kurulum bağlantısı oluştur.</p>"""
    else:
        hata_html = f'<p class="hata" role="alert">{e(hata)}</p>' if hata else ""
        icerik = f"""<h1>Giriş</h1>
<p class="aciklama">Screen oturumlarına bağlanmak için giriş yap.</p>
<form class="dikey" method="post" action="{e(kok)}/giris">
  <label>Kullanıcı adı<input class="alan" name="k" value="{e(kullanici)}" autocomplete="username"
    autocapitalize="none" spellcheck="false" required{'' if kullanici else ' autofocus'}></label>
  <label>Şifre<input class="alan" name="s" type="password" autocomplete="current-password" required></label>
  <label>Doğrulama kodu<input class="alan kod" name="kod" inputmode="numeric" pattern="[0-9 ]*" maxlength="7"
    autocomplete="one-time-code" placeholder="000000" required{' autofocus' if kullanici else ''}></label>
  {hata_html}
  <button class="dugme" type="submit">Giriş yap</button>
</form>"""
    govde = f"""<main class="ortala"><div class="kutu">
<div class="marka">Webkonsol</div>
{icerik}
</div></main>"""
    return iskelet("Giriş · Webkonsol", govde, nonce, kok)


def kurulum_sayfasi(kok: str, nonce: str, *, belirtec: str, anahtar: str, qr_svg: str,
                    hata: str = "", kullanici: str = "", davet: bool = False) -> str:
    baslik, eylem, dugme = ("Hesap oluştur", "kayit", "Hesabı oluştur") if davet else ("Kurulum", "kurulum", "Kurulumu tamamla")
    gruplu = " ".join(anahtar[i:i + 4] for i in range(0, len(anahtar), 4))
    hata_html = f'<p class="hata" role="alert">{e(hata)}</p>' if hata else ""
    govde = f"""<main class="ortala"><div class="kutu genis">
<div class="marka">Webkonsol</div>
<h1>{baslik}</h1>
<p class="aciklama">Kullanıcı adını ve şifreni belirle, sonra QR kodu Google Authenticator ile okut.
Bu bağlantı tek kullanımlıktır.</p>
<form class="dikey" method="post" action="{e(kok)}/{eylem}" autocomplete="off">
  <input type="hidden" name="t" value="{e(belirtec)}">
  <label>Kullanıcı adı<input class="alan" name="k" value="{e(kullanici)}" autocomplete="username"
    autocapitalize="none" spellcheck="false" pattern="[a-z0-9._\\-]{{3,32}}" required autofocus></label>
  <label>Şifre<input class="alan" name="s" type="password" autocomplete="new-password" minlength="12" required></label>
  <label>Şifre (tekrar)<input class="alan" name="s2" type="password" autocomplete="new-password" minlength="12" required></label>
  <p class="ince-not">Kullanıcı adı küçük harf, rakam, nokta, tire. Şifre en az 12 karakter.</p>
  <hr class="ayrim">
  <div class="qr">
    {qr_svg}
    <div><p>Google Authenticator → “+” → QR kodu tara. Kamera yoksa “Kurulum anahtarı gir”:</p>
    <div class="anahtar">{e(gruplu)}</div></div>
  </div>
  <label>Uygulamadaki 6 haneli kod<input class="alan kod" name="kod" inputmode="numeric" pattern="[0-9 ]*"
    maxlength="7" autocomplete="one-time-code" placeholder="000000" required></label>
  {hata_html}
  <button class="dugme" type="submit">{dugme}</button>
</form>
</div></main>"""
    return iskelet(f"{baslik} · Webkonsol", govde, nonce, kok)


def mesaj_sayfasi(kok: str, nonce: str, baslik: str, metin: str, *, oturumlu: bool = False,
                  oz: dict | None = None, yonetici: bool = False) -> str:
    bag = (f'<a href="{e(kok)}/sohbet">Sohbete dön</a>' if oturumlu else f'<a href="{e(kok)}/giris">Giriş sayfası</a>')
    govde = f"""{ust_cubuk(kok, oz=oz, yonetici=yonetici) if oturumlu else ''}
<main class="sayfa"><div class="mesaj"><h1>{e(baslik)}</h1><p>{e(metin)}</p>{bag}</div></main>"""
    return iskelet(f"{baslik} · Webkonsol", govde, nonce, kok)


# ---------------------------------------------------------------- oturumlu sayfalar

PANO_VAR = True       # Pano (proje/karar panosu): pano.py + pano_arayuz.html


def ust_cubuk(kok: str, *, notlar: bool = False, oz: dict | None = None, yonetici: bool = False) -> str:
    """oz: ozellik.oku() sonucu (None: hepsi açık). Ayarlar ve sunucu göstergesi yalnız yöneticide."""
    acik = lambda ad: oz is None or oz.get(ad, True)
    notlar_dugme = ('<button class="metin-dugme" id="notlar-ac" type="button">Notlar</button>'
                    if notlar and acik("notlar") else "")
    oturumlar = f'<a href="{e(kok)}/">Oturumlar</a>' if acik("oturumlar") else ""
    pano = f'<a href="{e(kok)}/pano">Pano</a>' if PANO_VAR and acik("pano") else ""
    rutin = f'<a href="{e(kok)}/rutinler">Rutinler</a>' if yonetici and acik("rutinler") else ""
    ayarlar = f'<a href="{e(kok)}/ayarlar">Ayarlar</a>' if yonetici else ""
    durum = ('<span class="sunucu-durum" id="sunucu-durum" hidden aria-label="Sunucu durumu"></span>'
             if yonetici and acik("sunucu") else "")
    marka = f"{e(kok)}/" if acik("oturumlar") else f"{e(kok)}/sohbet"
    return f"""<header class="ust">
<a class="marka" href="{marka}">Webkonsol</a>{durum}
<input type="checkbox" class="menu-ac" id="menu-ac" aria-hidden="true" tabindex="-1">
<label class="menu-dugme" for="menu-ac" role="button" aria-label="Menü" tabindex="0"><i></i><i></i><i></i></label>
<nav>{oturumlar}<a href="{e(kok)}/sohbet">Sohbet</a>{pano}{rutin}{notlar_dugme}{ayarlar}<a href="{e(kok)}/cikis">Çıkış</a></nav>
</header>"""


NOTLAR_PANELI = """<aside class="notlar" id="notlar" aria-label="Notlar" aria-hidden="true">
  <div class="notlar-ust"><strong>Notlar</strong>
    <button class="metin-dugme" id="notlar-temizle" type="button">Temizle</button>
    <button class="metin-dugme" id="notlar-kapat" type="button">Kapat</button></div>
  <ol class="notlar-liste" id="notlar-liste"></ol>
  <form id="notlar-form"><textarea id="notlar-metin" rows="3" maxlength="4000"
    placeholder="Not yaz"></textarea><p class="ipucu">Enter gönderir · Shift+Enter yeni satır · Esc kapatır</p></form>
</aside>"""


NOTLAR_JS = r"""(function () {
  const KOK = document.body.dataset.kok;
  const panel = document.getElementById('notlar'), liste = document.getElementById('notlar-liste');
  const metin = document.getElementById('notlar-metin'), temizle = document.getElementById('notlar-temizle');
  const acDugme = document.getElementById('notlar-ac');
  if (!panel || !acDugme) return;
  let zamanlayici = null, onay = null, sonImza = '';
  const saat = iso => new Date(iso).toLocaleString('tr-TR', {timeZone: 'Europe/Istanbul', day: 'numeric',
    month: 'short', hour: '2-digit', minute: '2-digit'});
  function ciz(notlar) {
    const imza = JSON.stringify(notlar);
    if (imza === sonImza) return;
    sonImza = imza;
    const altta = liste.scrollHeight - liste.scrollTop - liste.clientHeight < 48;
    liste.replaceChildren();
    if (!notlar.length) {
      const li = document.createElement('li');
      li.className = 'notlar-bos'; li.textContent = 'Henüz not yok.';
      liste.append(li); return;
    }
    for (const n of notlar) {
      const li = document.createElement('li'), t = document.createElement('time'), p = document.createElement('p');
      t.dateTime = n.zaman; t.textContent = saat(n.zaman); p.textContent = n.metin;
      li.append(t, p); liste.append(li);
    }
    if (altta) liste.scrollTop = liste.scrollHeight;
  }
  async function istek(yol, govde) {
    const r = await fetch(KOK + yol, govde === undefined ? {cache: 'no-store'} :
      {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(govde)});
    if (r.status === 401) { location.href = KOK + '/giris'; throw new Error('giris'); }
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }
  async function yukle() { try { ciz((await istek('/notlar')).notlar); } catch (e) {} }
  function sifirla() { clearTimeout(onay); onay = null; temizle.textContent = 'Temizle'; temizle.classList.remove('uyari'); }
  function ac() {
    panel.classList.add('acik'); panel.setAttribute('aria-hidden', 'false');
    yukle().then(() => { liste.scrollTop = liste.scrollHeight; });
    metin.focus(); clearInterval(zamanlayici); zamanlayici = setInterval(yukle, 10000);
  }
  function kapat() {
    panel.classList.remove('acik'); panel.setAttribute('aria-hidden', 'true');
    clearInterval(zamanlayici); sifirla();
    const t = document.getElementById('terminal'); if (t) t.focus();
  }
  acDugme.addEventListener('click', () => panel.classList.contains('acik') ? kapat() : ac());
  document.getElementById('notlar-kapat').addEventListener('click', kapat);
  document.addEventListener('keydown', ev => {
    if (ev.key === 'Escape' && panel.classList.contains('acik')) { ev.preventDefault(); kapat(); }
  });
  document.getElementById('notlar-form').addEventListener('submit', ev => ev.preventDefault());
  metin.addEventListener('keydown', async ev => {
    if (ev.key !== 'Enter' || ev.shiftKey || ev.isComposing) return;
    ev.preventDefault();
    const deger = metin.value.trim();
    if (!deger) return;
    metin.disabled = true;
    try { ciz((await istek('/notlar', {metin: deger})).notlar); metin.value = ''; liste.scrollTop = liste.scrollHeight; }
    catch (e) {} finally { metin.disabled = false; metin.focus(); }
  });
  temizle.addEventListener('click', async () => {
    if (!onay) { temizle.textContent = 'Emin misin?'; temizle.classList.add('uyari'); onay = setTimeout(sifirla, 3000); return; }
    sifirla();
    try { ciz((await istek('/notlar/temizle', {})).notlar); } catch (e) {}
  });
})();"""


ORTAK_JS = r"""window.wk = (function () {
  const KOK = document.body.dataset.kok;
  // telefonda ☰ menü: dışarı dokununca ya da menüden bir şey seçince kapanır; klavyeyle Enter/boşluk açar
  const menu = document.getElementById('menu-ac');
  if (menu) {
    document.addEventListener('click', e => { if (menu.checked && (!e.target.closest('.ust') || e.target.closest('.ust nav'))) menu.checked = false; });
    const d = document.querySelector('.menu-dugme');
    if (d) d.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); menu.checked = !menu.checked; } });
  }
  async function post(yol, govde) {
    const r = await fetch(KOK + yol, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(govde)});
    if (r.status === 401) { location.href = KOK + '/giris'; throw new Error('Giriş gerekli'); }
    const j = await r.json().catch(() => ({}));
    if (!r.ok || j.tamam === false) throw new Error(j.hata || ('Sunucu hatası (' + r.status + ')'));
    return j;
  }
  // ikinci tıkla onay: ilk tık metni onay sorusuna çevirir, 3 sn içinde ikinci tık işlemi yapar
  function ikiTik(b, onayMetni, fn, bekliyor, hataGoster) {
    const asil = b.textContent;
    let zaman = null;
    const sifirla = () => {
      if (zaman) { clearTimeout(zaman); zaman = null; if (bekliyor) bekliyor(false); }
      b.textContent = asil; b.classList.remove('uyari');
    };
    b.addEventListener('click', async ev => {
      ev.preventDefault(); ev.stopPropagation();
      if (!zaman) {
        b.textContent = onayMetni; b.classList.add('uyari');
        if (bekliyor) bekliyor(true);
        zaman = setTimeout(sifirla, 3000);
        return;
      }
      clearTimeout(zaman); zaman = null; if (bekliyor) bekliyor(false);
      b.disabled = true;
      try { await fn(); b.disabled = false; sifirla(); }     // başarıda da eski hâline dön (düğme yeniden kullanılabilir)
      catch (err) {
        b.disabled = false; sifirla();
        if (hataGoster) hataGoster(err.message);
        else { b.textContent = err.message; b.classList.add('uyari'); setTimeout(sifirla, 3500); }
      }
    });
  }
  return {KOK, post, ikiTik};
})();"""


LISTE_JS = r"""(function () {
  const {KOK, post, ikiTik} = window.wk;
  const govde = document.getElementById('oturumlar'), sayac = document.getElementById('sayac');
  const tablo = document.getElementById('tablo'), bos = document.getElementById('bos');
  const listeHata = document.getElementById('liste-hata');
  let onayBekleyen = 0;
  function goreli(sn) {
    const f = Math.max(0, Date.now() / 1000 - sn);
    if (f < 60) return 'az önce';
    if (f < 3600) return Math.floor(f / 60) + ' dk önce';
    if (f < 86400) return Math.floor(f / 3600) + ' sa önce';
    return Math.floor(f / 86400) + ' gün önce';
  }
  const tam = sn => new Date(sn * 1000).toLocaleString('tr-TR', {timeZone: 'Europe/Istanbul', day: 'numeric',
    month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit'});
  function hucre(href, sinif, icerik, baslik) {
    const td = document.createElement('td'), a = document.createElement('a');
    a.href = href; if (baslik) a.title = baslik;
    if (sinif) td.className = sinif;
    if (typeof icerik === 'string') a.textContent = icerik; else a.append(icerik);
    td.append(a); return td;
  }
  function ciz(liste) {
    sayac.textContent = liste.length;
    tablo.hidden = !liste.length; bos.hidden = !!liste.length;
    govde.replaceChildren();
    for (const o of liste) {
      const href = KOK + '/k?ad=' + encodeURIComponent(o.hedef);
      const tr = document.createElement('tr');
      const durum = document.createElement('span'), nokta = document.createElement('span');
      durum.className = 'durum'; nokta.className = 'nokta' + (o.bagli ? ' bagli' : '');
      durum.append(nokta, o.bagli ? 'Bağlı' : 'Ayrık');
      const kapat = document.createElement('button');
      kapat.type = 'button'; kapat.className = 'metin-dugme'; kapat.textContent = 'Kapat';
      kapat.setAttribute('aria-label', o.hedef + ' oturumunu kapat');
      ikiTik(kapat, o.bagli ? 'Bağlı ekran var, yine de kapat?' : 'Emin misin? Tekrar tıkla', async () => {
        await post('/oturum/kapat', {ad: o.hedef});
        listeHata.textContent = '';
        await tazele(true);
      }, v => { onayBekleyen = Math.max(0, onayBekleyen + (v ? 1 : -1)); }, m => { listeHata.textContent = m; });
      const islem = document.createElement('td');
      islem.className = 'islem'; islem.append(kapat);
      tr.append(
        hucre(href, 'ad', o.hedef),
        hucre(href, '', durum, o.bagli ? 'Bu oturuma şu an başka bir ekran da bağlı (ör. SSH)' : 'Bu oturuma bağlı ekran yok'),
        hucre(href, 'zaman gizle-dar', o.acilis ? goreli(o.acilis) : '—', o.acilis ? tam(o.acilis) : ''),
        islem);
      govde.append(tr);
    }
  }
  async function tazele(zorla) {
    if (onayBekleyen && !zorla) return;          // onay bekleyen düğmeyi tazeleme silmesin
    try {
      const r = await fetch(KOK + '/oturumlar.json', {cache: 'no-store'});
      if (r.status === 401) { location.href = KOK + '/giris'; return; }
      if (r.ok) ciz((await r.json()).oturumlar);
    } catch (e) {}
  }
  const form = document.getElementById('yeni-form'), ac = document.getElementById('yeni-ac');
  const yeniHata = document.getElementById('yeni-hata');
  function formKapat() { form.classList.remove('acik'); form.reset(); yeniHata.textContent = ''; }
  ac.addEventListener('click', () => { if (form.classList.toggle('acik')) form.elements.ad.focus(); else formKapat(); });
  document.getElementById('yeni-vazgec').addEventListener('click', formKapat);
  form.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); formKapat(); } });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    yeniHata.textContent = '';
    const dugme = form.querySelector('button[type=submit]');
    dugme.disabled = true;
    try {
      const j = await post('/oturum/ac', {ad: form.elements.ad.value, baslangic: form.elements.baslangic.value,
        dizin: form.elements.dizin.value});
      location.href = KOK + '/k?ad=' + encodeURIComponent(j.oturum.hedef);
    } catch (err) { yeniHata.textContent = err.message; dugme.disabled = false; }
  });
  ciz(JSON.parse(document.getElementById('veri').textContent));
  setInterval(tazele, 15000);
})();"""


TERMINAL_JS = r"""(function () {
  const {KOK, post, ikiTik} = window.wk;
  const b = document.getElementById('oturum-kapat');
  if (!b) return;
  ikiTik(b, 'Emin misin? İçindeki her şey kapanır', async () => {
    await post('/oturum/kapat', {ad: document.body.dataset.oturum});
    location.href = KOK + '/';
  });
})();"""


def liste_sayfasi(kok: str, nonce: str, oturumlar: list[dict], dizinler: list[str] | None = None, *,
                  oz: dict | None = None, yonetici: bool = False) -> str:
    secenekler = "".join(f'<option value="{e(d)}">' for d in (dizinler or []))
    govde = f"""{ust_cubuk(kok, notlar=True, oz=oz, yonetici=yonetici)}
<main class="sayfa">
  <div class="sayfa-baslik"><h1>Oturumlar</h1><span class="sayac" id="sayac">{len(oturumlar)}</span>
    <span class="bosluk"></span><button class="dugme kucuk ikincil" id="yeni-ac" type="button">Yeni oturum</button></div>
  <form class="yeni-form" id="yeni-form" autocomplete="off">
    <label>Ad<input class="alan ad mono" name="ad" maxlength="64" placeholder="ör. deneme" required
      spellcheck="false" autocapitalize="none"></label>
    <label>Başlangıç<select class="alan" name="baslangic"><option value="kabuk">Kabuk</option>
      <option value="claude">Ajan</option></select></label>
    <label>Dizin<input class="alan dizin mono" name="dizin" placeholder="/root" list="dizinler" spellcheck="false"
      autocapitalize="none"></label>
    <datalist id="dizinler">{secenekler}</datalist>
    <div class="dugmeler"><button class="dugme kucuk" type="submit">Oluştur</button>
      <button class="dugme kucuk ikincil" type="button" id="yeni-vazgec">Vazgeç</button></div>
    <p class="hata" id="yeni-hata" role="alert"></p>
  </form>
  <p class="hata" id="liste-hata" role="alert"></p>
  <table class="liste" id="tablo"{' hidden' if not oturumlar else ''}>
    <thead><tr><th>Oturum</th><th>Durum</th><th class="gizle-dar">Açılış</th><th></th></tr></thead>
    <tbody id="oturumlar"></tbody>
  </table>
  <p class="bos" id="bos"{'' if not oturumlar else ' hidden'}>Açık screen oturumu yok.</p>
</main>
{NOTLAR_PANELI}
<script type="application/json" id="veri">{json_gom(oturumlar)}</script>"""
    return iskelet("Oturumlar · Webkonsol", govde, nonce, kok,
                   betikler=betik(nonce, ORTAK_JS) + betik(nonce, LISTE_JS) + betik(nonce, NOTLAR_JS))


# ---------------------------------------------------------------- terminal

# Claude Code gibi uygulamalar fare izlemeyi açınca (xterm DECSET 1000/1002/1003, SGR 1006) sürükleyerek
# metin seçilemiyor. İstenen fare modu hatırlanır ama terminalde kapalı tutulur: sürükle = seç (ttyd seçimi
# panoya kopyalar). Tekerlek (olay başına 1 adım, düğme 64/65) ve hareketsiz tek tık uygulamaya elle
# fare kodu olarak gönderilir. Arada GNU screen 4.x olduğu için kod hep X10 biçimindedir: screen ekrandan
# gelen SGR kodunu (ESC [ <) bozuyor, X10'u ise uygulamanın istediği biçime kendisi çeviriyor.
FARE_JS = r"""(function () {
  const cerceve = document.getElementById('terminal');
  const olcum = {basla: performance.now()};
  const FARE = new Set([9, 1000, 1001, 1002, 1003, 1005, 1006, 1015, 1016]);
  const IZLEME = {X10: 9, VT200: 1000, DRAG: 1002, ANY: 1003};
  function kur() {
    let w;
    try { w = cerceve.contentWindow; } catch (e) { return false; }
    const term = w && w.term;
    if (!term || !term.parser || !term.element) return false;
    if (term.__fare) return true;
    term.__fare = true;
    olcum.term = performance.now();
    const istek = {izleme: 0, sgr: false};
    try {            // bağlanmadan önce açılmış fare modu varsa devral ve kapat
      const cms = term._core && term._core.coreMouseService;
      if (cms && cms.activeProtocol && cms.activeProtocol !== 'NONE') {
        istek.izleme = IZLEME[cms.activeProtocol] || 1000;
        istek.sgr = cms.activeEncoding === 'SGR';
        cms.activeProtocol = 'NONE'; cms.activeEncoding = 'DEFAULT';
      }
    } catch (e) {}
    function isle(params, ac) {
      const liste = params.map(p => Array.isArray(p) ? p[0] : p);
      const fare = liste.filter(p => FARE.has(p));
      if (!fare.length) return false;                    // fareyle ilgisiz: xterm işlesin
      for (const p of fare) {
        if (p === 1006) istek.sgr = ac;
        else if (p === 9 || p === 1000 || p === 1002 || p === 1003) {
          if (ac) istek.izleme = p; else if (istek.izleme === p) istek.izleme = 0;
        }
      }
      const diger = liste.filter(p => !FARE.has(p));
      if (diger.length) term.write('\x1b[?' + diger.join(';') + (ac ? 'h' : 'l'));
      return true;                                       // fare modu terminale geçmez: sürükle = seç
    }
    term.parser.registerCsiHandler({prefix: '?', final: 'h'}, p => isle(p, true));
    term.parser.registerCsiHandler({prefix: '?', final: 'l'}, p => isle(p, false));
    const ekran = () => term.element.querySelector('.xterm-screen') || term.element;
    function hucre(ev) {
      const r = ekran().getBoundingClientRect();
      const x = Math.floor((ev.clientX - r.left) / (r.width / term.cols)) + 1;
      const y = Math.floor((ev.clientY - r.top) / (r.height / term.rows)) + 1;
      return [Math.min(term.cols, Math.max(1, x)), Math.min(term.rows, Math.max(1, y))];
    }
    function gonder(dugme, x, y, birak) {
      if (x > 223 || y > 223) return;                    // X10 sınırı
      const s = '\x1b[M' + String.fromCharCode(32 + (birak ? 3 : dugme), 32 + x, 32 + y);
      if (typeof term.input === 'function') term.input(s, true);
      else term._core.coreService.triggerDataEvent(s, true);
    }
    term.element.addEventListener('wheel', ev => {
      if (!istek.izleme || !ev.deltaY) return;          // uygulama fare istemiyorsa xterm kendisi kaydırır
      ev.preventDefault(); ev.stopPropagation();
      const [x, y] = hucre(ev);
      gonder(ev.deltaY < 0 ? 64 : 65, x, y, false);
    }, {capture: true, passive: false});
    let bas = null;
    term.element.addEventListener('mousedown', ev => {
      bas = (istek.izleme && ev.button === 0) ? {x: ev.clientX, y: ev.clientY, h: hucre(ev)} : null;
    }, true);
    term.element.addEventListener('mouseup', ev => {
      if (!bas || ev.button !== 0) return;
      const tasindi = Math.abs(ev.clientX - bas.x) > 3 || Math.abs(ev.clientY - bas.y) > 3;
      const [x, y] = bas.h; bas = null;
      if (tasindi || term.hasSelection()) return;        // sürükleme = seçim
      gonder(0, x, y, false); gonder(0, x, y, true);
    }, true);
    if (typeof term.onWriteParsed === 'function') {
      const ilkVeri = term.onWriteParsed(() => { ilkVeri.dispose(); olcum.veri = performance.now(); bildir(); });
    }
    try { term.focus(); } catch (e) {}
    return true;
  }
  function bildir() {
    const govde = {ad: document.body.dataset.oturum, sayfa_ms: Math.round(olcum.yuklendi - olcum.basla) || null,
      term_ms: Math.round(olcum.term - olcum.basla) || null, veri_ms: Math.round(olcum.veri - olcum.basla) || null};
    try { navigator.sendBeacon(document.body.dataset.kok + '/olcum', new Blob([JSON.stringify(govde)], {type: 'application/json'})); } catch (e) {}
  }
  let deneme = 0;
  const zaman = setInterval(() => { if (kur() || ++deneme > 600) clearInterval(zaman); }, 20);
  cerceve.addEventListener('load', () => { olcum.yuklendi = performance.now(); cerceve.focus(); kur(); });
})();"""


def terminal_sayfasi(kok: str, nonce: str, hedef: str, ad: str, *, notlar: bool = True) -> str:
    from urllib.parse import quote
    govde = f"""<header class="tbar">
<a href="{e(kok)}/">← Oturumlar</a><span class="ayrac">/</span><span class="oturum-adi">{e(ad)}</span>
<span class="bosluk"></span>
<button class="metin-dugme" id="oturum-kapat" type="button">Oturumu kapat</button>
{'<button class="metin-dugme" id="notlar-ac" type="button">Notlar</button>' if notlar else ''}
</header>
<iframe id="terminal" src="{e(kok)}/t/?arg={e(quote(hedef, safe=''))}" title="Terminal: {e(ad)}"
  allow="clipboard-read; clipboard-write"></iframe>
{NOTLAR_PANELI}"""
    sayfa = iskelet(f"{ad} · Webkonsol", govde, nonce, kok, sinif="terminal-sayfasi", koyu=True,
                    betikler=betik(nonce, ORTAK_JS) + betik(nonce, FARE_JS) + betik(nonce, TERMINAL_JS)
                    + betik(nonce, NOTLAR_JS))
    return sayfa.replace(f'data-kok="{e(kok)}"', f'data-kok="{e(kok)}" data-oturum="{e(ad)}"', 1)


# ---------------------------------------------------------------- sunucu durumu (üst çubuk, yalnız yönetici)

DURUM_JS = r"""(function () {
  const yer = document.getElementById('sunucu-durum');
  if (!yer) return;
  const KOK = document.body.dataset.kok;
  const gb = b => (b / 2 ** 30).toFixed(b >= 100 * 2 ** 30 ? 0 : 1) + ' GB';
  const sinif = y => y >= 90 ? 'yuksek' : y >= 75 ? 'orta' : '';
  function parca(ad, yuzde, baslik, dar) {
    const s = document.createElement('span');
    s.className = [sinif(yuzde), dar ? 'gizle-dar' : ''].join(' ').trim();
    s.title = baslik;
    s.append(document.createElement('i'), `${ad} %${Math.round(yuzde)}`);
    return s;
  }
  async function yenile() {
    if (document.hidden) return;
    try {
      const r = await fetch(KOK + '/sunucu/durum', {cache: 'no-store'});
      if (!r.ok) { yer.hidden = true; return; }
      const d = await r.json(), p = [];
      if (d.cpu !== null && d.cpu !== undefined) p.push(parca('CPU', d.cpu, `CPU %${d.cpu} · yük ${(d.yuk || []).join(' / ')} · ${d.cekirdek} çekirdek`, true));
      if (d.bellek) p.push(parca('RAM', d.bellek.yuzde, `Bellek ${gb(d.bellek.kullanilan)} / ${gb(d.bellek.toplam)}`, true));
      if (d.disk) p.push(parca('Disk', d.disk.yuzde, `Disk ${gb(d.disk.kullanilan)} / ${gb(d.disk.toplam)} · ${gb(d.disk.bos)} boş`));
      yer.replaceChildren(...p);
      yer.hidden = !p.length;
    } catch (e) { /* ağ kesintisi: eski değer kalsın */ }
  }
  yenile();
  setInterval(yenile, 15000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) yenile(); });
})();"""
NOTLAR_JS = NOTLAR_JS + "\n" + DURUM_JS


# ---------------------------------------------------------------- Ayarlar (yalnız yönetici)

AYARLAR_JS = r"""(function () {
  const {post} = window.wk;
  const hata = document.getElementById('ayar-hata');
  // hazır istemler: satır satır düzenlenir, "Kaydet" hepsini birden yazar
  const il = document.getElementById('istem-liste');
  if (il) {
    const durum = document.getElementById('istem-durum');
    const satir = (x = {ad: '', metin: ''}) => {
      const d = document.createElement('div'); d.className = 'istem-satir';
      const ad = Object.assign(document.createElement('input'), {className: 'alan mono', value: x.ad, placeholder: 'ad', maxLength: 32,
        spellcheck: false, autocapitalize: 'none'});
      ad.setAttribute('aria-label', 'İstem adı');
      const on = document.createElement('span'); on.className = 'istem-on'; on.textContent = '/';
      const m = Object.assign(document.createElement('textarea'), {className: 'alan', value: x.metin, rows: 2, maxLength: 8000,
        placeholder: 'Ajana gidecek metin'});
      m.setAttribute('aria-label', 'İstem metni');
      const sil = Object.assign(document.createElement('button'), {className: 'metin-dugme', type: 'button', textContent: 'Sil'});
      sil.addEventListener('click', () => { d.remove(); durum.textContent = 'Kaydedilmedi'; });
      for (const e of [ad, m]) e.addEventListener('input', () => { durum.textContent = 'Kaydedilmedi'; });
      const sol = document.createElement('div'); sol.className = 'istem-ad'; sol.append(on, ad);
      d.append(sol, m, sil); il.append(d); return ad;
    };
    for (const x of JSON.parse(document.getElementById('istem-veri').textContent)) satir(x);
    document.getElementById('istem-ekle').addEventListener('click', () => satir().focus());
    document.getElementById('istem-kaydet').addEventListener('click', async () => {
      const liste = [...il.children].map(d => ({ad: d.querySelector('input').value, metin: d.querySelector('textarea').value}));
      hata.textContent = ''; durum.textContent = '';
      try { const j = await post('/ayarlar/istemler', {istemler: liste}); il.replaceChildren(); j.istemler.forEach(x => satir(x)); durum.textContent = 'Kaydedildi'; }
      catch (e) { hata.textContent = e.message; }
    });
  }
  for (const b of document.querySelectorAll('.anahtar-dugme')) {
    b.addEventListener('click', async () => {
      const yeni = b.getAttribute('aria-checked') !== 'true';
      b.disabled = true; hata.textContent = '';
      try {
        await post('/ayarlar', {ozellikler: {[b.dataset.ad]: yeni}});
        b.setAttribute('aria-checked', String(yeni));
        setTimeout(() => location.reload(), 250);           // menü ve gösterge yeni ayarla çizilsin
      } catch (e) { hata.textContent = e.message; }
      b.disabled = false;
    });
  }
})();"""


def ayarlar_sayfasi(kok: str, nonce: str, ust: str, oz: dict, istemler: list | None = None) -> str:
    import ozellik
    satir = lambda ad, baslik, aciklama: (
        f'<li><div class="ayar-yazi"><strong id="oz-{e(ad)}">{e(baslik)}</strong><p>{e(aciklama)}</p></div>'
        f'<button class="anahtar-dugme" type="button" role="switch" aria-checked="{str(oz.get(ad, True)).lower()}" '
        f'aria-labelledby="oz-{e(ad)}" data-ad="{e(ad)}"></button></li>')
    temel = ("oturumlar", "pano", "notlar")
    ilk = "".join(satir(*x) for x in ozellik.LISTE if x[0] in temel)
    yeni = "".join(satir(*x) for x in ozellik.LISTE if x[0] not in temel)
    istem_bolumu = "" if not oz.get("istemler", True) else f"""<h2 class="ayar-bolum">Hazır istemler</h2>
  <p class="aciklama">Sohbette yazma kutusuna <code>/</code> yazınca bu liste çıkar; seçtiğin istemin metni kutuya
    gelir. Ad boşluksuz olmalı (ör. <code>log</code>, <code>deploy-kontrol</code>).</p>
  <div class="istem-liste" id="istem-liste"></div>
  <div class="dugmeler"><button class="dugme kucuk ikincil" type="button" id="istem-ekle">İstem ekle</button>
    <button class="dugme kucuk" type="button" id="istem-kaydet">Kaydet</button>
    <span class="ince-not" id="istem-durum" role="status"></span></div>
  <script type="application/json" id="istem-veri">{json_gom(istemler or [])}</script>"""
    govde = f"""{ust}
<main class="sayfa">
  <div class="sayfa-baslik"><h1>Ayarlar</h1></div>
  <p class="aciklama">Kapattığın bölüm menüden kalkar ve bütün hesaplar için kapanır. Sohbet her zaman açıktır.
    Veriler silinmez; yeniden açınca kaldığı yerden gelir.</p>
  <p class="hata" id="ayar-hata" role="alert"></p>
  <h2 class="ayar-bolum">Bölümler</h2>
  <ul class="ayar-liste">{ilk}</ul>
  <h2 class="ayar-bolum">Özellikler</h2>
  <ul class="ayar-liste">{yeni}</ul>
  {istem_bolumu}
</main>
{NOTLAR_PANELI}"""
    return iskelet("Ayarlar · Webkonsol", govde, nonce, kok,
                   betikler=betik(nonce, ORTAK_JS) + betik(nonce, AYARLAR_JS) + betik(nonce, NOTLAR_JS))


# ---------------------------------------------------------------- Rutinler (zamanlanmış işler, yalnız yönetici)

RUTIN_JS = r"""(function () {
  const {KOK, post, ikiTik} = window.wk;
  const $ = s => document.querySelector(s);
  const GUN = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'];
  const form = $('#rutin-form'), liste = $('#rutin-liste'), hata = $('#rutin-hata');
  let rutinler = [];
  function el(etiket, ozellik, ...cocuk) {
    const e = document.createElement(etiket);
    for (const [k, v] of Object.entries(ozellik || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v;
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v);
    }
    for (const c of cocuk.flat()) if (c !== null && c !== undefined && c !== false) e.append(c);
    return e;
  }
  function gunMetni(g) {
    const k = g.join(',');
    return g.length === 7 ? 'Her gün' : k === '0,1,2,3,4' ? 'Hafta içi' : k === '5,6' ? 'Hafta sonu' : g.map(i => GUN[i]).join(', ');
  }
  const tarih = iso => iso ? new Date(iso).toLocaleString('tr-TR', {timeZone: 'Europe/Istanbul', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}) : '';
  function ciz() {
    liste.replaceChildren();
    $('#rutin-bos').hidden = rutinler.length > 0;
    $('#sayac').textContent = rutinler.length;
    for (const r of rutinler) {
      const calistir = el('button', {class: 'metin-dugme', type: 'button', text: 'Şimdi çalıştır'});
      const sil = el('button', {class: 'metin-dugme', type: 'button', text: 'Sil'});
      const kart = el('article', {class: 'rutin-kart' + (r.acik ? '' : ' kapali')},
        el('div', {class: 'rutin-ust'},
          el('strong', {text: r.ad}), el('span', {class: 'rutin-zaman', text: `${gunMetni(r.gunler)} · ${r.saat}`}),
          r.sessiz ? el('span', {class: 'rutin-etiket', text: 'yalnız sorun varsa', title: "Sorun yoksa Telegram'a yazmaz"}) : null,
          el('span', {class: 'bosluk'}),
          el('button', {class: 'anahtar-dugme', type: 'button', role: 'switch', 'aria-checked': String(!!r.acik),
            'aria-label': r.acik ? 'Açık' : 'Kapalı', title: r.acik ? 'Rutini durdur' : 'Rutini aç',
            onclick: () => kaydet({...r, acik: !r.acik})}),
          el('button', {class: 'metin-dugme', type: 'button', text: 'Düzenle', onclick: () => ac(r)}), calistir, sil),
        el('p', {class: 'rutin-metin', text: r.metin}),
        el('div', {class: 'rutin-alt'}, el('span', {class: 'mono', text: r.dizin}),
          r.son_zaman ? el('span', {}, 'Son: ' + tarih(r.son_zaman) + ' ',
            r.son_sohbet ? el('a', {href: `${KOK}/sohbet#${r.son_sohbet}`, text: 'sohbeti aç'}) : null) : el('span', {text: 'Henüz çalışmadı'}),
          r.son_hata ? el('span', {class: 'uyari', text: r.son_hata}) : null));
      ikiTik(calistir, 'Başlatılsın mı?', async () => {
        const j = await post('/rutinler/calistir', {id: r.id}); rutinler = j.rutinler; ciz();
      }, null, m => { hata.textContent = m; });
      ikiTik(sil, 'Silinsin mi?', async () => { const j = await post('/rutinler/sil', {id: r.id}); rutinler = j.rutinler; ciz(); },
        null, m => { hata.textContent = m; });
      liste.append(kart);
    }
  }
  async function yukle() {
    const r = await fetch(KOK + '/rutinler/liste', {cache: 'no-store'});
    if (r.ok) { rutinler = (await r.json()).rutinler; ciz(); }
  }
  async function kaydet(r) {
    hata.textContent = '';
    try { const j = await post('/rutinler/kaydet', r); rutinler = j.rutinler; ciz(); return true; }
    catch (e) { hata.textContent = e.message; return false; }
  }
  const gunDugmeleri = [...form.querySelectorAll('.gun-sec button')];
  const gunleriYaz = g => gunDugmeleri.forEach((b, i) => b.setAttribute('aria-pressed', String(g.includes(i))));
  gunDugmeleri.forEach(b => b.addEventListener('click', () => b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true'))));
  form.querySelectorAll('[data-gunler]').forEach(b => b.addEventListener('click', () => gunleriYaz(JSON.parse(b.dataset.gunler))));
  function ac(r) {
    form.hidden = false; $('#form-hata').textContent = '';
    form.elements.id.value = r ? r.id : '';
    form.elements.ad.value = r ? r.ad : '';
    form.elements.metin.value = r ? r.metin : '';
    form.elements.saat.value = r ? r.saat : '09:00';
    form.elements.dizin.value = r ? r.dizin : '/root';
    form.elements.bildirim.value = r && r.sessiz ? 'sorun' : 'her';
    gunleriYaz(r ? r.gunler : [0, 1, 2, 3, 4, 5, 6]);
    $('#form-baslik').textContent = r ? 'Rutini düzenle' : 'Yeni rutin';
    form.elements.ad.focus();
  }
  $('#yeni-rutin').addEventListener('click', () => ac(null));
  $('#form-vazgec').addEventListener('click', () => { form.hidden = true; });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const f = form.elements, eski = rutinler.find(x => String(x.id) === f.id.value);
    const r = {ad: f.ad.value, metin: f.metin.value, saat: f.saat.value, dizin: f.dizin.value, acik: eski ? eski.acik : true,
      sessiz: f.bildirim.value === 'sorun',
      gunler: gunDugmeleri.map((b, i) => b.getAttribute('aria-pressed') === 'true' ? i : -1).filter(i => i >= 0)};
    if (f.id.value) r.id = +f.id.value;
    hata.textContent = '';
    try { const j = await post('/rutinler/kaydet', r); rutinler = j.rutinler; ciz(); form.hidden = true; }
    catch (err) { $('#form-hata').textContent = err.message; }
  });
  yukle();
  setInterval(yukle, 30000);
})();"""


def rutinler_sayfasi(kok: str, nonce: str, ust: str, dizinler: list[str]) -> str:
    secenekler = "".join(f'<option value="{e(d)}">' for d in dizinler)
    gunler = "".join(f'<button type="button" aria-pressed="true">{g}</button>'
                     for g in ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"))
    govde = f"""{ust}
<main class="sayfa">
  <div class="sayfa-baslik"><h1>Rutinler</h1><span class="sayac" id="sayac">0</span><span class="bosluk"></span>
    <button class="dugme kucuk ikincil" id="yeni-rutin" type="button">Yeni rutin</button></div>
  <p class="aciklama">Seçtiğin gün ve saatte görev ajana gider; her çalıştırma kendi sohbetini açar, sonuç
    Telegram'a da gelir. Saatler Türkiye saatidir. Sunucu kapalıyken kaçan çalıştırma sonradan yapılmaz.</p>
  <form class="rutin-form" id="rutin-form" hidden autocomplete="off">
    <strong id="form-baslik">Yeni rutin</strong>
    <input type="hidden" name="id">
    <label>Ad<input class="alan" name="ad" maxlength="80" placeholder="ör. Sabah log kontrolü" required></label>
    <label>Ajana gidecek görev<textarea class="alan" name="metin" maxlength="8000" required
      placeholder="ör. Son 24 saatin nginx hata loglarına bak, tekrar eden hata varsa nedenini ve önerini yaz."></textarea></label>
    <div class="satir">
      <label>Saat<input class="alan mono" name="saat" type="time" required value="09:00"></label>
      <label>Dizin<input class="alan mono" name="dizin" list="dizinler" value="/root" spellcheck="false" autocapitalize="none"></label>
    </div>
    <datalist id="dizinler">{secenekler}</datalist>
    <div><div class="gun-sec">{gunler}</div>
      <div class="gun-hizli ince-not" style="margin-top:8px">
        <button class="metin-dugme" type="button" data-gunler="[0,1,2,3,4,5,6]">Her gün</button>
        <button class="metin-dugme" type="button" data-gunler="[0,1,2,3,4]">Hafta içi</button>
        <button class="metin-dugme" type="button" data-gunler="[5,6]">Hafta sonu</button></div></div>
    <label>Telegram bildirimi<select class="alan" name="bildirim">
      <option value="her">Her zaman haber ver</option>
      <option value="sorun">Yalnız sorun varsa haber ver</option></select>
      <span class="ince-not">Sorun yoksa Telegram'a yazmaz; sonuç her durumda sohbette durur.</span></label>
    <div class="dugmeler"><button class="dugme kucuk" type="submit">Kaydet</button>
      <button class="dugme kucuk ikincil" type="button" id="form-vazgec">Vazgeç</button></div>
    <p class="hata" id="form-hata" role="alert"></p>
  </form>
  <p class="hata" id="rutin-hata" role="alert"></p>
  <div id="rutin-liste"></div>
  <p class="bos" id="rutin-bos" hidden>Henüz rutin yok. “Yeni rutin” ile ilkini kur.</p>
</main>
{NOTLAR_PANELI}"""
    return iskelet("Rutinler · Webkonsol", govde, nonce, kok,
                   betikler=betik(nonce, ORTAK_JS) + betik(nonce, RUTIN_JS) + betik(nonce, NOTLAR_JS))
