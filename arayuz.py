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
  --bg:#1b1b1c;--yuzey:#232325;--yuzey2:#29292b;--yuzey3:#323235;--cizgi:#2e2e31;--cizgi2:#414145;--kenar-zemin:#151516;
  --yazi:#e9e9ea;--soluk:#a6a6ab;--ince:#85858b;
  --vurgu:#e3a13a;--vurgu-acik:#e8b566;--vurgu-yazi:#1d1303;
  --dugme:#e9e9ea;--dugme-yazi:#1b1b1c;--mavi:#6f9fd8;--hata:#ec7a72;--iyi:#57ab5a;--odak:#e3a13a;
  --golge:0 8px 24px rgba(0,0,0,.35);
  --yumusak:cubic-bezier(.2,.75,.25,1);
  --kenar:0px;--ust-y:0px;
  --mono:ui-monospace,"SF Mono",SFMono-Regular,"JetBrains Mono",Menlo,Consolas,"Liberation Mono",monospace;
  --sans:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  color-scheme:dark;
}
@media (prefers-color-scheme:light){
  :root:not(.koyu){
    --bg:#fff;--yuzey:#f7f7f7;--yuzey2:#efefef;--yuzey3:#e6e6e7;--cizgi:#e5e5e6;--cizgi2:#cfcfd2;--kenar-zemin:#f5f5f5;
    --yazi:#1b1b1c;--soluk:#5c5c62;--ince:#76767c;
    --vurgu:#c27a0a;--vurgu-acik:#9a5f00;--vurgu-yazi:#1d1303;
    --dugme:#1b1b1c;--dugme-yazi:#fff;--mavi:#2f6fb8;--hata:#c4392f;--iyi:#1a7f37;--odak:#9a5f00;
    --golge:0 8px 24px rgba(0,0,0,.12);
    color-scheme:light;
  }
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--bg);color:var(--yazi);font:14px/1.5 var(--sans);-webkit-font-smoothing:antialiased;
  font-feature-settings:"cv11","ss01"}
::selection{background:color-mix(in srgb,var(--vurgu) 32%,transparent)}
*{scrollbar-width:thin;scrollbar-color:var(--cizgi2) transparent}
a{color:inherit;text-decoration:none}
button,input,textarea{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--odak);outline-offset:2px}

.ortala{min-height:100dvh;display:grid;place-items:center;padding:24px}
.kutu{width:100%;max-width:364px}
.kutu.genis{max-width:440px}
.marka{font-weight:600;letter-spacing:-.01em}
.giris-marka{display:flex;align-items:center;gap:10px}
.giris-marka .logo{width:34px;height:34px;border-radius:10px}
.giris-marka .marka-yazi{font-size:17px}
.kutu h1{font-size:24px;font-weight:650;letter-spacing:-.022em;margin:34px 0 6px}
.kutu .alan,.kutu .dugme{height:44px;border-radius:11px}
.kutu .dikey{gap:16px}
.aciklama{color:var(--soluk);margin:0 0 24px}
.dikey{display:grid;gap:14px}
.dikey label{display:grid;gap:6px;font-size:13px;color:var(--soluk)}
.alan{background:var(--yuzey);border:1px solid var(--cizgi2);border-radius:9px;height:38px;padding:0 11px;
  color:var(--yazi);font-size:14px;outline:none;width:100%;transition:border-color .12s,box-shadow .12s}
.alan:focus{border-color:var(--soluk)}
select.alan{appearance:none;-webkit-appearance:none;cursor:pointer;padding-right:32px;text-overflow:ellipsis;
  background-image:linear-gradient(45deg,transparent 50%,var(--ince) 50%),linear-gradient(-45deg,transparent 50%,var(--ince) 50%);
  background-size:5px 5px;background-position:calc(100% - 17px) 55%,calc(100% - 12px) 55%;background-repeat:no-repeat}
select.alan:hover{border-color:var(--ince)}
select.alan option{background:var(--yuzey);color:var(--yazi)}
.alan.kod{font-family:var(--mono);letter-spacing:.2em;font-size:15px}
.dugme{height:38px;border:0;border-radius:9px;background:var(--dugme);color:var(--dugme-yazi);
  font-weight:600;cursor:pointer;margin-top:4px;transition:opacity .12s}
.dugme:hover{opacity:.88}
.hata{color:var(--hata);font-size:13px;margin:0}
.ince-not{color:var(--ince);font-size:12.5px;margin:0}
.qr{display:grid;grid-template-columns:132px 1fr;gap:16px;align-items:center;padding:14px;
  border:1px solid var(--cizgi);border-radius:9px;background:var(--yuzey)}
.qr svg{width:132px;height:132px;display:block;border-radius:4px}
.qr p{margin:0 0 6px;color:var(--soluk);font-size:12.5px}
.anahtar{font-family:var(--mono);font-size:12.5px;line-height:1.75;color:var(--yazi);word-break:break-all}
.ayrim{border:0;border-top:1px solid var(--cizgi);margin:6px 0}

.ust{position:fixed;z-index:40;top:0;left:0;bottom:0;width:var(--kenar);display:flex;flex-direction:column;gap:4px;
  padding:18px 14px 16px;background:var(--kenar-zemin);
  border-right:1px solid var(--cizgi);transition:width .22s var(--yumusak),padding .22s var(--yumusak)}
body:has(> .ust){--kenar:304px;padding-left:var(--kenar)}
body:has(> .ust.dar){--kenar:68px}
body.kabuk-hazir:has(> .ust){transition:padding-left .22s var(--yumusak)}
.ust .marka{display:flex;align-items:center;gap:10px;height:40px;padding:0 8px;margin-bottom:12px;flex:none}
.logo{flex:none;position:relative;width:28px;height:28px;border-radius:7px;display:grid;place-items:center;color:#1d1303;background:#e3a13a}
.logo svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.marka-yazi{display:flex;align-items:baseline;gap:6px;min-width:0;white-space:nowrap;font-size:15px;letter-spacing:-.02em}
.marka-yazi b{font-weight:750;color:var(--vurgu);letter-spacing:-.02em}
.marka-yazi span{font-weight:600;color:var(--yazi)}
.kabuk-ara{position:relative;flex:none;display:flex;align-items:center;gap:10px;height:40px;padding:0 10px 0 12px;margin:0 0 16px;
  border:1px solid var(--cizgi);border-radius:10px;background:var(--bg);color:var(--ince);cursor:pointer;font-size:13px;
  transition:border-color .15s,color .15s,box-shadow .15s}
.kabuk-ara:hover{border-color:var(--cizgi2);color:var(--soluk)}
.kabuk-ara .etiket{flex:1;text-align:left}
.kabuk-ara svg,.ust nav svg{width:18px;height:18px;flex:none;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round}
kbd{font:500 11px/1 var(--sans);color:var(--ince);border:1px solid var(--cizgi2);border-radius:4px;padding:3px 5px}
.ust nav{display:flex;flex-direction:column;gap:3px;flex:1;min-height:0;overflow-y:auto;scrollbar-width:none;margin:0 -2px 0 -12px;padding:0 2px 0 12px}
.ust nav::-webkit-scrollbar{display:none}
.ust nav a,.ust nav .metin-dugme{position:relative;flex:none;display:flex;align-items:center;gap:13px;height:37px;padding:0 12px;border-radius:9px;
  color:var(--soluk);font-size:14px;font-weight:500;white-space:nowrap;transition:background .15s,color .15s}
.ust nav a:hover,.ust nav .metin-dugme:hover{background:var(--yuzey2);color:var(--yazi)}
.ust nav a[aria-current=page]{background:var(--yuzey3);color:var(--yazi)}
.ust nav .metin-dugme.uyari{color:var(--hata)}
.nav-baslik{font-size:12px;font-weight:500;color:var(--ince);padding:20px 12px 8px}
.kenar-ana{display:flex;gap:4px;flex:none}
@media (min-width:1081px){
  .ust:not(.dar) nav{overflow:visible}
  .ust:not(.dar) .kenar-alt > [title]:hover::after{content:attr(title);position:absolute;z-index:3;left:50%;bottom:calc(100% + 6px);
    transform:translateX(-50%);padding:4px 9px;border-radius:6px;background:var(--yuzey3);border:1px solid var(--cizgi2);color:var(--yazi);
    font-size:12.5px;line-height:1.4;white-space:nowrap;pointer-events:none}
  .ust:not(.dar) .kenar-alt > [title]:first-child:hover::after{left:0;transform:none}
}
.kenar-sohbet{flex:1 1 0;min-height:150px;margin-top:10px;overflow-y:auto;scrollbar-width:none;display:flex;flex-direction:column;gap:2px}
.kenar-alt{display:flex;justify-content:space-between;flex:none;padding-top:10px;border-top:1px solid var(--cizgi)}
@media (min-width:761px){.kenar-alt .etiket{display:none}.ust nav .kenar-alt > *{width:40px;padding:0;justify-content:center}}
.menu-ac,.menu-perde{display:none}
.menu-dugme{display:none;margin-left:auto;width:38px;height:36px;border-radius:10px;border:1px solid var(--cizgi);background:var(--yuzey);
  align-items:center;justify-content:center;flex-direction:column;gap:4px;cursor:pointer;flex:none;position:relative;z-index:80}
.menu-dugme i{display:block;width:16px;height:1.6px;border-radius:1px;background:var(--yazi);transition:transform .2s var(--yumusak),opacity .15s}
.ust.dar{transition:width .22s var(--yumusak)}
.ust.dar .etiket,.ust.dar .marka-yazi,.ust.dar .kabuk-ara .etiket,.ust.dar .kabuk-ara kbd,.ust.dar .sunucu-durum,.ust.dar .nav-baslik{display:none}
.ust.dar{width:68px;padding-inline:12px}
.ust.dar .marka{justify-content:center;padding:0}
.ust.dar nav{overflow:visible}
.ust.dar .kenar-sohbet{visibility:hidden}
.ust.dar .kenar-ana{flex-direction:column;gap:3px}
.ust.dar .kenar-alt{flex-direction:column;gap:3px}
.ust.dar nav a,.ust.dar nav .metin-dugme,.ust.dar .kabuk-ara{justify-content:center;padding:0}
.ust.dar nav a[title]:hover::after,.ust.dar nav .metin-dugme[title]:hover::after,.ust.dar .kabuk-ara:hover::after{content:attr(title);position:absolute;left:calc(100% + 12px);top:50%;
  transform:translateY(-50%);padding:5px 9px;border-radius:7px;background:var(--yuzey3);border:1px solid var(--cizgi2);color:var(--yazi);
  font-size:12.5px;white-space:nowrap;box-shadow:var(--golge);pointer-events:none}
.ust.dar #kenar-daralt svg{transform:scaleX(-1)}
@media (min-width:761px) and (max-width:1080px){
body:has(> .ust){--kenar:68px}
#kenar-daralt{display:none!important}
.ust .etiket,.ust .marka-yazi,.ust .kabuk-ara .etiket,.ust .kabuk-ara kbd,.ust .sunucu-durum,.ust .nav-baslik{display:none}
.ust{width:68px;padding-inline:12px}
.ust .marka{justify-content:center;padding:0}
.ust nav{overflow:visible}
.ust .kenar-sohbet{visibility:hidden}
.ust .kenar-ana{flex-direction:column;gap:3px}
.ust .kenar-alt{flex-direction:column;gap:3px}
.ust nav a,.ust nav .metin-dugme,.ust .kabuk-ara{justify-content:center;padding:0}
.ust nav a[title]:hover::after,.ust nav .metin-dugme[title]:hover::after,.ust .kabuk-ara:hover::after{content:attr(title);position:absolute;left:calc(100% + 12px);top:50%;
  transform:translateY(-50%);padding:5px 9px;border-radius:7px;background:var(--yuzey3);border:1px solid var(--cizgi2);color:var(--yazi);
  font-size:12.5px;white-space:nowrap;box-shadow:var(--golge);pointer-events:none}
.ust #kenar-daralt svg{transform:scaleX(-1)}
}
@media (max-width:760px){
  :root{--ust-y:52px}
  body:has(> .ust){--kenar:0px;padding-left:0}
  .ust{position:relative;width:auto;height:52px;flex-direction:row;align-items:center;gap:10px;padding:0 12px 0 14px;
    background:var(--bg);border-right:0;border-bottom:1px solid var(--cizgi)}
  .ust .marka{margin:0;padding:0;height:auto}
  .ust .marka-yazi{display:flex}
  .ust .kabuk-ara{margin:0 0 0 auto;width:38px;padding:0;justify-content:center}
  .ust .kabuk-ara .etiket,.ust .kabuk-ara kbd,.ust .sunucu-durum,#kenar-daralt{display:none!important}
  .menu-dugme{display:inline-flex;margin-left:0}
  .ust nav{position:fixed;z-index:70;top:0;right:0;bottom:0;width:min(300px,86vw);margin:0;padding:64px 12px calc(16px + env(safe-area-inset-bottom));
    overflow-y:auto;background:var(--yuzey);border-left:1px solid var(--cizgi);box-shadow:var(--golge);
    transform:translateX(102%);visibility:hidden;transition:transform .26s var(--yumusak),visibility 0s linear .26s}
  .ust nav a,.ust nav .metin-dugme{height:44px;font-size:15px}
  .ust .kenar-ana{flex-direction:column;gap:3px}
  .ust .kenar-sohbet{display:none}
  .ust .kenar-alt,.ust.dar .kenar-ana{flex-direction:column;gap:3px}
.ust.dar .kenar-alt{flex-direction:column;gap:3px;margin-top:auto}
  .menu-perde{display:block;position:fixed;inset:0;z-index:65;background:rgba(0,0,0,.5);opacity:0;pointer-events:none;transition:opacity .2s}
  .menu-ac:checked ~ nav{transform:none;visibility:visible;transition:transform .26s var(--yumusak)}
  .menu-ac:checked ~ .menu-perde{opacity:1}
  .menu-ac:checked ~ .menu-dugme i:nth-child(1){transform:translateY(5.6px) rotate(45deg)}
  .menu-ac:checked ~ .menu-dugme i:nth-child(2){opacity:0}
  .menu-ac:checked ~ .menu-dugme i:nth-child(3){transform:translateY(-5.6px) rotate(-45deg)}
  .ust.dar{width:auto;padding:0 12px 0 14px}
  .ust.dar .marka{justify-content:flex-start}
  .ust.dar .marka-yazi{display:flex}
  .ust.dar .etiket{display:inline}
  .ust.dar .nav-baslik{display:block}
  .ust.dar nav{overflow-y:auto}
  .ust.dar nav a,.ust.dar nav .metin-dugme{justify-content:flex-start;padding:0 10px}
  .ust nav a:hover::after,.ust nav .metin-dugme:hover::after,.ust .kabuk-ara:hover::after{display:none}
}
@media (max-width:760px) and (pointer:coarse){input,textarea,select{font-size:16px!important}}   /* iPhone odaklanınca yakınlaştırmasın */
.metin-dugme{background:none;border:0;padding:0;color:var(--soluk);cursor:pointer}
.metin-dugme.uyari{color:var(--hata)}
.sayfa{max-width:980px;margin:0 auto;padding:52px 40px 96px}
.sayfa-baslik{display:flex;align-items:center;gap:12px;margin-bottom:28px}
.sayfa-baslik h1{margin:0;font-size:25px;font-weight:650;letter-spacing:-.022em}
.sayac{color:var(--soluk);font-variant-numeric:tabular-nums;font-size:12px;min-width:22px;height:20px;padding:0 7px;border-radius:999px;
  background:var(--yuzey2);border:1px solid var(--cizgi);display:inline-grid;place-items:center}
.sayac:empty{display:none}
table.liste{width:100%;border-collapse:collapse}
.liste th{text-align:left;font-weight:500;font-size:12px;color:var(--ince);padding:0 12px 8px;border-bottom:1px solid var(--cizgi)}
.liste td{padding:0;border-bottom:1px solid var(--cizgi)}
.liste td a{display:block;padding:19px 12px}
.liste th:first-child,.liste td:first-child a{padding-left:16px}
.liste tbody tr:hover td{background:var(--yuzey)}
.liste tbody td:first-child{border-radius:10px 0 0 10px}.liste tbody td:last-child{border-radius:0 10px 10px 0}
.liste .ad{font-family:var(--mono);font-size:13.5px}
.liste td.islem{text-align:right;white-space:nowrap;padding:0 12px}
.liste td.islem .metin-dugme{opacity:0;transition:opacity .12s}
.liste tbody tr:hover td.islem .metin-dugme,.liste td.islem .metin-dugme:focus-visible,.liste td.islem .metin-dugme.uyari{opacity:1}
@media (hover:none){.liste td.islem .metin-dugme{opacity:1}}
.sayfa-baslik .bosluk{flex:1}
.dugme.kucuk{height:32px;padding:0 14px;margin:0;font-size:13px}
.dugme.ikincil{background:transparent;color:var(--yazi);border:1px solid var(--cizgi2)}
.dugme.ikincil:hover{background:var(--yuzey2);opacity:1}
.dugme:disabled{opacity:.5;cursor:default}
.mono{font-family:var(--mono)}
.yeni-form{display:none;flex-wrap:wrap;gap:14px;align-items:flex-end;padding:20px;border:1px solid var(--cizgi);
  border-radius:12px;background:var(--yuzey);margin:0 0 16px}
.yeni-form.acik{display:flex}
.yeni-form label{display:grid;gap:5px;font-size:12.5px;color:var(--soluk)}
.yeni-form .alan{height:38px;width:auto}
.yeni-form .dugme{height:38px}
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
  .sayfa{padding:24px 16px 48px}
  .liste .gizle-dar{display:none}
}

