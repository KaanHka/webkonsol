"""Arayüzdeki nötr ajan simgesi ve durum metinleri.

Yalnız görünümdür: buradaki metinler modele gitmez. Hâl tek sınıfla verilir (window.ajan.hal):
dusun · konus · ara · calis · kutla · hata; sınıfsız ya da "bosta" = boşta.
"""
from __future__ import annotations

SVG = """<svg class="ajan" id="ajan" viewBox="0 0 64 64" aria-hidden="true">
      <rect class="a-zemin" x="6" y="10" width="52" height="44" rx="12"/>
      <path class="a-isaret" d="m18 26 7 6-7 6"/><path class="a-imlec" d="M30 39h14"/>
      <g class="a-nokta"><circle cx="22" cy="58" r="2.4"/><circle cx="32" cy="58" r="2.4"/><circle cx="42" cy="58" r="2.4"/></g>
      <g class="a-tik"><circle cx="52" cy="12" r="10"/><path d="m47.5 12.5 3.2 3.2 6-6.4"/></g>
      <g class="a-unlem"><circle cx="52" cy="12" r="10"/><path d="M52 7v6.5M52 17.2v.1"/></g>
    </svg>"""

STIL = r"""/* Ajan simgesi: hâli tek sınıfla verilir (ajan.hal) */
svg.ajan{display:block;width:84px;height:auto;margin:0 auto;overflow:visible;--ajan-zemin:var(--yuzey2);--ajan-cizgi:var(--odak)}
svg.ajan *{transform-box:fill-box;transform-origin:50% 50%}
.a-zemin{fill:var(--ajan-zemin);stroke:var(--cizgi2);stroke-width:1.5}
.a-isaret,.a-imlec{fill:none;stroke:var(--ajan-cizgi);stroke-width:4;stroke-linecap:round;stroke-linejoin:round}
.a-nokta circle{fill:var(--ince)}
.a-nokta,.a-tik,.a-unlem{opacity:0;transition:opacity .2s}
.a-tik circle{fill:var(--iyi)}.a-unlem circle{fill:var(--hata)}
.a-tik path,.a-unlem path{fill:none;stroke:#fff;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
svg.ajan.bosta .a-imlec{animation:a-imlec 1.2s steps(2) infinite}
svg.ajan:is(.dusun,.konus,.ara,.calis) .a-nokta{opacity:1}
svg.ajan:is(.dusun,.konus,.ara,.calis) .a-nokta circle{animation:a-nokta 1.2s ease-in-out infinite backwards}
.a-nokta circle:nth-child(2){animation-delay:.18s!important}.a-nokta circle:nth-child(3){animation-delay:.36s!important}
svg.ajan.konus .a-imlec{animation:a-yaz .9s ease-in-out infinite alternate}
svg.ajan:is(.ara,.calis) .a-zemin{animation:a-nabiz 1.6s ease-in-out infinite}
svg.ajan.kutla .a-tik,svg.ajan.hata .a-unlem{opacity:1;animation:a-cik .3s var(--yumusak)}
@keyframes a-imlec{50%{opacity:0}}
@keyframes a-nokta{0%,100%{opacity:.25}45%{opacity:1}}
@keyframes a-yaz{from{transform:scaleX(.35)}to{transform:none}}
@keyframes a-nabiz{50%{stroke:var(--ajan-cizgi)}}
@keyframes a-cik{from{opacity:0;transform:scale(.3)}}
@media (prefers-reduced-motion:reduce){svg.ajan *{animation:none!important}}"""

JS = r"""window.ajan = (function () {
  const HALLER = ['bosta', 'dusun', 'konus', 'ara', 'calis', 'kutla', 'hata'];
  // araç adı → yaptığı iş
  const is = ad => /^(WebSearch|WebFetch)$|web[-_]|browser/i.test(ad) ? 'web' : /^(Read|Grep|Glob|LS|ToolSearch)$|search|find_|get_|list_/i.test(ad) ? 'ara'
    : /^(Edit|MultiEdit|Write|NotebookEdit)$|replace|insert|rename/i.test(ad) ? 'duzen' : 'komut';
  function hal(a, h) {
    for (const x of HALLER) if (x !== h) a.classList.remove(x);
    if (h) a.classList.add(h);
  }
  function yap() { const a = document.getElementById('ajan').cloneNode(true); a.removeAttribute('id'); a.removeAttribute('style'); a.setAttribute('class', 'ajan'); return a; }
  // durum metinleri: yalnız ekranda görünür, modele gitmez
  const METIN = {
    dusun: 'Düşünüyor…', konus: 'Yanıt yazılıyor…', ara: 'Dosyalar inceleniyor…', web: 'Web’de araştırılıyor…',
    duzen: 'Dosya düzenleniyor…', komut: 'Komut çalıştırılıyor…', calis: 'Çalışıyor…',
    alt: 'Alt ajan çalışıyor…', altlar: '# alt ajan çalışıyor…', kutla: 'Tamamlandı', hata: 'Bir hata oluştu',
  };
  const laf = (konu, n) => (METIN[konu] || METIN.calis).replace('#', n);
  return {hal, yap, laf, is};
})();"""