.terminal-sayfasi{overflow:hidden;height:100dvh;background:#151516}
.tbar{position:fixed;inset:0 0 auto 0;height:48px;display:flex;align-items:center;gap:12px;padding:0 20px;
  background:#1b1b1c;border-bottom:1px solid #2e2e31;color:var(--soluk);font-size:13px;z-index:2}
.tbar a:hover{color:var(--yazi)}
.tbar .ayrac{color:var(--ince)}
.tbar .oturum-adi{font-family:var(--mono);color:var(--yazi);font-size:12.5px}
.tbar .bosluk{flex:1}
#terminal{position:fixed;top:48px;left:0;width:100%;height:calc(100dvh - 48px - env(safe-area-inset-bottom));border:0;display:block;background:#151516}

.notlar{position:fixed;top:0;right:0;bottom:0;width:min(380px,100%);background:var(--yuzey);
  border-left:1px solid var(--cizgi);box-shadow:var(--golge);display:flex;flex-direction:column;
  z-index:50;transform:translateX(100%);visibility:hidden;transition:transform .16s ease,visibility 0s linear .16s}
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

.sunucu-durum{flex:none;display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:12px 0 14px;padding:0 12px;font-size:11.5px;font-variant-numeric:tabular-nums}
.sunucu-durum[hidden]{display:none}
.sunucu-durum span{cursor:default;display:grid;grid-template-columns:1fr auto;align-items:center;gap:4px 8px;color:var(--ince)}
.sunucu-durum b{font-weight:550;color:var(--soluk)}
.sunucu-durum i{grid-column:1/-1;position:relative;height:3px;border-radius:2px;background:var(--cizgi2);overflow:hidden}
.sunucu-durum i::after{content:"";position:absolute;inset:0 auto 0 0;width:var(--y,0%);border-radius:2px;background:var(--ince)}
.sunucu-durum .orta i::after{background:var(--vurgu)}
.sunucu-durum .yuksek i::after{background:var(--hata)}
.sunucu-durum .yuksek b{color:var(--hata)}
/* geniş ekran: bölümler ve arama üst çubukta, sol menü sohbetlere kalır */
@media (max-width:1080px){#komut-ac2{display:none!important}}
@media (min-width:1081px){
  :root{--ust-y:64px}
  body:has(> .ust){padding-top:var(--ust-y)}
  .ust.ust{padding-top:12px}
  .ust.ust .marka{margin-bottom:8px}
  .ust.ust nav{overflow:visible}
  .ust.ust .kabuk-ara{display:none}
  .ust.ust .kenar-ana{position:fixed;z-index:1;top:0;right:0;left:var(--kenar);height:var(--ust-y);display:flex;flex-direction:row;align-items:center;gap:2px;
    padding:0 18px;background:var(--bg);border-bottom:1px solid var(--cizgi);transition:left .22s var(--yumusak)}
  .ust.ust .kenar-ana > *{flex:none;height:38px;padding:0 12px;gap:8px;justify-content:center}
  .ust.ust .kenar-ana svg{width:17px;height:17px}
  .ust.ust .kenar-ana .etiket{display:inline}
  .ust.ust .kenar-ana > [title]:hover::after{display:none}
  .ust.ust .kenar-sohbet{margin-top:0}
}
@media (min-width:1321px) and (max-width:1519px){.ust.ust .kenar-ana > * svg{display:none}}
@media (min-width:1081px) and (max-width:1320px){
  .ust.ust .kenar-ana .etiket{display:none}
  .ust.ust .kenar-ana > [title]:hover::after{display:block;content:attr(title);position:absolute;z-index:3;left:50%;top:calc(100% + 6px);bottom:auto;transform:translateX(-50%);
    padding:4px 9px;border-radius:6px;background:var(--yuzey3);border:1px solid var(--cizgi2);color:var(--yazi);font-size:12.5px;line-height:1.4;white-space:nowrap;pointer-events:none}
}
.komut{width:min(620px,calc(100vw - 24px));max-height:min(560px,calc(100dvh - 120px));margin:12vh auto auto;padding:0;
  border:1px solid var(--cizgi2);border-radius:12px;background:var(--yuzey);color:var(--yazi);
  box-shadow:var(--golge);overflow:hidden;flex-direction:column}
.komut[open]{display:flex;animation:perde-gir .12s ease}
.komut::backdrop{background:rgba(0,0,0,.45);animation:perde-gir .12s ease}
@keyframes perde-gir{from{opacity:0}}
.komut-ust{display:flex;align-items:center;gap:12px;padding:0 16px;height:56px;border-bottom:1px solid var(--cizgi);flex:none}
.komut-ust svg{width:19px;height:19px;flex:none;fill:none;stroke:var(--ince);stroke-width:1.75;stroke-linecap:round}
.komut-girdi{flex:1;min-width:0;height:100%;border:0;background:none;outline:none;font-size:15.5px;color:var(--yazi)}
.komut-girdi::placeholder{color:var(--ince)}
.komut-liste{overflow-y:auto;padding:6px 8px 8px;flex:1;min-height:0}
.komut-grup{font-size:12px;font-weight:500;color:var(--ince);padding:12px 10px 6px}
.komut-oge{display:flex;align-items:center;gap:12px;width:100%;height:42px;padding:0 10px;border:0;border-radius:10px;background:none;
  color:var(--yazi);text-align:left;cursor:pointer;font-size:14px;position:relative}
.komut-oge[aria-selected=true]{background:var(--yuzey3)}
.komut-oge[aria-selected=true]::after{content:"↵";position:absolute;right:12px;color:var(--ince);font-size:12px}
.komut-ikon{width:28px;height:28px;flex:none;display:grid;place-items:center;color:var(--soluk);position:relative}
.komut-oge[aria-selected=true] .komut-ikon{color:var(--yazi)}
.komut-ikon svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round}
.komut-ikon.canli::after{content:"";position:absolute;right:-2px;top:-2px;width:8px;height:8px;border-radius:50%;background:var(--vurgu);
  border:2px solid var(--yuzey);animation:nabiz 1.1s ease-in-out infinite}
.komut-ad{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.komut-ipucu{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--ince);font-size:12.5px;padding-right:24px}
.komut-bos{padding:28px;text-align:center;color:var(--ince)}
.komut-alt{display:flex;align-items:center;gap:6px;padding:9px 14px;border-top:1px solid var(--cizgi);font-size:11.5px;color:var(--ince);flex:none}
.komut-alt .bosluk{flex:1}
.marka-kucuk{font-weight:600;color:var(--soluk)}
@keyframes nabiz{50%{opacity:.35}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}}
.proje-im{--p:#8b929c;flex:none;display:inline-grid;place-items:center;width:20px;height:20px;border-radius:6px;font-size:10px;line-height:1;font-weight:650;letter-spacing:0;
  color:var(--p);background:color-mix(in srgb,var(--p) 17%,transparent)}
[data-renk=mavi]{--p:#6f9fd8}[data-renk=yesil]{--p:#68b06c}[data-renk=mor]{--p:#a48ad6}[data-renk=turkuaz]{--p:#4fb0a8}[data-renk=gul]{--p:#d783a3}
[data-renk=lacivert]{--p:#7d8fe0}[data-renk=zeytin]{--p:#a5ab57}[data-renk=kiremit]{--p:#cf8468}[data-renk=lila]{--p:#c489cf}[data-renk=gri]{--p:#98999f}
@media (prefers-color-scheme:light){:root:not(.koyu) .proje-im{color:color-mix(in srgb,var(--p) 62%,#000)}}
.proje-liste{display:grid;gap:8px;margin:0 0 12px}
.proje-satir{display:grid;grid-template-columns:auto minmax(120px,1fr) 64px auto;gap:12px;align-items:center;padding:10px 14px;border:1px solid var(--cizgi);border-radius:10px;background:var(--yuzey)}
.proje-satir .proje-im{width:30px;height:30px;border-radius:8px;font-size:13px}
.proje-satir .simge{text-align:center;padding:0 6px}
.renk-sec{display:flex;gap:6px;flex-wrap:wrap}
.renk-sec button{width:22px;height:22px;padding:0;border:0;border-radius:50%;background:var(--p);cursor:pointer}
.renk-sec button[aria-pressed=true]{outline:2px solid var(--yazi);outline-offset:2px}
@media (max-width:760px){.proje-satir{grid-template-columns:auto minmax(0,1fr) 60px}.renk-sec{grid-column:1/-1;gap:10px}.renk-sec button{width:26px;height:26px}}
.telefon-adim{margin:0 0 20px;padding-left:22px;color:var(--soluk);line-height:1.75}
.ayar-liste{list-style:none;margin:0;padding:0;border:1px solid var(--cizgi);border-radius:14px;background:var(--yuzey)}
.ayar-liste li{display:flex;gap:20px;align-items:center;padding:18px 20px;border-top:1px solid var(--cizgi)}
.ayar-liste li:first-child{border-top:0}
.ayar-liste .ayar-yazi{flex:1;min-width:0}
.ayar-liste strong{display:block;font-weight:550}
.ayar-liste p{margin:2px 0 0;color:var(--soluk);font-size:13px}
.passkey-giris{margin-top:18px;display:flex;flex-direction:column;gap:10px}
.passkey-giris .ayrac{display:flex;align-items:center;gap:10px;color:var(--soluk);font-size:13px}
.passkey-giris .ayrac::before,.passkey-giris .ayrac::after{content:"";flex:1;border-top:1px solid var(--cizgi)}
.passkey-giris .hata:empty,#pk-hata:empty{display:none}
.ayar-liste li.bos{justify-content:center;padding:20px;color:var(--soluk)}
.pk-form{margin-top:18px;padding:22px;border:1px solid var(--cizgi);border-radius:14px;background:var(--yuzey);grid-template-columns:1fr 1fr;align-items:end}
.pk-form .dugme{justify-self:start;padding:0 18px}
.pk-form .alan{background:var(--bg)}
@media (max-width:760px){.pk-form{grid-template-columns:1fr}}
.anahtar-dugme{position:relative;flex:none;width:40px;height:23px;border-radius:999px;border:0;background:var(--cizgi2);
  cursor:pointer;transition:background .15s}
.anahtar-dugme::after{content:"";position:absolute;top:3px;left:3px;width:17px;height:17px;border-radius:50%;
  background:#fff;transition:transform .15s}
.anahtar-dugme[aria-checked="true"]{background:var(--dugme)}
.anahtar-dugme[aria-checked="true"]::after{background:var(--dugme-yazi)}
.anahtar-dugme[aria-checked="true"]::after{transform:translateX(17px)}
.anahtar-dugme:disabled{opacity:.5;cursor:default}
.ayar-bolum{font-size:15px;font-weight:600;color:var(--yazi);margin:44px 0 14px}
.ayar-sekme{display:flex;gap:4px;margin:0 0 30px;overflow-x:auto;scrollbar-width:none;border-bottom:1px solid var(--cizgi)}
.ayar-sekme::-webkit-scrollbar{display:none}
.ayar-sekme a{padding:10px 14px 12px;color:var(--soluk);white-space:nowrap;border-bottom:2px solid transparent;margin-bottom:-1px}
.ayar-sekme a:hover{color:var(--yazi)}
.ayar-sekme a[aria-current=true]{color:var(--yazi);border-bottom-color:var(--yazi)}
.ayar-sayfa[hidden]{display:none}
.ayar-sayfa > .ayar-bolum:first-child{margin-top:0}
.ayar-sayfa > .dugmeler{display:flex;gap:10px;align-items:center}

.rutin-kart{border:1px solid var(--cizgi);border-radius:14px;background:var(--yuzey);padding:20px 22px;margin:0 0 14px}
.rutin-kart.kapali{opacity:.6}
.rutin-ust{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.rutin-ust strong{font-weight:600;font-size:15px}
.rutin-zaman{font-size:12.5px;font-variant-numeric:tabular-nums;color:var(--yazi);background:var(--yuzey2);border-radius:6px;padding:2px 8px}
.rutin-ust .bosluk{flex:1}
.rutin-metin{margin:12px 0 10px;color:var(--soluk);white-space:pre-wrap;word-break:break-word;font-size:13.5px;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.rutin-alt{display:flex;gap:14px;flex-wrap:wrap;color:var(--ince);font-size:12.5px}
.rutin-alt a{color:var(--soluk);border-bottom:1px solid var(--cizgi2)}
.rutin-alt .uyari{color:var(--hata)}
.rutin-etiket{font-size:11.5px;color:var(--soluk);border:1px solid var(--cizgi2);border-radius:999px;padding:1px 8px}
.istem-liste{display:grid;gap:10px;margin:0 0 12px}
.proje-yeni .alan{max-width:280px;height:32px}
.istem-satir{display:grid;grid-template-columns:180px minmax(0,1fr) auto;gap:14px;align-items:start;padding:16px;border:1px solid var(--cizgi);border-radius:14px;background:var(--yuzey)}
.istem-ad{display:flex;align-items:center;gap:4px}
.istem-on{font-family:var(--mono);color:var(--odak);font-weight:600}
.istem-satir textarea{height:auto;min-height:38px;padding:8px 11px;resize:vertical;line-height:1.45}
.istem-satir .metin-dugme{padding-top:9px}
@media (max-width:560px){.istem-satir{grid-template-columns:minmax(0,1fr) auto}.istem-satir textarea{grid-column:1/-1;grid-row:2}}
.profil-liste{display:grid;gap:12px;margin:0 0 12px}
.profil-kart{display:grid;gap:14px;padding:20px;border:1px solid var(--cizgi);border-radius:14px;background:var(--yuzey)}
.profil-kart label{display:grid;gap:5px;font-size:12.5px;color:var(--soluk)}
.profil-kart textarea.alan{height:auto;min-height:84px;padding:8px 11px;resize:vertical;line-height:1.45}
.profil-ust{display:grid;grid-template-columns:220px minmax(0,1fr) auto;gap:10px;align-items:end}
.profil-ust .metin-dugme{padding-bottom:10px}
.profil-alt{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
@media (max-width:560px){.profil-ust{grid-template-columns:minmax(0,1fr) auto}.profil-ust label:nth-child(2){grid-column:1/-1;grid-row:2}
  .profil-alt{grid-template-columns:1fr 1fr}}
.rutin-form{display:grid;gap:16px;border:1px solid var(--cizgi);border-radius:14px;background:var(--yuzey);padding:22px;margin:0 0 18px}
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
            betikler: str = "", ek_stil: str = "") -> str:
    return f"""<!doctype html>
<html lang="tr"{' class="koyu"' if koyu else ''}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow, noarchive">
<link rel="icon" href="data:,">
<title>{e(baslik)}</title>
<style>{STIL}{ek_stil}</style>
</head>
<body class="{e(sinif)}" data-kok="{e(kok)}">
{govde}
{betikler}
</body>
</html>"""


def uygulama_basligi(kok: str) -> str:
    """Her sayfanın <head>'ine girer (giris._html): ana ekrana eklenince tam ekran uygulama gibi açılır."""
    k = e(kok)
    return f"""<link rel="manifest" href="{k}/uygulama.webmanifest">
<link rel="icon" type="image/png" href="{k}/simge-192.png">
<link rel="apple-touch-icon" href="{k}/simge-180.png">
<meta name="apple-mobile-web-app-title" content="Webkonsol">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#1b1b1c" media="(prefers-color-scheme:dark)">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme:light)">"""


def uygulama_tanimi(kok: str) -> dict:
    simge = lambda n, amac: {"src": f"{kok}/simge-{n}.png", "sizes": f"{n}x{n}", "type": "image/png", "purpose": amac}
    return {"id": f"{kok}/", "name": "Webkonsol", "short_name": "Webkonsol", "lang": "tr", "start_url": f"{kok}/sohbet",
            "scope": f"{kok}/", "display": "standalone", "background_color": "#1b1b1c", "theme_color": "#1b1b1c",
            "icons": [simge(192, "any"), simge(512, "any"), simge(512, "maskable")]}


# Yalnız bildirim: sayfa önbelleği yok, fetch'e karışmaz (telefonda sohbet içeriği saklanmasın).
SW_JS = r"""const KOK = new URL(self.registration.scope).pathname.replace(/\/$/, '');
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', ev => ev.waitUntil(self.clients.claim()));
self.addEventListener('push', ev => {
  let v = {};
  try { v = ev.data.json(); } catch (e) { /* boş bildirim: yine de bir şey göster, iOS aboneliği düşürmesin */ }
  ev.waitUntil(self.registration.showNotification(v.baslik || 'Webkonsol', {
    body: v.metin || '', tag: v.etiket || undefined, icon: KOK + '/simge-192.png', data: {yol: v.yol || '/sohbet'}}));
});
self.addEventListener('notificationclick', ev => {
  ev.notification.close();
  const yol = String((ev.notification.data || {}).yol || '/sohbet');
  const hedef = new URL(KOK + (yol.startsWith('/') ? yol : '/sohbet'), self.location.origin).href;
  ev.waitUntil((async () => {
    const acik = (await self.clients.matchAll({type: 'window', includeUncontrolled: true}))
      .find(c => new URL(c.url).pathname.startsWith(KOK + '/') && !new URL(c.url).pathname.startsWith(KOK + '/k'));
    if (acik) {
      try { await acik.focus(); if (await acik.navigate(hedef)) return; } catch (e) { /* yeni pencere */ }
    }
    await self.clients.openWindow(hedef);
  })());
});
"""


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
<p class="aciklama">Sohbetlerine ve sunucuna kaldığın yerden devam et.</p>
<form class="dikey" method="post" action="{e(kok)}/giris">
  <label>Kullanıcı adı<input class="alan" name="k" value="{e(kullanici)}" autocomplete="username"
    autocapitalize="none" spellcheck="false" required{'' if kullanici else ' autofocus'}></label>
  <label>Şifre<input class="alan" name="s" type="password" autocomplete="current-password" required></label>
  <label>Doğrulama kodu<input class="alan kod" name="kod" inputmode="numeric" pattern="[0-9 ]*" maxlength="7"
    autocomplete="one-time-code" placeholder="000000" required{' autofocus' if kullanici else ''}></label>
  {hata_html}
  <button class="dugme" type="submit">Giriş yap</button>
</form>
<div class="passkey-giris" id="passkey-giris" hidden>
  <div class="ayrac"><span>ya da</span></div>
  <button class="dugme ikincil" type="button" id="passkey-dugme">Passkey ile giriş</button>
  <p class="hata" id="passkey-hata" role="alert"></p>
</div>"""
    govde = f"""<main class="ortala"><div class="kutu">
<div class="marka giris-marka"><span class="logo">{LOGO}</span><span class="marka-yazi"><b>Webkonsol</b></span></div>
{icerik}
</div></main>"""
    return iskelet("Giriş · Webkonsol", govde, nonce, kok,
                   betikler=betik(nonce, "try { sessionStorage.clear(); } catch (e) {}")      # önceki hesabın menü önbelleği kalmasın
                   + (betik(nonce, PASSKEY_ORTAK_JS + PASSKEY_GIRIS_JS) if kurulu else ""))


def kurulum_sayfasi(kok: str, nonce: str, *, belirtec: str, anahtar: str, qr_svg: str,
                    hata: str = "", kullanici: str = "", davet: bool = False) -> str:
    baslik, eylem, dugme = ("Hesap oluştur", "kayit", "Hesabı oluştur") if davet else ("Kurulum", "kurulum", "Kurulumu tamamla")
    gruplu = " ".join(anahtar[i:i + 4] for i in range(0, len(anahtar), 4))
    hata_html = f'<p class="hata" role="alert">{e(hata)}</p>' if hata else ""
    govde = f"""<main class="ortala"><div class="kutu genis">
<div class="marka giris-marka"><span class="logo">{LOGO}</span><span class="marka-yazi"><b>Webkonsol</b></span></div>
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
                  oz: dict | None = None, yonetici: bool = False, dar: bool = False) -> str:
    bag = (f'<a href="{e(kok)}/sohbet">Sohbete dön</a>' if oturumlu else f'<a href="{e(kok)}/giris">Giriş sayfası</a>')
    govde = f"""{ust_cubuk(kok, oz=oz, yonetici=yonetici, dar=dar) if oturumlu else ''}
<main class="sayfa"><div class="mesaj"><h1>{e(baslik)}</h1><p>{e(metin)}</p>{bag}</div></main>"""
    return iskelet(f"{baslik} · Webkonsol", govde, nonce, kok)


# ---------------------------------------------------------------- oturumlu sayfalar

def cihaz_onay_sayfasi(kok: str, nonce: str, ust: str, istek: dict | None, kod: str, onaylanan: dict | None = None) -> str:
    """Masaüstü uygulamasının eşleşme kodunu onaylatan sayfa (yalnız yönetici)."""
    isletim = {"macos": "macOS", "windows": "Windows", "linux": "Linux"}
    if onaylanan:
        icerik = (f'<h1>Cihaz eklendi</h1><p><b>{e(onaylanan["ad"])}</b> eşleşti. Uygulama birkaç saniye içinde '
                  f'kendiliğinden açılır.</p><a href="{e(kok)}/sohbet">Sohbete dön</a>')
    elif not istek:
        icerik = (f'<h1>Kod geçersiz</h1><p>Kod yanlış ya da süresi dolmuş (10 dakika). Uygulamayı kapatıp açınca yeni kod '
                  f'gelir.</p><a href="{e(kok)}/sohbet">Sohbete dön</a>')
    else:
        icerik = f"""<h1>Cihazı bağla</h1>
<p><b>{e(istek["ad"])}</b> ({e(isletim.get(istek["isletim"], "bilinmeyen sistem"))}, {e(istek["ip"])}) webkonsola
  bağlanmak istiyor. Kod: <b class="mono">{e(istek["kod"])}</b></p>
<p>Onaylarsan bu cihazdaki Claude Code sohbetlerden çalıştırılabilir ve ayarlardaki senkron klasörleri (gizli olanlar
  dahil) bu cihaza kopyalanır. Kodu sen başlatmadıysan onaylama.</p>
<form method="post" action="{e(kok)}/cihaz/onay" style="max-width:380px;margin:22px auto 6px;display:grid;gap:14px;text-align:left">
  <input type="hidden" name="kod" value="{e(kod)}">
  <label style="display:grid;gap:6px">Cihaz adı <input class="alan" name="ad" maxlength="40" value="{e(istek["ad"])}"></label>
  <button class="dugme" type="submit">Bu cihazı onayla</button></form>
<p><a href="{e(kok)}/sohbet">Vazgeç</a></p>"""
    govde = f"""{ust}
<main class="sayfa"><div class="mesaj">{icerik}</div></main>"""
    return iskelet("Cihazı bağla · Webkonsol", govde, nonce, kok)


PANO_VAR = True       # Pano (proje/karar panosu): pano.py + pano_arayuz.html


# Kenar çubuğu simgeleri: 24'lük ızgara, çizgi; renk currentColor'dan gelir.
IKON = {
    "sohbet": '<path d="M20.5 11.6a8.1 8.1 0 0 1-11.8 7.2L3.5 20l1.3-4.6A8.1 8.1 0 1 1 20.5 11.6z"/><path d="M8.5 11.5h.01M12.5 11.5h.01M16.5 11.5h.01"/>',
    "pano": '<rect x="3" y="3.5" width="18" height="17" rx="3"/><path d="M8 8v8M12 8v4.5M16 8v6"/>',
    "oturumlar": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="m7.5 9.5 3 2.5-3 2.5M13 15h3.5"/>',
    "hafiza": '<path d="M5 5.5A2.5 2.5 0 0 1 7.5 3H19v14.5H7.5A2.5 2.5 0 0 0 5 20z"/><path d="M5 20a1 1 0 0 0 1 1h13v-3.5M9 7.5h6"/>',
    "rutinler": '<circle cx="12" cy="13" r="7.5"/><path d="M12 9.5V13l2.5 2M9.5 2.5h5M19 5.5l1.5 1.5"/>',
    "karsilastir": '<rect x="3" y="4" width="7.5" height="16" rx="2"/><rect x="13.5" y="4" width="7.5" height="16" rx="2"/>',
    "notlar": '<path d="M4 4.5A1.5 1.5 0 0 1 5.5 3h13A1.5 1.5 0 0 1 20 4.5V14l-7 7H5.5A1.5 1.5 0 0 1 4 19.5z"/><path d="M13 21v-5.5a1.5 1.5 0 0 1 1.5-1.5H20M8 8h8M8 11.5h4"/>',
    "ayarlar": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "guvenlik": '<path d="M12 3 5 6v5.5c0 4.3 2.9 8 7 9.5 4.1-1.5 7-5.2 7-9.5V6z"/><path d="m9 12 2.2 2.2L15.5 10"/>',
    "cikis": '<path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4"/><path d="m9.5 16.5-4.5-4.5 4.5-4.5M5 12h10.5"/>',
    "ara": '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
    "daralt": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9.5 4v16M16 10l-2 2 2 2"/>',
    "arti": '<path d="M12 5v14M5 12h14"/>',
    "kart": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 9h8M8 13h5"/>',
}
LOGO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 8 4.5 4L6 16M13 16.5h5"/></svg>'


def ikon(ad: str) -> str:
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{IKON[ad]}</svg>'


def ust_cubuk(kok: str, *, notlar: bool = False, oz: dict | None = None, yonetici: bool = False,
              dar: bool = False, liste: bool = True) -> str:
    """Sol kenar çubuğu (telefonda üst çubuk + çekmece). oz: ozellik.oku() sonucu (None: hepsi açık).
    Ayarlar, Rutinler, Hafıza ve sunucu göstergesi yalnız yöneticide. dar: masaüstünde simge şeridi."""
    acik = lambda ad: oz is None or oz.get(ad, True)
    k = e(kok)

    def bag(yol: str, ad: str, simge: str) -> str:
        return f'<a href="{k}{yol}" title="{ad}">{ikon(simge)}<span class="etiket">{ad}</span></a>'

    ana = "".join([
        bag("/sohbet", "Sohbet", "sohbet"),
        bag("/pano", "Pano", "pano") if PANO_VAR and acik("pano") else "",
        bag("/oturumlar", "Oturumlar", "oturumlar") if acik("oturumlar") else "",
        bag("/karsilastir", "Karşılaştır", "karsilastir") if yonetici and acik("karsilastir") else "",
        bag("/hafiza", "Hafıza", "hafiza") if yonetici and acik("hafiza") else "",
        bag("/rutinler", "Rutinler", "rutinler") if yonetici and acik("rutinler") else "",
    ])
    alt = "".join([
        (f'<button class="metin-dugme" id="notlar-ac" type="button" title="Notlar">{ikon("notlar")}'
         '<span class="etiket">Notlar</span></button>') if notlar and acik("notlar") else "",
        bag("/ayarlar", "Ayarlar", "ayarlar") if yonetici else "",
        bag("/guvenlik", "Güvenlik", "guvenlik"),
        bag("/cikis", "Çıkış", "cikis"),
        (f'<button class="metin-dugme" id="kenar-daralt" type="button" title="Kenar çubuğunu daralt">{ikon("daralt")}'
         '<span class="etiket">Daralt</span></button>'),
    ])
    durum = ('<span class="sunucu-durum" id="sunucu-durum" hidden aria-label="Sunucu durumu"></span>'
             if yonetici and acik("sunucu") else "")
    marka = f"{k}/sohbet"
    return f"""<header class="ust{' dar' if dar else ''}">
<a class="marka" href="{marka}" aria-label="Webkonsol"><span class="logo">{LOGO}</span><span class="marka-yazi"><b>Webkonsol</b></span></a>
<button class="kabuk-ara" id="komut-ac" type="button" title="Ara ve git (Ctrl K)">{ikon("ara")}<span class="etiket">Ara ve git</span><kbd>Ctrl K</kbd></button>
<input type="checkbox" class="menu-ac" id="menu-ac" aria-hidden="true" tabindex="-1">
<label class="menu-dugme" for="menu-ac" role="button" aria-label="Menü" tabindex="0"><i></i><i></i><i></i></label>
<span class="menu-perde" aria-hidden="true"></span>
<span hidden><span id="komut-ikon-arti">{ikon("arti")}</span><span id="komut-ikon-kart">{ikon("kart")}</span></span>
<nav aria-label="Ana menü"><div class="kenar-ana">{ana}<button class="metin-dugme" id="komut-ac2" type="button" title="Ara ve git (Ctrl K)">{ikon("ara")}<span class="etiket">Ara ve git</span></button></div><div class="kenar-sohbet" id="kenar-sohbet"></div>{durum}<div class="kenar-alt">{alt}</div></nav>
</header>{sohbet_listesi(kok, oz) if notlar and liste else ""}"""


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
    location.href = KOK + '/oturumlar';
  });
})();"""


def liste_sayfasi(kok: str, nonce: str, oturumlar: list[dict], dizinler: list[str] | None = None, *,
                  oz: dict | None = None, yonetici: bool = False, dar: bool = False) -> str:
    secenekler = "".join(f'<option value="{e(d)}">' for d in (dizinler or []))
    govde = f"""{ust_cubuk(kok, notlar=True, oz=oz, yonetici=yonetici, dar=dar)}
<main class="sayfa">
  <div class="sayfa-baslik"><h1>Oturumlar</h1><span class="sayac" id="sayac">{len(oturumlar)}</span>
    <span class="bosluk"></span><button class="dugme kucuk" id="yeni-ac" type="button">Yeni oturum</button></div>
  <p class="aciklama">Sunucuda açık screen oturumları. Birine dokununca terminali tarayıcıda açılır; sayfayı kapatsan da çalışmaya devam eder.</p>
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
<a href="{e(kok)}/oturumlar">← Oturumlar</a><span class="ayrac">/</span><span class="oturum-adi">{e(ad)}</span>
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

# ---------------------------------------------------------------- sohbet listesi: bütün sayfalarda aynı parça
# Sohbet sayfası kendi içinde (dar ekranda ayrı sütun), öteki sayfalar ust_cubuk ile basar; çizen kod tek: SOHBET_LISTE_JS.

SOHBET_LISTE_STIL = r""".sohbet-liste{border-right:1px solid var(--cizgi);display:flex;flex-direction:column;min-height:0;background:var(--kenar-zemin)}
.liste-ust{display:flex;align-items:center;gap:14px;height:72px;padding:0 16px 0 22px;flex:none}
.karsilastir-ac{font-size:13px}
.liste-ust h1{font-size:17px;font-weight:650;margin:0;letter-spacing:-.02em;flex:1}
.sohbet-liste .dugme.soh-yeni{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px 0 10px;border-radius:9px}
.soh-yeni::before{content:"+";font-size:17px;font-weight:400;line-height:1;margin-top:-2px}
.gruplama{display:flex;gap:4px;margin:0 16px 10px;font-size:13px;color:var(--ince);flex:none}
.gruplama[hidden]{display:none}
.gruplama button{height:30px;background:none;border:0;padding:0 12px;border-radius:8px;color:var(--soluk);cursor:pointer}
.gruplama button:hover{color:var(--yazi)}
.gruplama button[aria-pressed=true]{color:var(--yazi);background:var(--yuzey3)}
.soh-liste{list-style:none;margin:0;padding:4px 12px 24px;overflow-y:auto;flex:1}
.grup-bas{position:sticky;top:-4px;z-index:1;background:var(--kenar-zemin);margin:6px -12px 0;padding:0 12px}
.grup-bas button{display:flex;align-items:center;gap:7px;width:100%;background:none;border:0;padding:14px 12px 8px;cursor:pointer;
  font-size:13px;font-weight:500;color:var(--soluk);text-align:left}
.grup-bas button:hover{color:var(--yazi)}
.grup-bas .ok{width:9px;color:var(--ince);font-weight:400}
.grup-bas .grup-ad{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.grup-bas .adet{color:var(--ince);font-weight:400;font-variant-numeric:tabular-nums}
.kart-bas{padding:8px 12px 4px 24px;font-size:12.5px;color:var(--ince);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.kart-bas a:hover{color:var(--yazi)}
.soh.dal{margin-left:0}
.soh.dal2{margin-left:12px}
.soh{padding:12px;margin:2px 0;border-radius:10px;cursor:pointer;transition:background .12s}
.soh:hover{background:var(--yuzey2)}
.soh.secili{background:var(--yuzey3)}
.ara-kutu{position:relative;padding:0 16px 14px;flex:none}
.ara-kutu[hidden]{display:none}
.ara-kutu .alan{height:40px;padding-left:36px;font-size:14px;background:var(--bg);border-color:var(--cizgi)}
.ara-kutu::before{content:"";position:absolute;left:30px;top:14px;width:9px;height:9px;border:1.6px solid var(--ince);border-radius:50%;pointer-events:none}
.ara-kutu::after{content:"";position:absolute;left:39px;top:24px;width:5px;height:1.6px;background:var(--ince);transform:rotate(45deg);pointer-events:none}
.ara-kutu input::-webkit-search-cancel-button{cursor:pointer}
.ara-parca{color:var(--soluk);font-size:12.5px;margin-top:4px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;word-break:break-word}
.ara-parca .kim{color:var(--ince);margin-right:4px}
.ara-parca mark,.soh .ad mark{background:color-mix(in srgb,var(--vurgu) 35%,transparent);color:var(--yazi);border-radius:2px;padding:0 1px}
.ara-bilgi{color:var(--ince);font-size:12px;padding:4px 18px 8px}
.hesap-sekme{display:flex;gap:6px;padding:0 12px 10px;flex:none;overflow-x:auto;scrollbar-width:none}
.hesap-sekme[hidden]{display:none}
.hesap-sekme button{display:inline-flex;align-items:center;gap:7px;height:30px;padding:0 11px 0 4px;border-radius:999px;
  border:1px solid var(--cizgi);background:transparent;color:var(--soluk);cursor:pointer;font-size:13px;white-space:nowrap;flex:none}
.hesap-sekme button:hover{color:var(--yazi);border-color:var(--cizgi2)}
.hesap-sekme button[aria-pressed=true]{color:var(--yazi);border-color:color-mix(in srgb,var(--vurgu) 55%,var(--cizgi2));background:var(--yuzey3)}
.hesap-sekme .bas-harf{width:22px;height:22px;border-radius:50%;display:grid;place-items:center;font-size:11px;font-weight:600;
  color:#fff;background:var(--h,#5b6472);position:relative}
.hesap-sekme .bas-harf.calisiyor::after{content:"";position:absolute;right:-2px;bottom:-2px;width:8px;height:8px;border-radius:50%;
  background:var(--vurgu);border:2px solid var(--bg);animation:nabiz 1.1s ease-in-out infinite}
.hesap-sekme .adet{color:var(--ince);font-variant-numeric:tabular-nums;font-size:12px}
.soh .ust-satir{display:flex;align-items:center;gap:8px}
.soh .ad{font-weight:500;font-size:14px;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.soh .zaman{color:var(--ince);font-size:11.5px;font-variant-numeric:tabular-nums;white-space:nowrap}
.soh .son{color:var(--ince);font-size:13px;margin-top:4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.soh .yer{display:none;color:var(--ince);font-size:12px;margin-top:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.soh.secili .yer,.soh:has(.hesap) .yer,.soh:has(.ara-parca) .yer{display:block}
.soh .nokta.hazir{display:none}
.soh .yer .hesap{font-family:var(--sans);color:var(--soluk);border:1px solid var(--cizgi);border-radius:4px;padding:0 4px;margin-right:6px}
.nokta.calisiyor{background:var(--vurgu);animation:nabiz 1.1s ease-in-out infinite}
.nokta.hata,.nokta.kesildi{background:var(--hata)}
.nokta.hazir{background:var(--ince)}
@keyframes nabiz{50%{opacity:.35}}
.liste-bos{color:var(--soluk);padding:24px 18px;font-size:13px}
.ara-ac,.kabuk-liste{display:none}
/* geniş ekranda sol menünün içinde (ölçüsünü KABUK_JS verir) */
@media (min-width:1081px){
  .kabuk-liste{display:flex}
  .ust.dar ~ .sohbet-liste,.ust.dar ~ .sohbet-sayfa .sohbet-liste{display:none}
  .sohbet-liste{position:fixed;z-index:41;left:0;width:calc(var(--kenar) - 1px);top:var(--bolge-ust,186px);height:var(--bolge-boy,calc(100dvh - 310px));border-right:0;border-top:1px solid var(--cizgi)}
  .liste-ust{height:54px;gap:12px;padding:0 14px 0 26px}
  .liste-ust h1{font-size:13px;font-weight:500;color:var(--soluk);letter-spacing:0}
  .karsilastir-ac{display:none}
  .ara-ac{display:inline}
  .ara-kutu:not(.acik){display:none}
  .soh-liste{scrollbar-width:none;padding:0 14px 16px}
  .soh{padding:10px 12px}
  .gruplama{margin:0 14px 4px}
}
@media print{.kabuk-liste{display:none}}
"""


def sohbet_listesi(kok: str, oz: dict | None = None, *, sayfada: bool = False) -> str:
    """Sol menüdeki sohbet listesi. sayfada: Sohbet sayfasının kendi listesi (kimlikli); değilse öteki sayfaların menüsü."""
    veri = " ".join(f'data-{ad}="{int(oz is None or bool(oz.get(ad, True)))}"' for ad in ("pano", "oturumlar", "arama", "karsilastir"))
    k = lambda ad: f'data-l="{ad}"' + (f' id="{ad}"' if sayfada else "")      # kimlik yalnız bir yerde: sayfalarınkiyle çakışmasın
    return f"""<aside class="sohbet-liste{'' if sayfada else ' kabuk-liste'}" aria-label="Sohbetler" {veri}>
    <div class="liste-ust"><h1>Sohbetler</h1><a class="metin-dugme karsilastir-ac" {k("karsilastir-ac")} href="{e(kok)}/karsilastir" hidden title="Aynı soruyu iki modele sor">Karşılaştır</a><button class="metin-dugme ara-ac" {k("ara-ac")} type="button" aria-expanded="false">Ara</button><button class="dugme kucuk ikincil soh-yeni" {k("yeni-ac")} type="button">Yeni</button></div>
    <div class="ara-kutu" {k("ara-kutu")} hidden><input class="alan" {k("ara")} type="search" placeholder="Sohbetlerde ara"
      aria-label="Sohbetlerde ara" autocomplete="off" spellcheck="false" enterkeyhint="search"></div>
    <nav class="hesap-sekme" {k("hesap-sekme")} aria-label="Hesap" hidden></nav>
    <div class="gruplama" {k("gruplama")} role="group" aria-label="Grupla">
      <button type="button" data-gore="gorev">Görev</button><button type="button" data-gore="screen">Screen</button><button type="button" data-gore="tarih">Tarih</button>
    </div>
    <ul class="soh-liste" {k("sohbetler")}></ul>
    <p class="liste-bos" {k("liste-bos")} hidden></p>
  </aside>"""


SOHBET_LISTE_JS = r"""window.wkSoh = (function () {
  const KOK = document.body.dataset.kok || '';
  const DURUM = {calisiyor: 'Ajan çalışıyor', hazir: '', hata: 'Son yanıtta hata', kesildi: 'Yarıda kesildi'};
  const KART_DURUM = {karar: 'karar bekliyor', yapiliyor: 'yapılıyor', sirada: 'sırada', test: 'test', beklemede: 'beklemede', bitti: 'bitti'};
  function el(etiket, ozellik, ...cocuklar) {
    const e = document.createElement(etiket);
    for (const [k, v] of Object.entries(ozellik || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v;
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v);
    }
    for (const c of cocuklar.flat()) if (c !== null && c !== undefined && c !== false) e.append(c);
    return e;
  }
  const saat = iso => {
    if (!iso) return '';
    const t = new Date(iso), bugun = new Date();
    const ayniGun = t.toDateString() === bugun.toDateString();
    return t.toLocaleString('tr-TR', ayniGun ? {timeZone: 'Europe/Istanbul', hour: '2-digit', minute: '2-digit'}
      : {timeZone: 'Europe/Istanbul', day: 'numeric', month: 'short'});
  };

  // ------------------------------------------------ canlı süre: data-bas (sunucu saati, sn) taşıyan her öge saniyede bir yenilenir
  let saatFarki = 0;                                      // sunucu saati - tarayıcı saati
  const saatAyarla = simdi => { if (simdi) saatFarki = simdi - Date.now() / 1000; };
  function sureYaz(sn) {
    sn = Math.max(0, Math.floor(sn));
    return sn < 60 ? sn + ' sn' : sn < 3600 ? `${Math.floor(sn / 60)} dk ${sn % 60} sn` : `${Math.floor(sn / 3600)} sa ${Math.floor(sn % 3600 / 60)} dk`;
  }
  const gecen = bas => sureYaz(Date.now() / 1000 + saatFarki - bas);
  const sayacEl = (bas, sinif) => el('span', {class: sinif, 'data-bas': bas, text: gecen(bas)});
  setInterval(() => { for (const e of document.querySelectorAll('[data-bas]')) e.textContent = gecen(+e.dataset.bas); }, 1000);

  const KATLA = {'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'â': 'a', 'î': 'i', 'û': 'u'};
  const katla = t => t.replace(/İ/g, 'i').replace(/I/g, 'ı').toLowerCase().replace(/[çğıöşüâîû]/g, h => KATLA[h]);
  const projeIm = s => el('span', {class: 'proje-im', 'aria-hidden': 'true', title: s.proje_ad, 'data-renk': s.proje_renk || 'gri', text: s.proje_simge || '?'});

  // kok: .sohbet-liste; o: {sec(id, sira), yeni(), secili(), veri?(j), cizim?()}
  function kur(kok, o) {
  const $ = ad => kok.querySelector(`[data-l="${ad}"]`);
  const sakla = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };
  const oku = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const gecici = (k, v) => { try { if (v === undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k, v); } catch (e) {} return null; };
  let gore = ['gorev', 'screen', 'tarih'].includes(oku('sohbet-gore')) ? oku('sohbet-gore') : 'gorev';
  const kapali = new Set(JSON.parse(oku('sohbet-kapali') || '[]'));
  const ozellik = ad => kok.dataset[ad] === '1';
  if ((!ozellik('pano') && gore === 'gorev') || (!ozellik('oturumlar') && gore === 'screen')) gore = 'tarih';
  let liste = [], hesaplar = [], hesap = oku('sohbet-hesap') || '', uyeMi = false, aramaSonuc = null, aranan = '';
  const {sec} = o;

  // ------------------------------------------------ arama (Türkçe harf ve büyük/küçük farkı gözetmez; sunucudaki katla ile aynı)
  function vurgula(metin, q) {                           // eşleşen yer <mark> içinde (metin düğümleriyle, HTML yok)
    const i = q ? katla(metin).indexOf(katla(q)) : -1;
    if (i < 0) return [metin];
    return [metin.slice(0, i), el('mark', {text: metin.slice(i, i + q.length)}), metin.slice(i + q.length)];
  }
  function aramaCiz() {
    const ul = $('sohbetler');
    $('gruplama').hidden = true; $('liste-bos').hidden = true; hesapCiz();
    if (!aramaSonuc.length) { ul.replaceChildren(el('li', {class: 'ara-bilgi', text: `“${aranan}” için sonuç yok.`})); return; }
    ul.replaceChildren(el('li', {class: 'ara-bilgi', text: `${aramaSonuc.length} sohbette bulundu`}), ...aramaSonuc.map(s => {
      const li = sohbetEl(s, '', s.parcalar.length ? s.parcalar[0].sira : null);
      li.querySelector('.ad').replaceChildren(...vurgula(s.ad, aranan));
      const son = li.querySelector('.son');
      if (s.parcalar.length) son.replaceWith(...s.parcalar.slice(0, 2).map(p => el('div', {class: 'ara-parca'},
        el('span', {class: 'kim', text: p.rol === 'kullanici' ? 'Sen:' : 'Ajan:'}), ...vurgula(p.metin.replace(/[*`#]+/g, ''), aranan))));
      return li;
    }));
  }
  let araZaman = null, araNo = 0;
  async function ara() {
    const q = $('ara').value.trim(), no = ++araNo;
    if (q.length < 2) { aramaSonuc = null; aranan = ''; listeCiz(); return; }
    try {
      const r = await fetch(`${KOK}/sohbet/ara?q=${encodeURIComponent(q)}`, {cache: 'no-store'});
      const j = await r.json();
      if (no !== araNo) return;
      aramaSonuc = j.sonuclar || []; aranan = q; aramaCiz();
    } catch (e) {}
  }
  $('ara').addEventListener('input', () => { clearTimeout(araZaman); araZaman = setTimeout(ara, 220); });
  $('ara').addEventListener('keydown', e => { if (e.key === 'Escape') { $('ara').value = ''; ara(); } });

  // ------------------------------------------------ hesap sekmeleri (yönetici: kendi sohbetleri ve her üyeninki ayrı)
  const RENK = ['#2f81f7', '#a371f7', '#db6d28', '#3fb950', '#e5534b', '#d4a72c', '#39c5cf'];
  function hesapCiz() {
    const nav = $('hesap-sekme');
    nav.hidden = uyeMi || !hesaplar.length || aramaSonuc !== null;
    if (nav.hidden) return;
    const sekme = (kimlik, ad, renk) => {
      const ss = liste.filter(s => (s.hesap || '') === kimlik);
      return el('button', {type: 'button', 'aria-pressed': String(hesap === kimlik), onclick: () => {
        hesap = kimlik; sakla('sohbet-hesap', hesap); listeCiz(); $('sohbetler').scrollTop = 0;
      }}, el('span', {class: 'bas-harf' + (ss.some(s => s.durum === 'calisiyor') ? ' calisiyor' : ''), style: `--h:${renk}`,
        text: (ad[0] || '?').toLocaleUpperCase('tr-TR')}), ad, el('span', {class: 'adet', text: ss.length}));
    };
    nav.replaceChildren(sekme('', 'Benim', '#5b6472'), ...hesaplar.map((h, i) => sekme(h.linux, h.ad, RENK[i % RENK.length])));
  }

  function sohbetEl(s, sinif, sira) {
    const acikGorev = (s.gorevler || []).filter(k => k.durum !== 'bitti').length;
    const bag = (gore === 'gorev' ? (s.screen ? ' · ' + s.screen : '') : (s.kart ? ' · kart #' + s.kart : ''))
      + (acikGorev > 1 ? ' · ' + acikGorev + ' açık görev' : '');
    return el('li', {class: 'soh' + sinif + (s.id === o.secili() ? ' secili' : ''),
      tabindex: '0', onclick: () => sec(s.id, sira), onkeydown: e => { if (e.key === 'Enter') sec(s.id, sira); }},
      el('div', {class: 'ust-satir'}, el('span', {class: 'nokta ' + s.durum, title: DURUM[s.durum] || 'Hazır'}),
        gore === 'tarih' && s.proje ? projeIm(s) : null, el('span', {class: 'ad', text: s.ad, title: s.ad}), s.calisma_basi ? sayacEl(s.calisma_basi, 'zaman') : el('span', {class: 'zaman', text: saat(s.guncelleme)})),
      el('div', {class: 'son', text: s.son ? (s.son_rol === 'kullanici' ? 'Sen: ' : '') + s.son.replace(/[*`#]+/g, '') : 'Mesaj yok'}),
      el('div', {class: 'yer'}, s.hesap_ad && (aramaSonuc !== null || !hesaplar.length) ? el('span', {class: 'hesap', text: s.hesap_ad}) : null,
        (s.sira ? s.sira + ' mesaj sırada · ' : '') + (s.dal ? 'dal · ' : '') + (s.cihaz ? s.cihaz_ad + ': ' : '') + s.dizin + bag));
  }
  // görev: proje → kart → sohbetler; screen: oturum → sohbetler. Bağsızlar en altta.
  function grupEl(anahtar, ad, sohbetler) {
    const k = gore + ':' + anahtar, acik = !kapali.has(k);
    const bas = el('li', {class: 'grup-bas'}, el('button', {type: 'button', 'aria-expanded': String(acik), onclick: () => {
      if (kapali.has(k)) kapali.delete(k); else kapali.add(k);
      sakla('sohbet-kapali', JSON.stringify([...kapali])); listeCiz();
    }}, el('span', {class: 'ok', text: acik ? '▾' : '▸'}),
      gore === 'gorev' && sohbetler[0].proje ? projeIm(sohbetler[0]) : null, el('span', {class: 'grup-ad', text: ad}), el('span', {class: 'adet', text: sohbetler.length})));
    if (!acik) return [bas];
    if (gore !== 'gorev' || !anahtar.replace(/^[^|]*\|/, '')) return [bas, ...sohbetler.map(s => sohbetEl(s, ' dal'))];
    const kartaGore = new Map();
    for (const s of sohbetler) kartaGore.set(s.kart, [...(kartaGore.get(s.kart) || []), s]);
    return [bas, ...[...kartaGore].flatMap(([no, ss]) => [
      el('li', {class: 'kart-bas'}, el('a', {href: KOK + '/pano#' + no, title: ss[0].kart_baslik,
        text: `#${no} ${KART_DURUM[ss[0].kart_durum] || ''} · ${ss[0].kart_baslik}`})),
      ...ss.map(s => sohbetEl(s, ' dal2'))])];
  }
  function listeCiz() {
    if (o.cizim) o.cizim();
    $('ara-kutu').hidden = !ozellik('arama');
    hesapCiz();
    if (aramaSonuc !== null) { aramaCiz(); return; }
    const gorunen = uyeMi || !hesaplar.length ? liste : liste.filter(s => (s.hesap || '') === hesap);
    $('liste-bos').hidden = gorunen.length > 0;
    $('liste-bos').textContent = hesap && !gorunen.length ? 'Bu hesabın henüz sohbeti yok.'
      : 'Henüz sohbet yok. Kutuya yazıp göndermen yeter.';
    $('gruplama').hidden = !gorunen.length;
    for (const b of $('gruplama').querySelectorAll('button')) {
      b.setAttribute('aria-pressed', String(b.dataset.gore === gore));
      b.hidden = (b.dataset.gore === 'gorev' && !ozellik('pano')) || (b.dataset.gore === 'screen' && !ozellik('oturumlar'));
    }
    if (gore === 'tarih') { $('sohbetler').replaceChildren(...gorunen.map(s => sohbetEl(s, ''))); return; }
    const gruplar = new Map();
    // üyenin sohbetleri kendi grubunda (proje ve kart numaraları hesaba özel)
    for (const s of gorunen) { const a = (s.hesap ? s.hesap + '|' : '') + ((gore === 'gorev' ? s.proje : s.screen) || ''); gruplar.set(a, [...(gruplar.get(a) || []), s]); }
    const adi = (a, ss) => (ss[0].hesap_ad && !hesaplar.length ? ss[0].hesap_ad + ' · ' : '') + (!a.replace(/^[^|]*\|/, '') ? (gore === 'gorev' ? 'Görevsiz' : "Screen'siz") : gore === 'gorev' ? ss[0].proje_ad : (ss[0].screen || '') + (ss[0].screen_acik ? '' : ' (kapalı)'));
    $('sohbetler').replaceChildren(...[...gruplar].sort((x, y) => (x[0] === '') - (y[0] === '') || (x[0].includes('|')) - (y[0].includes('|'))).flatMap(([a, ss]) => grupEl(a, adi(a, ss), ss)));
  }
  $('gruplama').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    gore = b.dataset.gore; sakla('sohbet-gore', gore); listeCiz();
  });

  function uygula(j) {
    liste = j.sohbetler || []; hesaplar = j.hesaplar || []; uyeMi = !!j.uye;
    if (hesap && !hesaplar.some(h => h.linux === hesap)) hesap = '';
    if (o.veri) o.veri(j);
    $('karsilastir-ac').hidden = uyeMi || !ozellik('karsilastir');
    listeCiz();
  }
  // sayfa değişince liste boşalmasın: sekmedeki son hâl ve kaydırma yeri hemen gelir, ardından tazelenir
  let ilkMi = true;
  async function yukle() {
    if (ilkMi) {
      ilkMi = false;
      try {
        const c = JSON.parse(gecici('wk-soh') || 'null');
        if (c) { saatAyarla(Date.now() / 1000 + c.fark); uygula(c.j); $('sohbetler').scrollTop = +gecici('wk-soh-y') || 0; }
      } catch (e) {}
    }
    try {
      const r = await fetch(KOK + '/sohbet/liste', {cache: 'no-store'});
      if (r.status === 401) { sessionStorage.removeItem('wk-soh'); location.href = KOK + '/giris'; return; }
      const j = await r.json();
      saatAyarla(j.simdi);
      uygula(j);
      gecici('wk-soh', JSON.stringify({j, fark: j.simdi ? j.simdi - Date.now() / 1000 : 0}));
    } catch (e) {}
  }
  addEventListener('pagehide', () => gecici('wk-soh-y', String($('sohbetler').scrollTop)));
  $('ara-ac').addEventListener('click', () => {
    const acik = $('ara-kutu').classList.toggle('acik'); $('ara-ac').setAttribute('aria-expanded', String(acik));
    if (acik) $('ara').focus(); else { $('ara').value = ''; ara(); } });
  $('yeni-ac').addEventListener('click', () => o.yeni());
  return {yukle, ciz: listeCiz,
    hesabaGec: s => { if (s && !uyeMi && aramaSonuc === null && (s.hesap || '') !== hesap) { hesap = s.hesap || ''; sakla('sohbet-hesap', hesap); } },
    // öteki sayfadaki aramadan gelindiyse bulunan mesajın sırası (bir kez)
    aramadan: id => { const [k, sira] = (gecici('wk-soh-git') || '').split(':'); gecici('wk-soh-git', ''); return k === id && sira ? +sira : undefined; }};
  }
  return {el, saat, saatAyarla, sureYaz, gecen, sayacEl, katla, projeIm, DURUM, KART_DURUM, kur};
})();"""
STIL += SOHBET_LISTE_STIL


DURUM_JS = r"""(function () {
  const yer = document.getElementById('sunucu-durum');
  if (!yer) return;
  const KOK = document.body.dataset.kok;
  const gb = b => (b / 2 ** 30).toFixed(b >= 100 * 2 ** 30 ? 0 : 1) + ' GB';
  const sinif = y => y >= 90 ? 'yuksek' : y >= 75 ? 'orta' : '';
  function parca(ad, yuzde, baslik) {
    const s = document.createElement('span'), b = document.createElement('b'), i = document.createElement('i');
    s.className = sinif(yuzde); s.title = baslik;
    b.textContent = '%' + Math.round(yuzde);
    i.style.setProperty('--y', Math.max(2, Math.min(100, yuzde)) + '%');
    s.append(ad, b, i);
    return s;
  }
  async function yenile() {
    if (document.hidden) return;
    try {
      const r = await fetch(KOK + '/sunucu/durum', {cache: 'no-store'});
      if (!r.ok) { yer.hidden = true; return; }
      const d = await r.json();
      ciz(d);
      try { sessionStorage.setItem('wk-olcer', JSON.stringify(d)); } catch (e) {}
    } catch (e) { /* ağ kesintisi: eski değer kalsın */ }
  }
  function ciz(d) {
      const p = [];
      if (d.cpu !== null && d.cpu !== undefined) p.push(parca('CPU', d.cpu, `CPU %${d.cpu} · yük ${(d.yuk || []).join(' / ')} · ${d.cekirdek} çekirdek`));
      if (d.bellek) p.push(parca('RAM', d.bellek.yuzde, `Bellek ${gb(d.bellek.kullanilan)} / ${gb(d.bellek.toplam)}`));
      if (d.disk) p.push(parca('Disk', d.disk.yuzde, `Disk ${gb(d.disk.kullanilan)} / ${gb(d.disk.toplam)} · ${gb(d.disk.bos)} boş`));
      yer.replaceChildren(...p);
      yer.hidden = !p.length;
  }
  try { const d = JSON.parse(sessionStorage.getItem('wk-olcer') || 'null'); if (d) ciz(d); } catch (e) {}
  yenile();
  setInterval(yenile, 15000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) yenile(); });
})();"""
NOTLAR_JS = NOTLAR_JS + "\n" + DURUM_JS


# ---------------------------------------------------------------- kabuk: kenar çubuğu, çekmece, Ctrl+K paleti

KABUK_JS = r"""(function () {
  const ust = document.querySelector('header.ust');
  if (!ust) return;
  const KOK = document.body.dataset.kok || '';
  const kok = (KOK || '') + '/';
  const temiz = y => y.replace(/\/+$/, '') || '/';
  const yol = temiz(location.pathname);
  // bulunduğun sayfanın bağlantısı vurgulanır (kök bağlantı yalnız tam eşleşmede)
  let etkin = null, uzun = -1;
  for (const a of ust.querySelectorAll('nav a[href]')) {
    const h = temiz(new URL(a.href, location.href).pathname);
    const kokMu = h === temiz(kok);
    if ((yol === h || (!kokMu && yol.startsWith(h + '/'))) && h.length > uzun) { etkin = a; uzun = h.length; }
  }
  if (etkin) etkin.setAttribute('aria-current', 'page');
  requestAnimationFrame(() => document.body.classList.add('kabuk-hazir'));

  // telefonda çekmece: dışarı dokununca kapanır (alttaki öge tetiklenmez), menüden seçince kapanır
  const menu = document.getElementById('menu-ac');
  if (menu) {
    document.addEventListener('click', e => {
      if (!menu.checked) return;
      if (e.target.closest('.ust nav')) { if (e.target.closest('a,button')) menu.checked = false; return; }
      if (e.target.closest('.menu-dugme,.menu-ac')) return;
      menu.checked = false; e.preventDefault(); e.stopPropagation();
    }, true);
    const d = ust.querySelector('.menu-dugme');
    if (d) d.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); menu.checked = !menu.checked; } });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu.checked) menu.checked = false; });
  }

  // masaüstünde daraltma: tercih çerezde tutulur, sayfa sunucudan doğru genişlikte gelir
  const daralt = document.getElementById('kenar-daralt');
  function darAyarla(v) {
    ust.classList.toggle('dar', v);
    document.cookie = 'wk_kenar=' + (v ? 'dar' : 'genis') + '; Path=' + kok + '; Max-Age=31536000; SameSite=Lax; Secure';
    if (daralt) { daralt.title = v ? 'Kenar çubuğunu genişlet' : 'Kenar çubuğunu daralt';
      daralt.querySelector('.etiket').textContent = v ? 'Genişlet' : 'Daralt'; }
  }
  if (daralt) { darAyarla(ust.classList.contains('dar')); daralt.addEventListener('click', () => darAyarla(!ust.classList.contains('dar'))); }

  // ------------------------------------------------ çubuğun ortası: sohbetler
  // Sohbet sayfasında tam liste bu bölgenin üstüne oturur (ölçüsü buradan); öteki sayfalarda aynı liste (.kabuk-liste) burada çizilir.
  const bolge = document.getElementById('kenar-sohbet');
  const tamListe = document.querySelector('.sohbet-liste');
  if (bolge && tamListe) {
    const olc = () => { const r = bolge.getBoundingClientRect();
      document.body.style.setProperty('--bolge-ust', r.top + 'px'); document.body.style.setProperty('--bolge-boy', r.height + 'px'); };
    olc(); new ResizeObserver(olc).observe(bolge); addEventListener('resize', olc);
  }
  if (tamListe && tamListe.classList.contains('kabuk-liste')) {
    const git = h => { location.href = KOK + '/sohbet#' + h; };
    const menuListe = window.wkSoh.kur(tamListe, {secili: () => null, yeni: () => git('yeni'),
      sec: (id, sira) => { try { sessionStorage.setItem('wk-soh-git', sira === undefined || sira === null ? '' : id + ':' + sira); } catch (e) {} git(id); }});
    const tazele = () => { if (!document.hidden && getComputedStyle(tamListe).display !== 'none') menuListe.yukle(); };
    tazele(); setInterval(tazele, 5000);
    document.addEventListener('visibilitychange', tazele); matchMedia('(min-width:1081px)').addEventListener('change', tazele);
  }
  for (const c of ust.querySelectorAll('nav a[href$="/cikis"]')) c.addEventListener('click', () => { try { sessionStorage.clear(); } catch (e) {} });

  // ------------------------------------------------ Ctrl+K: sayfalar, eylemler, sohbetler, Pano kartları
  const acDugme = document.getElementById('komut-ac');
  let dlg = null, girdi = null, liste = null, ogeler = [], secim = 0, veri = null, veriYukleniyor = null;
  const kucuk = t => (t || '').toLocaleLowerCase('tr').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ı/g, 'i');
  function el(etiket, sinif, metin) { const e = document.createElement(etiket); if (sinif) e.className = sinif; if (metin !== undefined) e.textContent = metin; return e; }
  function svg(ad) {
    const kaynak = ust.querySelector(ad);
    return kaynak ? kaynak.cloneNode(true) : null;
  }
  function sabitler() {
    const k = [];
    for (const a of ust.querySelectorAll('nav a[href]')) {
      const ad = a.textContent.trim();
      k.push({grup: 'Sayfalar', ad, ipucu: ad === 'Çıkış' ? 'Oturumu kapat' : '', ikon: a.querySelector('svg'), git: a.href});
    }
    const sohbetVar = ust.querySelector('nav a[href$="/sohbet"]');
    if (sohbetVar) k.unshift({grup: 'Eylemler', ad: 'Yeni sohbet', ipucu: 'Ajanla yeni konuşma başlat', ikon: svg('#komut-ikon-arti svg'),
      calistir: () => { const y = document.getElementById('yeni-ac');
        if (yol === temiz(kok + 'sohbet') && y) { y.click(); }
        else location.href = kok + 'sohbet#yeni'; }});
    if (ust.querySelector('nav a[href$="/pano"]')) k.splice(1, 0, {grup: 'Eylemler', ad: 'Yeni Pano kartı', ipucu: 'Pano', ikon: svg('#komut-ikon-kart svg'),
      calistir: () => { const y = document.getElementById('yeni-kart');
        if (yol === temiz(kok + 'pano') && y) y.click(); else location.href = kok + 'pano#yeni'; }});
    const nd = document.getElementById('notlar-ac');
    if (nd && getComputedStyle(nd).display !== 'none') k.push({grup: 'Eylemler', ad: 'Notları aç', ipucu: 'Sağ panel', ikon: nd.querySelector('svg'), calistir: () => nd.click()});
    if (daralt && getComputedStyle(daralt).display !== 'none')
      k.push({grup: 'Eylemler', ad: ust.classList.contains('dar') ? 'Kenar çubuğunu genişlet' : 'Kenar çubuğunu daralt', ikon: daralt.querySelector('svg'), calistir: () => daralt.click()});
    return k;
  }
  function veriYukle() {
    if (veri || veriYukleniyor || !ust.querySelector('nav a[href$="/sohbet"]')) return veriYukleniyor;
    veriYukleniyor = fetch(kok + 'sohbet/liste', {cache: 'no-store'}).then(r => r.ok ? r.json() : null).then(j => {
      veri = j || {sohbetler: [], kartlar: []}; if (dlg && dlg.open) ciz(); }).catch(() => { veri = {sohbetler: [], kartlar: []}; });
    return veriYukleniyor;
  }
  function dinamik(sorgu) {
    if (!veri) return [];
    const k = [];
    const sohbetler = [...(veri.sohbetler || [])].sort((a, b) => (b.guncelleme || 0) - (a.guncelleme || 0));
    for (const s of sohbetler) k.push({grup: 'Sohbetler', ad: s.ad || 'Adsız sohbet', ipucu: s.dizin || '', ikon: svg('nav a[href$="/sohbet"] svg'),
      canli: s.durum === 'calisiyor', git: kok + 'sohbet#' + s.id});
    if (ust.querySelector('nav a[href$="/pano"]'))
      for (const c of (veri.kartlar || []).filter(c => c.durum !== 'bitti').sort((a, b) => b.id - a.id))
        k.push({grup: 'Pano kartları', ad: '#' + c.id + ' ' + c.baslik, ipucu: c.proje || '', ikon: svg('nav a[href$="/pano"] svg'), git: kok + 'pano#' + c.id});
    return sorgu ? k : k.slice(0, 0).concat(k.filter(x => x.grup === 'Sohbetler').slice(0, 6));
  }
  function puan(o, q) {
    if (!q) return 1;
    const ad = kucuk(o.ad), ek = kucuk(o.ipucu);
    let p = 0;
    for (const s of q.split(/\s+/).filter(Boolean)) {
      if (ad.startsWith(s)) p += 6; else if (ad.includes(' ' + s)) p += 4; else if (ad.includes(s)) p += 3; else if (ek.includes(s)) p += 1; else return 0;
    }
    return p;
  }
  function ciz() {
    const q = kucuk(girdi.value.trim());
    const sabit = sabitler(), dinamikler = dinamik(q);       // boş aramada: eylemler, son sohbetler, sayfalar
    const hepsi = sabit.filter(o => o.grup === 'Eylemler').concat(dinamikler, sabit.filter(o => o.grup !== 'Eylemler'));
    // aramada en iyi eşleşmeyi içeren grup öne çıkar; grup içinde puan sırası
    const bulunan = hepsi.map((o, i) => ({o, p: puan(o, q), i})).filter(x => x.p > 0);
    const grupEnIyi = {};
    for (const x of bulunan) grupEnIyi[x.o.grup] = Math.max(grupEnIyi[x.o.grup] || 0, x.p);
    const gruplar = ['Eylemler', 'Sohbetler', 'Sayfalar', 'Pano kartları'];
    ogeler = bulunan.sort((a, b) => q
      ? (grupEnIyi[b.o.grup] - grupEnIyi[a.o.grup]) || (gruplar.indexOf(a.o.grup) - gruplar.indexOf(b.o.grup)) || (b.p - a.p) || (a.i - b.i)
      : a.i - b.i).map(x => x.o).slice(0, 40);
    secim = Math.min(secim, Math.max(0, ogeler.length - 1));
    liste.replaceChildren();
    let son = '';
    ogeler.forEach((o, i) => {
      if (o.grup !== son) { liste.append(el('div', 'komut-grup', o.grup)); son = o.grup; }
      const b = el('button', 'komut-oge'); b.type = 'button'; b.setAttribute('role', 'option');
      b.setAttribute('aria-selected', i === secim ? 'true' : 'false');
      const ik = el('span', 'komut-ikon'); if (o.ikon) ik.append(o.ikon.cloneNode(true)); if (o.canli) ik.classList.add('canli');
      const ad = el('span', 'komut-ad', o.ad);
      b.append(ik, ad);
      if (o.ipucu) b.append(el('span', 'komut-ipucu', o.ipucu));
      b.addEventListener('click', () => calistir(o));
      b.addEventListener('mousemove', () => { if (secim !== i) { secim = i; isaretle(); } });
      liste.append(b);
    });
    if (!ogeler.length) liste.append(el('div', 'komut-bos', veri || !veriYukleniyor ? 'Sonuç yok' : 'Yükleniyor…'));
  }
  function isaretle() {
    liste.querySelectorAll('.komut-oge').forEach((b, i) => {
      b.setAttribute('aria-selected', i === secim ? 'true' : 'false');
      if (i === secim) b.scrollIntoView({block: 'nearest'});
    });
  }
  function calistir(o) {
    kapat();
    if (o.calistir) o.calistir(); else if (o.git) location.href = o.git;
  }
  function kur() {
    dlg = el('dialog', 'komut'); dlg.setAttribute('aria-label', 'Ara ve git');
    const ust2 = el('div', 'komut-ust');
    const ara = svg('#komut-ac svg');
    girdi = el('input', 'komut-girdi'); girdi.type = 'text'; girdi.placeholder = 'Sayfa, sohbet ya da kart ara…';
    girdi.setAttribute('aria-label', 'Ara'); girdi.autocomplete = 'off'; girdi.spellcheck = false;
    const esc = el('kbd', '', 'Esc');
    ust2.append(ara || '', girdi, esc);
    liste = el('div', 'komut-liste'); liste.setAttribute('role', 'listbox');
    const alt = el('div', 'komut-alt');
    alt.append(el('span', 'marka-kucuk', 'Webkonsol'), el('span', 'bosluk'), el('kbd', '', '↑↓'), ' seç ', el('kbd', '', '↵'), ' aç');
    dlg.append(ust2, liste, alt);
    document.body.append(dlg);
    girdi.addEventListener('input', () => { secim = 0; ciz(); });
    girdi.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown') { e.preventDefault(); secim = Math.min(ogeler.length - 1, secim + 1); isaretle(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); secim = Math.max(0, secim - 1); isaretle(); }
      else if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); if (ogeler[secim]) calistir(ogeler[secim]); }
    });
    dlg.addEventListener('click', e => { if (e.target === dlg) kapat(); });
    dlg.addEventListener('close', () => { girdi.value = ''; });
  }
  function ac() {
    if (!dlg) kur();
    if (menu) menu.checked = false;
    secim = 0; ciz(); dlg.showModal(); girdi.focus();
    veriYukle();
  }
  function kapat() { if (dlg && dlg.open) dlg.close(); }
  for (const d of [acDugme, document.getElementById('komut-ac2')]) if (d) d.addEventListener('click', ac);
  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && (e.key === 'k' || e.key === 'K')) {
      e.preventDefault(); if (dlg && dlg.open) kapat(); else ac();
    }
  });
  window.wkKomut = {ac, kapat};
})();"""
NOTLAR_JS = NOTLAR_JS + "\n" + KABUK_JS            # Sohbet sayfası: SOHBET_LISTE_JS'i kendisi önceden yükler
SOHBETSIZ_NOTLAR_JS = NOTLAR_JS
NOTLAR_JS = SOHBET_LISTE_JS + "\n" + NOTLAR_JS      # öteki bütün sayfalar


# ---------------------------------------------------------------- Ayarlar (yalnız yönetici)

AYARLAR_JS = r"""(function () {
  const {post} = window.wk;
  const hata = document.getElementById('ayar-hata');
  // sekmeler adres çubuğundan (#profiller); yenileyince aynı sekme
  const sekmeGoster = () => {
    const sayfalar = [...document.querySelectorAll('.ayar-sayfa')];
    const ad = sayfalar.some(x => x.dataset.sekme === location.hash.slice(1)) ? location.hash.slice(1) : 'genel';
    for (const x of sayfalar) x.hidden = x.dataset.sekme !== ad;
    for (const a of document.querySelectorAll('#ayar-sekme a')) a.setAttribute('aria-current', String(a.hash === '#' + ad));
    hata.textContent = '';
  };
  addEventListener('hashchange', sekmeGoster); sekmeGoster();
  // hazır istemler: satır satır düzenlenir, "Kaydet" hepsini birden kaydeder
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
  // ajan profilleri: her profil bir kart; "Kaydet" hepsini birden kaydeder
  const pl = document.getElementById('profil-liste');
  if (pl) {
    const sec = JSON.parse(document.getElementById('profil-secenek').textContent);
    const durum = document.getElementById('profil-durum');
    const kirli = () => { durum.textContent = 'Kaydedilmedi'; };
    const secim = (ad, liste, deger, etiket) => {
      const s = document.createElement('select'); s.className = 'alan'; s.name = ad;
      for (const [k, v] of Object.entries(liste)) s.append(new Option(v, k));
      s.value = deger || ''; s.addEventListener('change', kirli);
      const l = document.createElement('label'); l.append(etiket, s); return l;
    };
    const alan = (etiket, e) => { const l = document.createElement('label'); l.append(etiket, e); e.addEventListener('input', kirli); return l; };
    const kart = (x = {ad: '', aciklama: '', istem: '', model: '', efor: '', izin: 'tam'}) => {
      const d = document.createElement('div'); d.className = 'profil-kart';
      const ad = Object.assign(document.createElement('input'), {className: 'alan', name: 'ad', value: x.ad, maxLength: 40, placeholder: 'ör. Kod gözden geçirici'});
      const ac = Object.assign(document.createElement('input'), {className: 'alan', name: 'aciklama', value: x.aciklama, maxLength: 160, placeholder: 'Listede görünen kısa açıklama'});
      const ist = Object.assign(document.createElement('textarea'), {className: 'alan', name: 'istem', value: x.istem, maxLength: 8000, rows: 4,
        placeholder: 'Ajanın bu profildeki rolü ve kuralları. ör. Değişiklik yapma; farkı oku, hata, güvenlik açığı ve gereksiz karmaşıklık ara, bulguları önem sırasıyla yaz.'});
      const izinEt = Object.fromEntries(Object.entries(sec.izinler).map(([k, v]) => [k, v]));
      const sil = Object.assign(document.createElement('button'), {className: 'metin-dugme', type: 'button', textContent: 'Sil'});
      sil.addEventListener('click', () => { d.remove(); kirli(); });
      const ust = document.createElement('div'); ust.className = 'profil-ust'; ust.append(alan('Ad', ad), alan('Açıklama', ac), sil);
      const alt = document.createElement('div'); alt.className = 'profil-alt';
      alt.append(secim('model', sec.modeller, x.model, 'Model'), secim('efor', sec.eforlar, x.efor, 'Efor'), secim('izin', izinEt, x.izin, 'İzin'));
      d.append(ust, alan('Talimat', ist), alt); pl.append(d); return ad;
    };
    for (const x of JSON.parse(document.getElementById('profil-veri').textContent)) kart(x);
    document.getElementById('profil-ekle').addEventListener('click', () => kart().focus());
    document.getElementById('profil-kaydet').addEventListener('click', async () => {
      const deger = (d, ad) => d.querySelector(`[name=${ad}]`).value;
      const liste = [...pl.children].map(d => Object.fromEntries(['ad', 'aciklama', 'istem', 'model', 'efor', 'izin'].map(k => [k, deger(d, k)])));
      hata.textContent = ''; durum.textContent = '';
      try { const j = await post('/ayarlar/profiller', {profiller: liste}); pl.replaceChildren(); j.profiller.forEach(x => kart(x)); durum.textContent = 'Kaydedildi'; }
      catch (e) { hata.textContent = e.message; }
    });
  }
  // projeler: ad, en çok iki harflik simge ve renk; liste Pano'dan gelir, her satır kendi değişikliğini kaydeder
  const pr = document.getElementById('proje-liste');
  if (pr) {
    const {projeler, renkler} = JSON.parse(document.getElementById('proje-veri').textContent);
    const durum = document.getElementById('proje-durum');
    const satir = p => {
      const d = document.createElement('div'); d.className = 'proje-satir'; d.dataset.id = p.id;
      const im = Object.assign(document.createElement('span'), {className: 'proje-im', textContent: p.simge}); im.dataset.renk = p.renk;
      const ad = Object.assign(document.createElement('input'), {className: 'alan', value: p.ad, maxLength: 60}); ad.setAttribute('aria-label', 'Proje adı');
      const sm = Object.assign(document.createElement('input'), {className: 'alan simge', value: p.simge, maxLength: 2, title: 'En çok 2 karakter; boş bırakırsan addan üretilir'});
      sm.setAttribute('aria-label', p.ad + ' simgesi');
      const rk = document.createElement('div'); rk.className = 'renk-sec'; rk.setAttribute('role', 'group'); rk.setAttribute('aria-label', p.ad + ' rengi');
      const kaydet = async ek => {
        hata.textContent = ''; durum.textContent = '';
        try {
          const y = (await post('/pano/proje', {id: p.id, ad: ad.value, ...ek})).kart;
          Object.assign(p, y); im.textContent = sm.value = p.simge; im.dataset.renk = p.renk; ad.value = p.ad;
          for (const b of rk.children) b.setAttribute('aria-pressed', String(b.dataset.renk === p.renk));
          durum.textContent = 'Kaydedildi';
        } catch (e) { hata.textContent = e.message; ad.value = p.ad; sm.value = p.simge; }
      };
      for (const r of renkler) {
        const b = Object.assign(document.createElement('button'), {type: 'button', title: r}); b.dataset.renk = r;
        b.setAttribute('aria-label', r); b.setAttribute('aria-pressed', String(r === p.renk));
        b.addEventListener('click', () => kaydet({renk: r})); rk.append(b);
      }
      ad.addEventListener('change', () => kaydet({})); sm.addEventListener('change', () => kaydet({simge: sm.value}));
      d.append(im, ad, sm, rk); pr.append(d); return ad;
    };
    projeler.forEach(satir);
    document.getElementById('proje-yeni').addEventListener('submit', async ev => {
      ev.preventDefault(); const g = ev.target.elements.ad; hata.textContent = ''; durum.textContent = '';
      try { satir((await post('/pano/proje', {ad: g.value})).kart); g.value = ''; durum.textContent = 'Eklendi'; }
      catch (e) { hata.textContent = e.message; }
    });
  }
  // masaüstü uygulamasının bağlı olduğu bilgisayarlar
  const ml = document.getElementById('masaustu-cihazlar');
  if (ml) {
    const ISLETIM = {macos: 'macOS', windows: 'Windows', linux: 'Linux'};
    const zamanYaz = iso => iso ? new Date(iso).toLocaleString('tr-TR', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}) : 'hiç';
    const yukle = async () => {
      let liste = [];
      try { const y = await fetch(window.wk.KOK + '/cihaz/liste'); if (!y.ok) throw new Error('Liste alınamadı.'); liste = (await y.json()).cihazlar; }
      catch (e) { hata.textContent = e.message; return; }
      ml.replaceChildren(...liste.map(c => {
        const li = document.createElement('li'), y = document.createElement('div'), p = document.createElement('p');
        y.className = 'ayar-yazi';
        y.append(Object.assign(document.createElement('strong'), {textContent: c.ad}), p);
        p.textContent = [ISLETIM[c.isletim] || '', c.cevrimici ? 'şu an bağlı' : 'son görülme: ' + zamanYaz(c.son_gorulme),
          c.surum ? 'sürüm ' + c.surum : ''].filter(Boolean).join(' · ');
        const s = Object.assign(document.createElement('button'), {className: 'metin-dugme', type: 'button', textContent: 'Kaldır'});
        s.addEventListener('click', async () => {
          if (!s.dataset.emin) { s.dataset.emin = '1'; s.textContent = 'Emin misin? Tekrar tıkla'; return; }
          s.disabled = true;
          try { await post('/cihaz/sil', {id: c.id}); await yukle(); } catch (e) { hata.textContent = e.message; s.disabled = false; }
        });
        li.append(y, s); return li;
      }));
      if (!liste.length) ml.append(Object.assign(document.createElement('li'), {className: 'bos', textContent: 'Bağlı bilgisayar yok.'}));
    };
    yukle(); setInterval(() => { if (!document.hidden) yukle(); }, 15000);
  }
  // telefon: ana ekrana ekleme adımları ve bu cihazın bildirim aboneliği
  const tl = document.getElementById('telefon-cihazlar');
  if (tl) {
    const {KOK} = window.wk, $ = id => document.getElementById(id);
    const ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    const uygulama = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
    const destek = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
    const ac = $('telefon-ac'), dene = $('telefon-dene'), kapat = $('telefon-kapat'), durum = $('telefon-durum');
    const ANAHTAR = 'wk-bildirim';                     // bu cihazın sunucudaki kimliği
    const benim = () => { try { return localStorage.getItem(ANAHTAR) || ''; } catch (e) { return ''; } };
    const benimYaz = id => { try { id ? localStorage.setItem(ANAHTAR, id) : localStorage.removeItem(ANAHTAR); } catch (e) { /* özel pencere */ } };
    const cihazAdi = () => {
      const u = navigator.userAgent;
      const c = /iPhone/.test(u) ? 'iPhone' : ios ? 'iPad' : /Android/.test(u) ? 'Android' : /Windows/.test(u) ? 'Windows' : /Mac/.test(u) ? 'Mac' : 'Linux';
      const t = /Edg\//.test(u) ? 'Edge' : /Firefox\//.test(u) ? 'Firefox' : /Chrome\//.test(u) ? 'Chrome' : 'Safari';
      return uygulama ? c + ' · uygulama' : c + ' · ' + t;
    };
    let anahtar = '', abone = null;
    const zaman = sn => new Date(sn * 1000).toLocaleString('tr-TR', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'});
    const ciz = cihazlar => {
      const acik = !!abone && cihazlar.some(c => c.id === benim());
      $('telefon-ekle').hidden = uygulama;
      ac.hidden = acik || !destek || (ios && !uygulama) || Notification.permission === 'denied';
      dene.hidden = kapat.hidden = !acik;
      durum.textContent = acik ? 'Bu cihazda bildirimler açık.'
        : ios && !uygulama ? 'iPhone’da bildirim yalnız ana ekrandaki uygulamada çalışır. Önce yukarıdaki adımlarla ekle, sonra bu sayfayı oradan aç.'
        : !destek ? 'Bu tarayıcı bildirimi desteklemiyor (iPhone’da iOS 16.4 ya da üstü gerekir).'
        : Notification.permission === 'denied' ? 'Bildirim izni reddedilmiş. Telefonun Ayarlar → Bildirimler → webkonsol bölümünden aç, sonra bu sayfaya dön.'
        : 'Bu cihazda bildirimler kapalı.';
      tl.replaceChildren(...cihazlar.map(c => {
        const li = document.createElement('li'), y = document.createElement('div'), p = document.createElement('p');
        y.className = 'ayar-yazi';
        y.append(Object.assign(document.createElement('strong'), {textContent: c.cihaz + (c.id === benim() ? ' (bu cihaz)' : '')}), p);
        p.textContent = c.hata || (c.son ? 'Son bildirim: ' + zaman(c.son) : 'Eklendi: ' + zaman(c.eklendi));
        const s = Object.assign(document.createElement('button'), {className: 'metin-dugme', type: 'button', textContent: 'Kaldır'});
        s.addEventListener('click', () => calis(s, () => kaldir(c.id)));
        li.append(y, s); return li;
      }));
      if (!cihazlar.length) tl.append(Object.assign(document.createElement('li'), {className: 'bos', textContent: 'Kayıtlı cihaz yok.'}));
    };
    const calis = async (b, fn) => {
      hata.textContent = ''; b.disabled = true;
      try { await fn(); } catch (e) { hata.textContent = e.message; }
      b.disabled = false;
    };
    const kaldir = async id => {
      const j = await post('/bildirim/sil', {id});
      if (id === benim()) { if (abone) await abone.unsubscribe().catch(() => {}); abone = null; benimYaz(''); }
      ciz(j.cihazlar);
    };
    const bayt = m => Uint8Array.from(atob(m.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - m.length % 4) % 4)), c => c.charCodeAt(0));
    ac.addEventListener('click', () => calis(ac, async () => {
      if (await Notification.requestPermission() !== 'granted') { await yukle(); throw new Error('Bildirim izni verilmedi.'); }
      await navigator.serviceWorker.register(KOK + '/sw.js', {scope: KOK + '/'});
      const r = await navigator.serviceWorker.ready;
      abone = await r.pushManager.getSubscription() || await r.pushManager.subscribe({userVisibleOnly: true, applicationServerKey: bayt(anahtar)});
      const j = await post('/bildirim/abone', {abonelik: abone.toJSON(), cihaz: cihazAdi()});
      benimYaz(j.id); ciz(j.cihazlar);
    }));
    dene.addEventListener('click', () => calis(dene, async () => { ciz((await post('/bildirim/dene', {id: benim()})).cihazlar); durum.textContent = 'Deneme bildirimi gönderildi.'; }));
    kapat.addEventListener('click', () => calis(kapat, () => kaldir(benim())));
    const yukle = async () => {
      const y = await fetch(KOK + '/bildirim/durum'); if (!y.ok) throw new Error('Bildirim durumu alınamadı.');
      const j = await y.json(); anahtar = j.anahtar;
      const r = destek ? await navigator.serviceWorker.getRegistration(KOK + '/') : null;
      abone = r ? await r.pushManager.getSubscription() : null;
      ciz(j.cihazlar);
    };
    yukle().catch(e => { hata.textContent = e.message; });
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


def ayarlar_sayfasi(kok: str, nonce: str, ust: str, oz: dict, istemler: list | None = None,
                    profiller: list | None = None, projeler: list | None = None) -> str:
    import ozellik
    import pano
    import sohbet
    satir = lambda ad, baslik, aciklama: (
        f'<li><div class="ayar-yazi"><strong id="oz-{e(ad)}">{e(baslik)}</strong><p>{e(aciklama)}</p></div>'
        f'<button class="anahtar-dugme" type="button" role="switch" aria-checked="{str(oz.get(ad, True)).lower()}" '
        f'aria-labelledby="oz-{e(ad)}" data-ad="{e(ad)}"></button></li>')
    temel = ("oturumlar", "pano", "notlar", "hafiza")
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
    secenek = {"modeller": sohbet.MODELLER, "eforlar": sohbet.EFORLAR,
               "izinler": {k: v[0] for k, v in ozellik.IZINLER.items()}}
    profil_bolumu = "" if not oz.get("profiller", True) else f"""<h2 class="ayar-bolum">Ajan profilleri</h2>
  <p class="aciklama">Yeni sohbet açarken seçilir. Talimat ajanın genel kurallarına eklenir; model ve efor sohbette
    ayrıca seçilmezse profilinki kullanılır. <b>Dosya düzenlemez</b>: düzenleme araçları kapalı; <b>Salt okunur</b>:
    komut çalıştırma da kapalı, ajan yalnız okur ve arar.</p>
  <div class="profil-liste" id="profil-liste"></div>
  <div class="dugmeler"><button class="dugme kucuk ikincil" type="button" id="profil-ekle">Profil ekle</button>
    <button class="dugme kucuk" type="button" id="profil-kaydet">Kaydet</button>
    <span class="ince-not" id="profil-durum" role="status"></span></div>
  <script type="application/json" id="profil-veri">{json_gom(profiller or [])}</script>
  <script type="application/json" id="profil-secenek">{json_gom(secenek)}</script>"""
    proje_bolumu = "" if not oz.get("pano", True) else f"""<h2 class="ayar-bolum">Projeler</h2>
  <p class="aciklama">Pano'da ve sohbet listesinde projeyi ayıran renk ve harf. Yeni projeye kendiliğinden verilir;
    adı değiştirince rengi aynı kalır. Değişiklikler hemen kaydedilir.</p>
  <div class="proje-liste" id="proje-liste"></div>
  <form class="dugmeler proje-yeni" id="proje-yeni"><input class="alan" name="ad" maxlength="60" placeholder="Yeni proje adı" aria-label="Yeni proje adı" required>
    <button class="dugme kucuk" type="submit">Ekle</button>
    <span class="ince-not" id="proje-durum" role="status"></span></form>
  <script type="application/json" id="proje-veri">{json_gom({"projeler": projeler or [], "renkler": pano.RENKLER})}</script>"""
    telefon_bolumu = "" if not oz.get("bildirim", True) else """<div id="telefon-ekle"><h2 class="ayar-bolum">iPhone'a ekle</h2>
  <ol class="telefon-adim"><li>Bu sayfayı iPhone'da <b>Safari</b> ile aç.</li>
    <li><b>Paylaş</b> düğmesine, sonra <b>Ana Ekrana Ekle</b>'ye dokun. "Web uygulaması olarak aç" seçeneği çıkarsa açık kalsın.</li>
    <li>Ana ekrandaki <b>webkonsol</b> simgesinden gir, bir kez giriş yap ve bu sayfadan bildirimi aç.</li></ol></div>
  <h2 class="ayar-bolum">Bildirimler</h2>
  <p class="aciklama">Ajanın yanıtı bitince ve bir kart karar ya da deneme bekleyince gelir; o anda baktığın sohbet için gelmez.
    Çıkış yapsan da sürer, istemediğin cihazı buradan kaldır.</p>
  <p id="telefon-durum" role="status"></p>
  <div class="dugmeler"><button class="dugme kucuk" type="button" id="telefon-ac" hidden>Bildirimleri aç</button>
    <button class="dugme kucuk ikincil" type="button" id="telefon-dene" hidden>Deneme gönder</button>
    <button class="dugme kucuk ikincil" type="button" id="telefon-kapat" hidden>Kapat</button></div>
  <h2 class="ayar-bolum">Cihazlar</h2>
  <ul class="ayar-liste" id="telefon-cihazlar"></ul>"""
    bilgisayar_bolumu = """<h2 class="ayar-bolum">Masaüstü uygulaması</h2>
  <p class="aciklama">Mac ve Windows uygulaması bu webkonsolu açar ve o bilgisayardaki Claude Code'u sohbetlere bağlar:
    yeni sohbette "Nerede çalışsın" alanından bilgisayarı seçersin, ajan orada çalışır, konuşma burada da görünür.
    ayar.json'daki <code>senk</code> kökleri (varsayılan yalnız <code>~/.claude/CLAUDE.md</code>) bilgisayarda uygulamanın
    senkron klasörüne kopyalanır. Uygulama ilk açılışta bir kod gösterir; onay sayfası kendiliğinden açılır.</p>
  <h2 class="ayar-bolum">Bağlı bilgisayarlar</h2>
  <ul class="ayar-liste" id="masaustu-cihazlar"><li class="bos">Yükleniyor…</li></ul>
  <p class="aciklama">Kaldırdığın bilgisayarın bağlantısı hemen kesilir, o bilgisayardaki sohbetler durur.
    Bilgisayardaki senkron kopyası silinmez: kaybolan bir cihazsa onu ayrıca düşün.</p>"""
    bolumler = [(k, ad, icerik) for k, ad, icerik in (("telefon", "Telefon", telefon_bolumu), ("bilgisayarlar", "Bilgisayarlar", bilgisayar_bolumu), ("projeler", "Projeler", proje_bolumu),
                ("profiller", "Ajan profilleri", profil_bolumu), ("istemler", "Hazır istemler", istem_bolumu)) if icerik]
    sekmeler = "".join(f'<a href="#{k}">{ad}</a>' for k, ad in [("genel", "Genel"), *((k, ad) for k, ad, _ in bolumler)])
    sayfalar = "".join(f'<section class="ayar-sayfa" data-sekme="{k}" hidden>{icerik}</section>' for k, _, icerik in bolumler)
    govde = f"""{ust}
<main class="sayfa">
  <div class="sayfa-baslik"><h1>Ayarlar</h1></div>
  <nav class="ayar-sekme" id="ayar-sekme" aria-label="Ayar bölümleri">{sekmeler}</nav>
  <p class="hata" id="ayar-hata" role="alert"></p>
  <section class="ayar-sayfa" data-sekme="genel">
  <p class="aciklama">Kapattığın bölüm menüden kalkar ve bütün hesaplar için kapanır. Sohbet her zaman açıktır.
    Veriler silinmez; yeniden açınca kaldığı yerden gelir.</p>
  <h2 class="ayar-bolum">Bölümler</h2>
  <ul class="ayar-liste">{ilk}</ul>
  <h2 class="ayar-bolum">Özellikler</h2>
  <ul class="ayar-liste">{yeni}</ul>
  </section>
  {sayfalar}
</main>
{NOTLAR_PANELI}"""
    return iskelet("Ayarlar · Webkonsol", govde, nonce, kok,
                   betikler=betik(nonce, ORTAK_JS) + betik(nonce, AYARLAR_JS) + betik(nonce, NOTLAR_JS))


# ---------------------------------------------------------------- karar ekranı (karar bildirimi açar)

KARAR_STIL = """
.kr{max-width:560px;margin:0 auto;padding:28px 20px calc(40px + env(safe-area-inset-bottom));min-height:calc(100dvh - var(--ust-y));display:flex;flex-direction:column;justify-content:safe center}
.kr .ajan{width:124px}
.kr h1{margin:16px 0 0;font-size:23px;font-weight:650;letter-spacing:-.02em;line-height:1.3;text-align:center;text-wrap:balance;overflow-wrap:anywhere}
.kr-no{margin:8px 0 0;text-align:center;color:var(--ince);font-size:13px}
.kr-metin{margin:16px 0 0;color:var(--soluk);font-size:14.5px;line-height:1.6;white-space:pre-wrap;overflow-wrap:anywhere}
.kr-sec{display:grid;gap:10px;margin:24px 0 0}
.kr-sec button{min-height:56px;padding:13px 18px;border:1px solid var(--cizgi2);border-radius:14px;background:var(--yuzey);text-align:left;font-size:15.5px;font-weight:550;line-height:1.4;cursor:pointer;overflow-wrap:anywhere;transition:background .12s,border-color .12s}
.kr-sec button:hover{background:var(--yuzey2);border-color:var(--ince)}
.kr-sec button:active{transform:scale(.985)}
.kr-kendi{display:flex;gap:8px;margin:10px 0 0}.kr-kendi .alan{flex:1;min-width:0;height:48px;border-radius:14px}.kr-kendi .dugme{height:48px;margin:0;padding:0 20px;width:auto;flex:none;border-radius:14px}
.kr a.dugme{display:inline-flex;align-items:center;text-decoration:none}
.kr-sonuc{margin:24px 0 0;text-align:center;font-size:15px;line-height:1.6;overflow-wrap:anywhere}
.kr-sonuc .dugmeler{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin-top:18px}
.kr-cubuk{height:3px;margin:16px auto 0;max-width:260px;border-radius:2px;background:var(--yuzey3);overflow:hidden}
.kr-cubuk i{display:block;height:100%;background:var(--vurgu);transform-origin:0 50%;animation:kr-say 4s linear forwards}
@keyframes kr-say{to{transform:scaleX(0)}}
.kr [hidden]{display:none}
"""

KARAR_JS = r"""(function () {
  const {KOK} = window.wk, {hal} = window.ajan, $ = id => document.getElementById(id), ajan = $('ajan');
  const id = +$('kr').dataset.id, sohbet = $('kr').dataset.sohbet;
  hal(ajan, $('kr-sec') ? 'dusun' : 'bosta');
  if (!$('kr-sec')) return;
  const form = $('kr-form'), sonuc = $('kr-sonuc');
  let bekleyen = null, zaman = 0;
  const bag = (yol, ad, ek = '') => Object.assign(document.createElement('a'), {className: 'dugme kucuk' + ek, href: KOK + yol, textContent: ad});
  const dugme = (ad, fn) => { const b = Object.assign(document.createElement('button'), {type: 'button', className: 'dugme kucuk ikincil', textContent: ad}); b.addEventListener('click', fn); return b; };
  const goster = (metin, ...alt) => {
    const p = document.createElement('div'); p.textContent = metin; sonuc.hidden = false; form.hidden = true;
    const d = document.createElement('div'); d.className = 'dugmeler'; d.append(...alt); sonuc.replaceChildren(p, d); return p;
  };
  const geri = () => { clearTimeout(zaman); bekleyen = null; sonuc.hidden = true; form.hidden = false; hal(ajan, 'dusun'); };
  async function yolla() {
    const karar = bekleyen; if (!karar) return;
    clearTimeout(zaman); bekleyen = null;
    goster('Gönderiyorum: ' + karar);
    try {
      const y = await fetch(KOK + '/pano/karar', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id, karar, ilet: true})});
      if (y.status === 401) { location.href = KOK + '/karar?k=' + id; return; }
      const j = await y.json().catch(() => ({}));
      if (!y.ok || j.tamam === false) throw new Error(j.hata || 'Sunucu hatası (' + y.status + ')');
      hal(ajan, 'kutla'); setTimeout(() => hal(ajan, 'calis'), 1900);
      const s = (j.veri.kartlar.find(k => k.id === id) || {}).sohbet || sohbet;
      goster('Karar iletildi: “' + karar + '”. Ajan işe başladı.', ...(s ? [bag('/sohbet#' + s, 'Sohbete git')] : []), bag('/pano#' + id, 'Kartı aç', ' ikincil'));
    } catch (e) { hal(ajan, 'hata'); goster(e.message, dugme('Geri dön', () => location.reload()), bag('/pano#' + id, 'Kartı aç', ' ikincil')); }
  }
  // 4 sn vazgeçme payı; uygulamadan çıkılırsa seçim hemen gider
  function sec(karar) {
    if (bekleyen || !karar) return;
    bekleyen = karar;
    const p = goster('Seçtin: ' + karar, dugme('Vazgeç', geri));
    const c = document.createElement('div'); c.className = 'kr-cubuk'; c.append(document.createElement('i')); p.after(c);
    zaman = setTimeout(yolla, 4000);
  }
  for (const b of document.querySelectorAll('#kr-sec button')) b.addEventListener('click', () => sec(b.dataset.karar));
  $('kr-kendi').addEventListener('submit', ev => { ev.preventDefault(); sec(ev.target.elements.karar.value.trim()); });
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') yolla(); });
})();"""


def karar_sayfasi(kok: str, nonce: str, ust: str, kart: dict, sohbet: str = "") -> str:
    import ajan
    metin = "\n\n".join(x for x in (kart.get("ozet"), kart.get("aciklama")) if x)
    if kart["durum"] == "karar":
        secenekler = "".join(f'<button type="button" data-karar="{e(x)}">{e(x)}</button>' for x in kart.get("secenekler") or [])
        alt = f"""<div id="kr-form"><div class="kr-sec" id="kr-sec">{secenekler}</div>
  <form class="kr-kendi" id="kr-kendi" autocomplete="off"><input class="alan" name="karar" maxlength="1000" required
    aria-label="Kendi kararın" placeholder="{'Ya da kendi kararını yaz' if secenekler else 'Kararını yaz'}"><button class="dugme" type="submit">Gönder</button></form></div>
  <div class="kr-sonuc" id="kr-sonuc" role="status" hidden></div>"""
    else:
        verilen = f"Buna karar vermiştik: “{e(kart['karar'])}”" if kart.get("karar") else "Bu kart artık karar beklemiyor."
        alt = f"""<div class="kr-sonuc">{verilen}<div class="dugmeler"><a class="dugme kucuk" href="{e(kok)}/pano#{kart['id']}">Kartı aç</a>
  <a class="dugme kucuk ikincil" href="{e(kok)}/sohbet">Sohbete dön</a></div></div>"""
    govde = f"""{ust}
<main class="kr" id="kr" data-id="{kart['id']}" data-sohbet="{e(sohbet)}">
  {ajan.SVG}
  <h1>{e(kart['baslik'])}</h1>
  <p class="kr-no">#{kart['id']}</p>
  {f'<p class="kr-metin">{e(metin)}</p>' if metin else ''}
  {alt}
</main>
{NOTLAR_PANELI}"""
    return iskelet("Karar · Webkonsol", govde, nonce, kok, ek_stil=KARAR_STIL + ajan.STIL,
                   betikler=betik(nonce, ORTAK_JS) + betik(nonce, ajan.JS) + betik(nonce, KARAR_JS) + betik(nonce, NOTLAR_JS))


# ---------------------------------------------------------------- passkey (giriş sayfası + Güvenlik sayfası)

PASSKEY_ORTAK_JS = r"""window.wkPk = (function () {
  const KOK = document.body.dataset.kok;
  const b2a = s => { s = s.replace(/-/g, '+').replace(/_/g, '/'); s += '='.repeat((4 - s.length % 4) % 4);
    return Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer; };
  const a2b = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const destek = () => !!(window.PublicKeyCredential && navigator.credentials && window.isSecureContext);
  async function post(yol, govde) {
    const r = await fetch(KOK + yol, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(govde || {})});
    const j = await r.json().catch(() => ({}));
    if (!r.ok || j.tamam === false) throw new Error(j.hata || ('Sunucu hatası (' + r.status + ')'));
    return j;
  }
  const iptalMi = e => e && (e.name === 'NotAllowedError' || e.name === 'AbortError');
  return {b2a, a2b, destek, post, iptalMi};
})();"""

PASSKEY_GIRIS_JS = r"""(function () {
  const {b2a, a2b, destek, post, iptalMi} = window.wkPk;
  const kutu = document.getElementById('passkey-giris');
  if (!kutu || !destek()) return;
  kutu.hidden = false;
  const d = document.getElementById('passkey-dugme'), h = document.getElementById('passkey-hata');
  d.addEventListener('click', async () => {
    d.disabled = true; h.textContent = '';
    try {
      const s = (await post('/passkey/giris-secenek')).secenek;
      const c = await navigator.credentials.get({publicKey: {challenge: b2a(s.challenge), rpId: s.rpId, timeout: s.timeout,
        userVerification: s.userVerification, allowCredentials: []}});
      const r = c.response;
      const j = await post('/passkey/giris', {id: c.id, clientDataJSON: a2b(r.clientDataJSON),
        authenticatorData: a2b(r.authenticatorData), signature: a2b(r.signature)});
      location.href = j.git;
    } catch (e) {
      h.textContent = iptalMi(e) ? 'Passkey seçilmedi ya da iptal edildi.' : e.message;
      d.disabled = false;
    }
  });
})();"""

PASSKEY_YONET_JS = r"""(function () {
  const {b2a, a2b, destek, post, iptalMi} = window.wkPk;
  const {ikiTik} = window.wk;
  const liste = document.getElementById('pk-liste'), hata = document.getElementById('pk-hata');
  const tarih = t => new Date(t).toLocaleString('tr-TR', {dateStyle: 'medium', timeStyle: 'short'});
  function ciz(pkler) {
    liste.replaceChildren();
    if (!pkler.length) {
      const li = document.createElement('li'); li.className = 'bos'; li.textContent = 'Henüz passkey yok.'; liste.append(li); return;
    }
    for (const p of pkler) {
      const li = document.createElement('li');
      const y = document.createElement('div'); y.className = 'ayar-yazi';
      const ad = document.createElement('strong'); ad.textContent = p.ad;
      const alt = document.createElement('p'); alt.textContent = 'Eklendi ' + tarih(p.olusturma) + ' · ' + (p.son_kullanim ? 'Son giriş ' + tarih(p.son_kullanim) : 'Henüz girişte kullanılmadı');
      y.append(ad, alt);
      const sil = Object.assign(document.createElement('button'), {className: 'metin-dugme', type: 'button', textContent: 'Sil'});
      ikiTik(sil, 'Emin misin?', async () => { ciz((await post('/passkey/sil', {id: p.id})).passkeyler); }, null,
        m => { hata.textContent = m; });
      li.append(y, sil); liste.append(li);
    }
  }
  ciz(JSON.parse(document.getElementById('pk-veri').textContent));
  const form = document.getElementById('pk-form');
  if (!destek()) { form.hidden = true; document.getElementById('pk-destek').hidden = false; return; }
  form.addEventListener('submit', async ev => {
    ev.preventDefault(); hata.textContent = '';
    const b = form.querySelector('button'); b.disabled = true;
    try {
      const s = (await post('/passkey/kayit-secenek', {kod: form.kod.value})).secenek;
      form.kod.value = '';
      const c = await navigator.credentials.create({publicKey: {challenge: b2a(s.challenge), rp: s.rp,
        user: {...s.user, id: b2a(s.user.id)}, pubKeyCredParams: s.pubKeyCredParams, timeout: s.timeout,
        authenticatorSelection: s.authenticatorSelection, attestation: s.attestation,
        excludeCredentials: s.excludeCredentials.map(x => ({type: x.type, id: b2a(x.id)}))}});
      const j = await post('/passkey/kayit', {ad: form.ad.value, clientDataJSON: a2b(c.response.clientDataJSON),
        attestationObject: a2b(c.response.attestationObject)});
      form.ad.value = ''; ciz(j.passkeyler);
    } catch (e) {
      hata.textContent = e && e.name === 'InvalidStateError' ? 'Bu cihazda zaten bir passkey kayıtlı.'
        : iptalMi(e) ? 'Passkey oluşturulmadı ya da iptal edildi.' : e.message;
    }
    b.disabled = false;
  });
})();"""


def guvenlik_sayfasi(kok: str, nonce: str, ust: str, passkeyler: list[dict]) -> str:
    govde = f"""{ust}
<main class="sayfa">
  <div class="sayfa-baslik"><h1>Güvenlik</h1></div>
  <h2 class="ayar-bolum">Passkey'ler</h2>
  <p class="aciklama">Passkey ile giriş sayfasında kullanıcı adı, şifre ya da kod yazmadan; parmak izi, yüz tanıma ya da
    cihaz kilidiyle girersin. Her cihaz için ayrı passkey ekleyebilirsin. Şifre ve Google Authenticator yedek olarak
    çalışmaya devam eder.</p>
  <ul class="ayar-liste" id="pk-liste"></ul>
  <p class="hata" id="pk-hata" role="alert"></p>
  <p class="aciklama" id="pk-destek" hidden>Bu tarayıcı passkey desteklemiyor.</p>
  <form class="dikey pk-form" id="pk-form" autocomplete="off">
    <label>Cihaz adı<input class="alan" name="ad" maxlength="40" placeholder="ör. iPhone, iş laptopu" required></label>
    <label>Google Authenticator kodu<input class="alan kod" name="kod" inputmode="numeric" pattern="[0-9 ]*" maxlength="7"
      autocomplete="one-time-code" placeholder="000000" required></label>
    <button class="dugme" type="submit">Bu cihaza passkey ekle</button>
  </form>
  <script type="application/json" id="pk-veri">{json_gom(passkeyler)}</script>
</main>
{NOTLAR_PANELI}"""
    return iskelet("Güvenlik · Webkonsol", govde, nonce, kok,
                   betikler=betik(nonce, ORTAK_JS) + betik(nonce, PASSKEY_ORTAK_JS) + betik(nonce, PASSKEY_YONET_JS)
                   + betik(nonce, NOTLAR_JS))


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
          r.sessiz ? el('span', {class: 'rutin-etiket', text: 'yalnız sorun varsa', title: "Sorun yoksa telefona bildirim göndermez"}) : null,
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
    <button class="dugme kucuk" id="yeni-rutin" type="button">Yeni rutin</button></div>
  <p class="aciklama">Seçtiğin gün ve saatte görev ajana gider; her çalıştırma kendi sohbetini açar, sonuç
    telefona bildirim olarak da gelir. Saatler Türkiye saatidir. Sunucu kapalıyken kaçan çalıştırma sonradan yapılmaz.</p>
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
    <label>Telefon bildirimi<select class="alan" name="bildirim">
      <option value="her">Her zaman haber ver</option>
      <option value="sorun">Yalnız sorun varsa haber ver</option></select>
      <span class="ince-not">Sorun yoksa telefona bildirim göndermez; sonuç her durumda sohbette durur.</span></label>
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


# ---------------------------------------------------------------- Hafıza (ajanın kalıcı notları)

HAFIZA_STIL = """
.hafiza{display:grid;grid-template-columns:300px minmax(0,1fr);gap:0;height:calc(100dvh - var(--ust-y))}
.hz-yan{border-right:1px solid var(--cizgi);display:flex;flex-direction:column;min-height:0}
.hz-ara{padding:22px 20px 10px;display:grid;gap:12px}
.hz-ara .sayfa-baslik{margin:0!important}
.hz-ara h1{font-size:20px}
.hz-ara .alan{height:38px;font-size:13.5px}
.hz-liste{list-style:none;margin:0;padding:0 10px 20px;overflow-y:auto;flex:1}
.hz-grup{font-size:12.5px;color:var(--ince);padding:20px 10px 6px}
.hz-liste a{display:block;padding:9px 10px;border-radius:9px;color:var(--yazi);line-height:1.4}
.hz-liste a:hover{background:var(--yuzey);color:var(--yazi)}
.hz-liste a[aria-current]{background:var(--yuzey3);color:var(--yazi)}
.hz-liste .ad{display:block;font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hz-liste .alt{display:block;font-size:11.5px;color:var(--ince);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hz-ana{display:flex;flex-direction:column;min-width:0;min-height:0}
.hz-bas{display:flex;align-items:center;gap:14px;padding:12px 40px;border-bottom:1px solid var(--cizgi);min-height:64px;flex-wrap:wrap}
.hz-bas .ad{font-family:var(--mono);font-size:13.5px;font-weight:550}
.hz-bas .zaman{font-size:12px}
.hz-bas .bosluk{flex:1}
.hz-bas .durum-yazi{font-size:12.5px;color:var(--soluk)}
.hz-geri{display:none}
.hz-tur{font-size:11.5px;color:var(--soluk);border:1px solid var(--cizgi2);border-radius:999px;padding:1px 8px}
.hz-uyari{margin:0;padding:10px 40px;font-size:12.5px;color:var(--soluk);background:var(--yuzey);border-bottom:1px solid var(--cizgi)}
.hz-icerik{overflow-y:auto;flex:1;padding:34px 40px 80px}
.hz-md{max-width:780px;font-size:14.5px;line-height:1.68;word-wrap:break-word}
.hz-md h1{font-size:24px;margin:0 0 16px;letter-spacing:-.02em;line-height:1.3}
.hz-md h2{font-size:17px;margin:34px 0 10px;letter-spacing:-.01em}
.hz-md h3,.hz-md h4{font-size:14px;margin:20px 0 8px}
.hz-md p{margin:0 0 10px}
.hz-md ul,.hz-md ol{margin:0 0 12px;padding-left:22px}
.hz-md li{margin:5px 0}
.hz-md code{font-family:var(--mono);font-size:12.5px;background:var(--yuzey2);border-radius:4px;padding:1px 5px}
.hz-md pre{background:var(--yuzey);border:1px solid var(--cizgi);border-radius:8px;padding:12px 14px;overflow-x:auto;margin:0 0 12px}
.hz-md pre code{background:none;padding:0}
.hz-md a{color:var(--odak)}
.hz-md hr{border:0;border-top:1px solid var(--cizgi);margin:22px 0}
.hz-md table{border-collapse:collapse;margin:0 0 14px;font-size:13px;display:block;overflow-x:auto}
.hz-md th,.hz-md td{border-bottom:1px solid var(--cizgi);padding:9px 18px 9px 0;text-align:left;vertical-align:top}
.hz-md th{color:var(--soluk);font-weight:500}
.hz-md blockquote{margin:0 0 12px;padding:2px 14px;border-left:1px solid var(--cizgi2);color:var(--soluk)}
.hz-on{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;margin:0 0 18px;padding:10px 14px;
  border:1px solid var(--cizgi);border-radius:8px;background:var(--yuzey);font-size:13px}
.hz-on dt{color:var(--ince);font-family:var(--mono);font-size:12px}
.hz-on dd{margin:0;color:var(--soluk)}
.hz-md .sir{color:var(--ince);font-style:italic}
.hz-duzen{width:100%;height:100%;min-height:60vh;resize:none;border:0;outline:none;background:transparent;color:var(--yazi);
  font:13px/1.6 var(--mono);padding:0;tab-size:2}
.hz-bos{color:var(--soluk);margin:auto;text-align:center;padding:64px 24px}
.hz-yeni{display:flex;gap:8px}
.hz-yeni[hidden]{display:none}
.hz-yeni .alan{height:32px;font-size:13px}
@media (max-width:760px){
  .hafiza{grid-template-columns:1fr}
  .hafiza.not-acik .hz-yan,.hafiza:not(.not-acik) .hz-ana{display:none}
  .hz-yan{border-right:0}
  .hz-geri{display:inline}
  .hz-bas,.hz-icerik,.hz-uyari{padding-left:16px;padding-right:16px}
}
"""

MD_JS = r"""window.wkMd = (function () {
  // küçük, güvenli markdown çizici: yalnız DOM düğümleri kurar, HTML yorumlanmaz
  function el(etiket, ozellik, ...cocuk) {
    const e = document.createElement(etiket);
    for (const [k, v] of Object.entries(ozellik || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v === true ? '' : v);
    }
    for (const c of cocuk.flat()) if (c !== null && c !== undefined && c !== false) e.append(c);
    return e;
  }
  let kanca = null;
  function bag(yazi, hedef) {
    const icerik = satirIci(yazi);
    const ozel = kanca && kanca(hedef, icerik);
    if (ozel) return ozel;
    if (/^https?:\/\//.test(hedef)) return el('a', {href: hedef, target: '_blank', rel: 'noopener noreferrer'}, icerik);
    return el('span', {}, icerik);
  }
  function satirIci(metin) {
    const parcalar = [], re = /(`[^`]+`)|\*\*([^*]+)\*\*|\[([^\]]+)\]\(([^)\s]+)\)|\[\[([^\]]+)\]\]/g;
    let son = 0, m;
    while ((m = re.exec(metin))) {
      if (m.index > son) parcalar.push(metin.slice(son, m.index));
      if (m[1]) parcalar.push(el('code', {text: m[1].slice(1, -1)}));
      else if (m[2]) parcalar.push(el('strong', {}, satirIci(m[2])));
      else if (m[3]) parcalar.push(bag(m[3], m[4]));
      else parcalar.push(bag(m[5], m[5] + '.md'));
      son = re.lastIndex;
    }
    if (son < metin.length) parcalar.push(metin.slice(son));
    return parcalar;
  }
  function md(metin) {
    const kok = el('div', {class: 'hz-md'}), satirlar = metin.split('\n');
    let i = 0;
    if (satirlar[0] === '---') {                  // baş bilgisi (name, description …): küçük bir tablo
      const son = satirlar.indexOf('---', 1);
      if (son > 0) {
        const dl = el('dl', {class: 'hz-on'});
        for (const s of satirlar.slice(1, son)) {
          const m = /^([\w-]+):\s*(.*)$/.exec(s);
          if (m) dl.append(el('dt', {text: m[1]}), el('dd', {text: m[2].replace(/^["']|["']$/g, '')}));
        }
        kok.append(dl); i = son + 1;
      }
    }
    while (i < satirlar.length) {
      const s = satirlar[i];
      if (/^```/.test(s)) {
        const kod = []; i++;
        while (i < satirlar.length && !/^```/.test(satirlar[i])) kod.push(satirlar[i++]);
        i++; kok.append(el('pre', {}, el('code', {text: kod.join('\n')}))); continue;
      }
      const h = /^(#{1,4})\s+(.*)$/.exec(s);
      if (h) { kok.append(el('h' + h[1].length, {}, satirIci(h[2]))); i++; continue; }
      if (/^\s*(---|\*\*\*)\s*$/.test(s)) { kok.append(el('hr')); i++; continue; }
      if (/^\|.*\|\s*$/.test(s)) {
        const tablo = el('table'); let ilk = true;
        while (i < satirlar.length && /^\|.*\|\s*$/.test(satirlar[i])) {
          const hucre = satirlar[i].trim().slice(1, -1).split('|').map(x => x.trim());
          if (hucre.every(x => /^:?-{2,}:?$/.test(x))) { i++; continue; }
          tablo.append(el('tr', {}, hucre.map(x => el(ilk ? 'th' : 'td', {}, satirIci(x))))); ilk = false; i++;
        }
        kok.append(tablo); continue;
      }
      if (/^\s*([-*]|\d+\.)\s+/.test(s)) {
        const sirali = /^\s*\d+\./.test(s), liste = el(sirali ? 'ol' : 'ul');
        while (i < satirlar.length && /^\s*([-*]|\d+\.)\s+/.test(satirlar[i])) {
          let madde = satirlar[i].replace(/^\s*([-*]|\d+\.)\s+/, ''); i++;
          while (i < satirlar.length && /^\s{2,}\S/.test(satirlar[i]) && !/^\s*([-*]|\d+\.)\s+/.test(satirlar[i])) madde += ' ' + satirlar[i++].trim();
          liste.append(el('li', {}, satirIci(madde)));
        }
        kok.append(liste); continue;
      }
      if (/^>\s?/.test(s)) {
        const q = [];
        while (i < satirlar.length && /^>\s?/.test(satirlar[i])) q.push(satirlar[i++].replace(/^>\s?/, ''));
        kok.append(el('blockquote', {}, satirIci(q.join(' ')))); continue;
      }
      if (!s.trim()) { i++; continue; }
      const p = [s]; i++;
      while (i < satirlar.length && satirlar[i].trim() && !/^(#{1,4}\s|```|\||>|\s*([-*]|\d+\.)\s+)/.test(satirlar[i])) p.push(satirlar[i++]);
      const pe = el('p', {}, satirIci(p.join(' ')));
      if (p.join(' ').startsWith('[webkonsol: bu satır sır gibi')) pe.className = 'sir';
      kok.append(pe);
    }
    return kok;
  }
  return (metin, baglanti) => { kanca = baglanti || null; return md(metin); };
})();"""


HAFIZA_JS = r"""(function () {
  const {KOK, post, ikiTik} = window.wk;
  const $ = s => document.querySelector(s);
  const kap = $('#hafiza'), listeEl = $('#hz-liste'), ara = $('#hz-ara');
  const BECERI = kap.dataset.beceri === '1';
  let beceriler = [];
  const anahtar = () => acik ? (acik.tur === 'beceri' ? 'beceri:' : '') + acik.ad : '';
  const bas = $('#hz-bas'), icerik = $('#hz-icerik'), uyari = $('#hz-uyari');
  let notlar = [], acik = null, duzenleniyor = false, kirli = false;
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
  const tarih = sn => new Date(sn * 1000).toLocaleString('tr-TR', {timeZone: 'Europe/Istanbul', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'});
  const katla = s => s.toLocaleLowerCase('tr-TR');
  function grup(ad) {
    if (/^(kurallar|acik-isler|MEMORY|proje-durum-panosu)\.md$/.test(ad)) return 'Süreç';
    if (/^sunucu/.test(ad)) return 'Sunucular';
    if (/^proje-/.test(ad)) return 'Projeler';
    return 'Diğer';
  }
  function listeyiCiz() {
    const q = katla(ara.value.trim());
    listeEl.replaceChildren();
    const gruplar = {};
    for (const n of notlar) {
      if (q && !katla(n.ad + ' ' + n.baslik).includes(q)) continue;
      (gruplar[grup(n.ad)] = gruplar[grup(n.ad)] || []).push(n);
    }
    const sira = ['Süreç', 'Sunucular', 'Projeler', 'Diğer'].filter(g => gruplar[g]);
    const bec = BECERI ? beceriler.filter(b => !q || katla(b.ad + ' ' + b.aciklama).includes(q)) : [];
    if (!sira.length && !bec.length) listeEl.append(el('li', {class: 'hz-grup', text: q ? 'Eşleşen not yok' : 'Not yok'}));
    for (const g of sira) {
      listeEl.append(el('li', {class: 'hz-grup', text: g}));
      for (const n of gruplar[g]) listeEl.append(el('li', {}, el('a', {href: '#' + encodeURIComponent(n.ad),
        'aria-current': anahtar() === n.ad ? 'page' : null, title: n.baslik || n.ad},
        el('span', {class: 'ad', text: n.ad.replace(/\.md$/, '')}),
        el('span', {class: 'alt', text: (n.salt_okunur ? 'salt okunur · ' : '') + tarih(n.degisme)}))));
    }
    if (bec.length) {
      listeEl.append(el('li', {class: 'hz-grup', text: 'Beceriler'}));
      for (const b of bec) listeEl.append(el('li', {}, el('a', {href: '#beceri:' + encodeURIComponent(b.ad),
        'aria-current': anahtar() === 'beceri:' + b.ad ? 'page' : null, title: b.aciklama || b.ad},
        el('span', {class: 'ad', text: b.ad}), el('span', {class: 'alt', text: b.aciklama || tarih(b.degisme)}))));
    }
  }
  function baglanti(hedef, icerik) {
    const yol = hedef.replace(/^\.\//, '').split('#')[0], yerel = yol.startsWith('/') ? yol.slice(yol.lastIndexOf('/') + 1) : yol;
    if (/^[A-Za-z0-9][A-Za-z0-9._-]*\.md$/.test(yerel) && notlar.some(n => n.ad === yerel))
      return el('a', {href: '#' + encodeURIComponent(yerel)}, icerik);
    return null;
  }
  const md = metin => window.wkMd(metin, baglanti);
  function basligiCiz(durumYazi) {
    bas.replaceChildren();
    if (!acik) return;
    const geri = el('button', {class: 'metin-dugme hz-geri', type: 'button', text: '← Notlar', onclick: () => { if (birak()) location.hash = ''; }});
    const ogeler = [geri, acik.tur === 'beceri' ? el('span', {class: 'hz-tur', text: 'beceri'}) : null,
      el('span', {class: 'ad', text: acik.ad}), el('span', {class: 'zaman', text: tarih(acik.degisme)}),
      el('span', {class: 'bosluk'}), el('span', {class: 'durum-yazi', id: 'hz-durum', role: 'status', text: durumYazi || ''})];
    if (duzenleniyor) {
      ogeler.push(el('button', {class: 'dugme kucuk ikincil', type: 'button', text: 'Vazgeç', onclick: () => { if (birak()) goster(); }}),
        el('button', {class: 'dugme kucuk', type: 'button', id: 'hz-kaydet', text: 'Kaydet', onclick: kaydet}));
    } else if (acik.tur === 'beceri') {
      const sil = el('button', {class: 'dugme kucuk ikincil', type: 'button', text: 'Sil'});
      ikiTik(sil, 'Silinsin mi?', async () => {
        const j = await post('/hafiza/beceri-sil', {ad: acik.ad}); beceriler = j.beceriler; location.hash = '';
      }, null, m => { $('#hz-durum').textContent = m; });
      ogeler.push(sil);
    } else if (!acik.salt_okunur) {
      ogeler.push(el('button', {class: 'dugme kucuk ikincil', type: 'button', id: 'hz-duzenle', text: 'Düzenle', onclick: duzenle}));
    }
    bas.append(...ogeler.filter(Boolean));
  }
  function goster() {
    duzenleniyor = false; kirli = false;
    basligiCiz();
    const neden = acik.tur === 'beceri' ? 'Ajanın kullandığı Claude Code becerisi. Değiştirmek için ajana söyle; silinen beceri yedeğe taşınır.'
      + (acik.ekler && acik.ekler.length ? ' Ek dosyalar: ' + acik.ekler.join(', ') : '') : acik.neden;
    uyari.hidden = !neden; uyari.textContent = neden || '';
    icerik.replaceChildren(md(acik.metin));
    icerik.scrollTop = 0;
  }
  function duzenle() {
    duzenleniyor = true; kirli = false;
    basligiCiz('');
    const t = el('textarea', {class: 'hz-duzen', spellcheck: 'false', 'aria-label': 'Not metni'});
    t.value = acik.metin;
    t.addEventListener('input', () => { if (!kirli) { kirli = true; $('#hz-durum').textContent = 'Kaydedilmedi'; } });
    t.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); kaydet(); } });
    icerik.replaceChildren(t); t.focus();
  }
  async function kaydet() {
    const t = icerik.querySelector('textarea'), d = $('#hz-durum'), b = $('#hz-kaydet');
    if (!t) return;
    b.disabled = true; d.textContent = 'Kaydediliyor…';
    try {
      const j = await post('/hafiza/kaydet', {ad: acik.ad, metin: t.value, surum: acik.surum});
      acik = j.not; notlar = j.notlar; kirli = false; listeyiCiz(); goster();
      $('#hz-durum').textContent = 'Kaydedildi';
    } catch (e) { b.disabled = false; d.textContent = e.message; d.style.color = 'var(--hata)'; setTimeout(() => { d.style.color = ''; }, 4000); }
  }
  function birak() { return !kirli || confirm('Kaydedilmemiş değişiklik var. Bırakılsın mı?'); }
  async function ac(ad) {
    if (!ad) { acik = null; kap.classList.remove('not-acik'); bas.replaceChildren(); uyari.hidden = true;
      icerik.replaceChildren(el('p', {class: 'hz-bos', text: 'Soldan bir not seç.'})); listeyiCiz(); return; }
    const bec = ad.startsWith('beceri:');
    const r = await fetch(KOK + (bec ? '/hafiza/beceri?ad=' + encodeURIComponent(ad.slice(7)) : '/hafiza/not?ad=' + encodeURIComponent(ad)), {cache: 'no-store'});
    const j = await r.json().catch(() => ({}));
    if (!r.ok) { acik = null; bas.replaceChildren(); uyari.hidden = true; icerik.replaceChildren(el('p', {class: 'hz-bos', text: j.hata || 'Not açılamadı.'})); return; }
    acik = bec ? {...j, tur: 'beceri', salt_okunur: true} : j; kap.classList.add('not-acik'); listeyiCiz(); goster();
  }
  let sonHash = location.hash;
  window.addEventListener('hashchange', () => {
    if (duzenleniyor && kirli && !confirm('Kaydedilmemiş değişiklik var. Bırakılsın mı?')) { history.replaceState(null, '', sonHash); return; }
    sonHash = location.hash; ac(decodeURIComponent(location.hash.slice(1)));
  });
  window.addEventListener('beforeunload', e => { if (kirli) { e.preventDefault(); e.returnValue = ''; } });
  ara.addEventListener('input', listeyiCiz);
  // yeni not
  const yf = $('#hz-yeni'), ya = $('#hz-yeni-ad');
  $('#hz-yeni-ac').addEventListener('click', () => { yf.hidden = !yf.hidden; if (!yf.hidden) ya.focus(); });
  yf.addEventListener('submit', async e => {
    e.preventDefault();
    let ad = ya.value.trim(); if (ad && !ad.endsWith('.md')) ad += '.md';
    try {
      const j = await post('/hafiza/kaydet', {ad, metin: '# ' + ad.replace(/\.md$/, '') + '\n\n', surum: null});
      notlar = j.notlar; yf.hidden = true; ya.value = ''; $('#hz-yeni-hata').textContent = '';
      location.hash = encodeURIComponent(j.not.ad);
    } catch (err) { $('#hz-yeni-hata').textContent = err.message; }
  });
  (async () => {
    const r = await fetch(KOK + '/hafiza/liste', {cache: 'no-store'});
    if (r.ok) notlar = (await r.json()).notlar;
    if (BECERI) { const rb = await fetch(KOK + '/hafiza/beceriler', {cache: 'no-store'}); if (rb.ok) beceriler = (await rb.json()).beceriler; }
    $('#sayac').textContent = notlar.length;
    await ac(decodeURIComponent(location.hash.slice(1)));
    listeyiCiz();
  })();
})();"""


def hafiza_sayfasi(kok: str, nonce: str, ust: str, dizin: str, *, beceriler: bool = False) -> str:
    govde = f"""{ust}
<main class="hafiza" id="hafiza" data-beceri="{'1' if beceriler else '0'}">
  <aside class="hz-yan" aria-label="Notlar">
    <div class="hz-ara">
      <div class="sayfa-baslik" style="margin:0"><h1>Hafıza</h1><span class="sayac" id="sayac">0</span><span class="bosluk"></span>
        <button class="metin-dugme" id="hz-yeni-ac" type="button">Yeni not</button></div>
      <form class="hz-yeni" id="hz-yeni" hidden autocomplete="off">
        <input class="alan mono" id="hz-yeni-ad" placeholder="proje-ornek" maxlength="80" spellcheck="false" autocapitalize="none" required>
        <button class="dugme kucuk" type="submit">Aç</button></form>
      <p class="hata" id="hz-yeni-hata" role="alert"></p>
      <input class="alan" id="hz-ara" type="search" placeholder="Notlarda ara" aria-label="Notlarda ara">
      <p class="ince-not mono" title="Notların dizini">{e(dizin)}</p>
    </div>
    <ul class="hz-liste" id="hz-liste"></ul>
  </aside>
  <section class="hz-ana">
    <div class="hz-bas" id="hz-bas"></div>
    <p class="hz-uyari" id="hz-uyari" hidden></p>
    <div class="hz-icerik" id="hz-icerik"></div>
  </section>
</main>
{NOTLAR_PANELI}"""
    return iskelet("Hafıza · Webkonsol", govde, nonce, kok, ek_stil=HAFIZA_STIL,
                   betikler=betik(nonce, ORTAK_JS) + betik(nonce, MD_JS) + betik(nonce, HAFIZA_JS) + betik(nonce, NOTLAR_JS))


# ---------------------------------------------------------------- Karşılaştır: aynı soru iki modele, yanıtlar yan yana

KARSILASTIR_STIL = """
.ks{display:grid;grid-template-columns:300px minmax(0,1fr);height:calc(100dvh - var(--ust-y))}
.ks-yan{border-right:1px solid var(--cizgi);display:flex;flex-direction:column;min-height:0}
.ks-yan-ust{padding:22px 20px 14px;display:flex;align-items:baseline;gap:10px}
.ks-liste-bos{padding:0 10px}
.ks-yan-ust h1{margin:0;font-size:20px;font-weight:650;letter-spacing:-.02em}
.ks-yan-ust .bosluk{flex:1}
.ks-liste{list-style:none;margin:0;padding:0 10px 20px;overflow-y:auto;flex:1}
.ks-liste a{display:block;padding:9px 10px;border-radius:9px;color:var(--yazi);line-height:1.4}
.ks-liste a:hover{background:var(--yuzey);color:var(--yazi)}
.ks-liste a[aria-current]{background:var(--yuzey3);color:var(--yazi)}
.ks-liste .soru{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ks-liste .alt{display:block;font-size:11.5px;color:var(--ince)}
.ks-ana{display:flex;flex-direction:column;min-width:0;min-height:0}
.ks-gorunum:not([hidden]){display:contents}
.ks-form[hidden]{display:none}
.ks-ana{overflow-y:auto}
.ks-form{max-width:728px;margin:8vh auto 40px;padding:0 24px;display:grid;gap:18px;width:100%}
.ks-form h2{margin:0 0 -6px;font-size:25px;font-weight:650;letter-spacing:-.022em}
.ks-form .ince-not{font-size:14px;color:var(--soluk);line-height:1.55;margin-bottom:8px}
.ks-form .alan{height:42px}
.ks-form label{display:grid;gap:5px;font-size:12.5px;color:var(--soluk)}
.ks-form textarea.alan{height:auto;min-height:132px;padding:14px 16px;border-radius:14px;font-size:15px;resize:vertical;line-height:1.5}
.ks-form .satir{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.ks-form .dugmeler{display:flex;gap:10px;align-items:center}
.ks-kolonlar{flex:1;min-height:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
.ks-kolon{display:flex;flex-direction:column;min-height:0;min-width:0}
.ks-kolon + .ks-kolon{border-left:1px solid var(--cizgi)}
.ks-bas{display:flex;align-items:center;gap:12px;padding:12px 28px;border-bottom:1px solid var(--cizgi);min-height:60px;flex-wrap:wrap}
.ks-bas strong{font-weight:600}
.ks-bas .olcu{font-size:12px;color:var(--soluk);font-variant-numeric:tabular-nums}
.ks-bas .bosluk{flex:1}
.ks-bas a{font-size:12.5px;color:var(--soluk)}
.ks-bas a:hover{color:var(--yazi)}
.ks-durum{display:inline-flex;align-items:center;gap:6px;font-size:12px;color:var(--soluk)}
.ks-durum i{width:7px;height:7px;border-radius:50%;background:var(--ince)}
.ks-durum.calisiyor i{background:var(--odak);animation:ks-nabiz 1.2s ease-in-out infinite}
.ks-durum.hata i{background:var(--hata)}
@keyframes ks-nabiz{50%{opacity:.35}}
.ks-akis{flex:1;overflow-y:auto;padding:26px 28px 40px}
.ks-kullanici{margin:18px 0 10px;padding:8px 12px;border-radius:10px;background:var(--yuzey2);white-space:pre-wrap;word-break:break-word}
.ks-kullanici:first-child{margin-top:0}
.ks-arac{font-family:var(--mono);font-size:12px;color:var(--ince);margin:4px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ks-sistem{font-size:12.5px;color:var(--soluk);margin:6px 0}
.ks-yaz{display:flex;gap:12px;padding:16px 28px;border-top:1px solid var(--cizgi);align-items:flex-end}
.ks-yaz textarea{flex:1;min-height:40px;max-height:30vh;height:40px;resize:none;padding:9px 11px;line-height:1.45}
.ks-akis .hz-md{max-width:none}
.ks-bos{color:var(--soluk);margin:auto;text-align:center;padding:48px 24px}
@media (max-width:860px){
  .ks{grid-template-columns:1fr}.ks-yan{display:none}
  .ks-kolonlar{grid-template-columns:1fr;overflow-y:auto}.ks-kolon + .ks-kolon{border-left:0;border-top:1px solid var(--cizgi)}
  .ks-akis{overflow:visible}.ks-form .satir{grid-template-columns:1fr}
}
"""

KARSILASTIR_JS = r"""(function () {
  const {KOK, post} = window.wk;
  const $ = s => document.querySelector(s);
  const MODEL = {'': 'Oto', fable: 'Fable', opus: 'Opus', sonnet: 'Sonnet', haiku: 'Haiku'};
  let gruplar = [], secili = null, sohbetler = {}, zamanlayici = null;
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
  const sure = sn => sn < 60 ? Math.round(sn) + ' sn' : Math.floor(sn / 60) + ' dk ' + Math.round(sn % 60) + ' sn';
  const tarih = iso => new Date(iso).toLocaleString('tr-TR', {timeZone: 'Europe/Istanbul', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'});
  async function listeYukle() {
    const r = await fetch(KOK + '/sohbet/liste', {cache: 'no-store'});
    if (!r.ok) return;
    const j = await r.json(), g = {};
    for (const s of j.sohbetler || []) if (s.karsilastirma && !s.hesap) (g[s.karsilastirma] = g[s.karsilastirma] || []).push(s);
    gruplar = Object.entries(g).map(([id, ss]) => ({id, ss: ss.sort((a, b) => a.ad.localeCompare(b.ad)),
      zaman: ss.map(s => s.guncelleme).sort().pop()})).sort((a, b) => b.zaman.localeCompare(a.zaman));
    const l = $('#ks-liste'); l.replaceChildren();
    if (!gruplar.length) l.append(el('li', {class: 'ks-liste-bos'}, el('span', {class: 'alt', text: 'Henüz karşılaştırma yok'})));
    for (const gr of gruplar) {
      const soru = gr.ss[0].ad.replace(/ · [^·]+$/, '');
      l.append(el('li', {}, el('a', {href: '#' + gr.id, 'aria-current': gr.id === secili ? 'page' : null},
        el('span', {class: 'soru', text: soru}),
        el('span', {class: 'alt', text: gr.ss.map(s => MODEL[s.model] || s.model || 'Oto').join(' · ') + ' · ' + tarih(gr.zaman)}))));
    }
  }
  function kolonCiz(k, s) {
    const calisiyor = s.durum === 'calisiyor';
    const turlar = s.mesajlar.filter(m => m.tur_sn).map(m => m.tur_sn);
    const durum = el('span', {class: 'ks-durum ' + s.durum}, el('i'), calisiyor ? 'yanıtlıyor' : s.durum === 'hata' ? 'hata' : 'hazır');
    k.querySelector('.ks-bas').replaceChildren(el('strong', {text: MODEL[s.model] || s.model || 'Oto'}), durum,
      turlar.length ? el('span', {class: 'olcu', text: sure(turlar.reduce((a, b) => a + b, 0)) + (turlar.length > 1 ? ` · ${turlar.length} tur` : '')}) : null,
      s.maliyet ? el('span', {class: 'olcu', text: '$' + s.maliyet.toFixed(4)}) : null,
      el('span', {class: 'bosluk'}), el('a', {href: `${KOK}/sohbet#${s.id}`, text: 'Sohbette aç'}));
    const akis = k.querySelector('.ks-akis'), altta = akis.scrollHeight - akis.scrollTop - akis.clientHeight < 60;
    const imza = s.mesajlar.length + ':' + s.durum;
    if (akis.dataset.imza === imza) return;
    akis.dataset.imza = imza;
    akis.replaceChildren(...s.mesajlar.map(m => m.rol === 'kullanici' ? el('div', {class: 'ks-kullanici', text: m.metin})
      : m.rol === 'claude' ? window.wkMd(m.metin || '')
      : m.rol === 'arac' ? el('div', {class: 'ks-arac', text: (m.ad || '') + ' · ' + (m.metin || ''), title: m.metin || ''})
      : m.rol === 'sistem' ? el('div', {class: 'ks-sistem', text: m.metin}) : null).filter(Boolean));
    if (calisiyor) akis.append(el('div', {class: 'ks-sistem', text: 'Yanıt yazılıyor…'}));
    if (altta) akis.scrollTop = akis.scrollHeight;
  }
  async function tazele() {
    const gr = gruplar.find(g => g.id === secili);
    if (!gr) return;
    const sonuc = await Promise.all(gr.ss.map(s => fetch(`${KOK}/sohbet/s/${s.id}`, {cache: 'no-store'}).then(r => r.ok ? r.json() : null)));
    if (secili !== gr.id) return;
    const kolonlar = [...document.querySelectorAll('.ks-kolon')];
    sonuc.forEach((s, i) => { if (s && kolonlar[i]) { sohbetler[s.id] = s; kolonCiz(kolonlar[i], s); } });
    const calisan = sonuc.some(s => s && s.durum === 'calisiyor');
    clearTimeout(zamanlayici); zamanlayici = setTimeout(tazele, calisan ? 1500 : 6000);
  }
  function goster() {
    clearTimeout(zamanlayici);
    const id = location.hash.slice(1);
    secili = gruplar.some(g => g.id === id) ? id : null;
    for (const a of document.querySelectorAll('.ks-liste a')) a.toggleAttribute('aria-current', a.getAttribute('href') === '#' + secili);
    $('#ks-form').hidden = !!secili; $('#ks-gorunum').hidden = !secili;
    if (!secili) { $('#ks-form textarea').focus(); return; }
    const kolonlar = $('#ks-kolonlar'); kolonlar.replaceChildren();
    for (let i = 0; i < 2; i++) kolonlar.append(el('section', {class: 'ks-kolon'}, el('div', {class: 'ks-bas'}), el('div', {class: 'ks-akis'})));
    tazele();
  }
  window.addEventListener('hashchange', goster);
  $('#ks-yeni').addEventListener('click', () => { location.hash = ''; });
  $('#ks-form').addEventListener('submit', async e => {
    e.preventDefault();
    const f = e.target.elements, b = e.target.querySelector('button[type=submit]');
    $('#ks-hata').textContent = ''; b.disabled = true;
    try {
      const j = await post('/sohbet/karsilastir', {soru: f.soru.value, dizin: f.dizin.value, modeller: [f.a.value, f.b.value],
        efor: f.efor.value, izin: f.izin.value});
      f.soru.value = '';
      await listeYukle(); location.hash = j.grup;
    } catch (err) { $('#ks-hata').textContent = err.message; }
    b.disabled = false;
  });
  const yaz = $('#ks-yaz textarea');
  async function ikisineGonder() {
    const metin = yaz.value.trim(), gr = gruplar.find(g => g.id === secili);
    if (!metin || !gr) return;
    $('#ks-yaz-hata').textContent = '';
    try {
      for (const s of gr.ss) await post(`/sohbet/s/${s.id}/mesaj`, {metin});
      yaz.value = ''; tazele();
    } catch (err) { $('#ks-yaz-hata').textContent = err.message; }
  }
  $('#ks-yaz').addEventListener('submit', e => { e.preventDefault(); ikisineGonder(); });
  yaz.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.ctrlKey && !e.isComposing) { e.preventDefault(); ikisineGonder(); } });
  listeYukle().then(goster);
  setInterval(() => { if (document.visibilityState === 'visible') listeYukle(); }, 15000);
})();"""


def karsilastir_sayfasi(kok: str, nonce: str, ust: str, dizinler: list[str]) -> str:
    import ozellik
    import sohbet
    modeller = "".join(f'<option value="{e(k)}">{e(v if k else "Oto")}</option>' for k, v in sohbet.MODELLER.items())
    eforlar = "".join(f'<option value="{e(k)}">{e(v if k else "Oto")}</option>' for k, v in sohbet.EFORLAR.items())
    izinler = "".join(f'<option value="{e(k)}"{" selected" if k == "duzenlemesiz" else ""}>{e(v[0])}</option>'
                      for k, v in ozellik.IZINLER.items())
    secenekler = "".join(f'<option value="{e(d)}">' for d in dizinler)
    govde = f"""{ust}
<main class="ks">
  <aside class="ks-yan" aria-label="Karşılaştırmalar">
    <div class="ks-yan-ust"><h1>Karşılaştır</h1><span class="bosluk"></span>
      <button class="metin-dugme" id="ks-yeni" type="button">Yeni</button></div>
    <ul class="ks-liste" id="ks-liste"></ul>
  </aside>
  <section class="ks-ana">
    <form class="ks-form" id="ks-form" autocomplete="off">
      <h2>Aynı soruyu iki modele sor</h2>
      <p class="ince-not">Her model kendi sohbetinde yanıtlar; yanıtlar, süre ve maliyet yan yana görünür. İki ajan aynı
        klasörde aynı anda çalışacağı için varsayılan izin “dosya düzenlemez”.</p>
      <label>Soru<textarea class="alan" name="soru" maxlength="20000" required
        placeholder="ör. Bu nginx ayarında 502 hatasına ne yol açar? /etc/nginx/sites-enabled/site.conf"></textarea></label>
      <div class="satir">
        <label>1. model<select class="alan" name="a">{modeller}</select></label>
        <label>2. model<select class="alan" name="b">{modeller}</select></label>
      </div>
      <div class="satir">
        <label>Efor<select class="alan" name="efor">{eforlar}</select></label>
        <label>İzin<select class="alan" name="izin">{izinler}</select></label>
      </div>
      <label>Çalışma dizini<input class="alan mono" name="dizin" list="ks-dizinler" value="/root" spellcheck="false" autocapitalize="none"></label>
      <datalist id="ks-dizinler">{secenekler}</datalist>
      <div class="dugmeler"><button class="dugme kucuk" type="submit">Karşılaştır</button>
        <p class="hata" id="ks-hata" role="alert"></p></div>
    </form>
    <div class="ks-gorunum" id="ks-gorunum" hidden>
      <div class="ks-kolonlar" id="ks-kolonlar"></div>
      <form class="ks-yaz" id="ks-yaz" autocomplete="off">
        <textarea class="alan" placeholder="İkisine de yaz" aria-label="İki modele de yaz" rows="1"></textarea>
        <button class="dugme kucuk" type="submit">Gönder</button>
      </form>
      <p class="hata" id="ks-yaz-hata" role="alert" style="padding:0 20px"></p>
    </div>
  </section>
</main>
{NOTLAR_PANELI}"""
    sayfa = iskelet("Karşılaştır · Webkonsol", govde, nonce, kok, ek_stil=HAFIZA_STIL + KARSILASTIR_STIL,
                    betikler=betik(nonce, ORTAK_JS) + betik(nonce, MD_JS) + betik(nonce, KARSILASTIR_JS) + betik(nonce, NOTLAR_JS))
    return sayfa.replace('<select class="alan" name="b">' + modeller, '<select class="alan" name="b">'
                         + modeller.replace('value="sonnet"', 'value="sonnet" selected'), 1).replace(
        '<select class="alan" name="a">' + modeller, '<select class="alan" name="a">'
        + modeller.replace('value="opus"', 'value="opus" selected'), 1)
