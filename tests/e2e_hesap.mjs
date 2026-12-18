// Üye hesabı uçtan uca: davet linkiyle kayıt, üyenin screen/pano/sohbeti, yöneticinin üyeye bakışı.
// tests/e2e_hesap.sh çalıştırır (gerçek Linux kullanıcısı açar, sonunda siler).
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, AYAR, CIKTI, DAVET, UYE } = process.env;
const sonuclar = [];
const kontrol = (ad, tamam, ek = '') => { sonuclar.push(!!tamam); console.log(`${tamam ? 'TAMAM' : 'HATA '}  ${ad}${ek ? ' — ' + ek : ''}`); };
const bekle = ms => new Promise(r => setTimeout(r, ms));
async function kosul(fn, sure = 8000) {
  const bas = Date.now();
  while (Date.now() - bas < sure) { try { if (await fn()) return true; } catch (e) {} await bekle(100); }
  return false;
}
function totp(anahtar) {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bit = '';
  for (const c of anahtar) bit += A.indexOf(c).toString(2).padStart(5, '0');
  const bayt = [];
  for (let i = 0; i + 8 <= bit.length; i += 8) bayt.push(parseInt(bit.slice(i, i + 8), 2));
  const b = Buffer.alloc(8);
  b.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 1000 / 30)));
  const h = crypto.createHmac('sha1', Buffer.from(bayt)).update(b).digest();
  return String((h.readUInt32BE(h[h.length - 1] & 15) & 0x7fffffff) % 1e6).padStart(6, '0');
}
const api = (s, yol, govde) => s.evaluate(([u, g]) => fetch(u, g === null ? {cache: 'no-store'} :
  {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(g)}).then(async r => ({kod: r.status, ...(await r.json().catch(() => ({})))})), [TABAN + yol, govde ?? null]);

const tarayici = await chromium.launch({ headless: true });
try {
  // ---- kayıt
  const u = await (await tarayici.newContext({viewport: {width: 1280, height: 800}})).newPage();
  await u.goto(DAVET);
  kontrol('davet sayfası açılır', (await u.textContent('h1')) === 'Hesap oluştur');
  const anahtar = (await u.textContent('.anahtar')).replace(/\s+/g, '');
  await u.fill('input[name=k]', 'e2e');
  await u.fill('input[name=s]', SIFRE);
  await u.fill('input[name=s2]', SIFRE);
  await u.fill('input[name=kod]', totp(anahtar));
  await u.screenshot({path: CIKTI + '/1-kayit.png'});
  await Promise.all([u.waitForURL(TABAN + '/sohbet'), u.click('button[type=submit]')]);
  kontrol('kayıt sonrası listeye düşer', u.url() === TABAN + '/sohbet');
  const d2 = await (await tarayici.newContext()).newPage();
  const r = await d2.goto(DAVET);
  kontrol('davet ikinci kez kullanılamaz', r.status() === 404);

  // ---- üyenin screen'i
  const ac = await api(u, '/oturum/ac', {ad: 'deneme', baslangic: 'kabuk'});
  kontrol('üye screen açar', ac.tamam && ac.oturum.hedef === UYE + ':' + ac.oturum.yerel, JSON.stringify(ac).slice(0, 200));
  const liste = await api(u, '/oturumlar.json');
  kontrol('üye yalnız kendi screen\'ini görür', liste.oturumlar.length === 1 && liste.oturumlar[0].hedef.startsWith(UYE + ':'));
  await u.goto(TABAN + '/');
  await u.screenshot({path: CIKTI + '/2-uye-liste.png'});
  await u.goto(TABAN + '/k?ad=' + encodeURIComponent(ac.oturum.hedef));
  const cerceve = u.frameLocator('iframe');
  await bekle(2500);
  await u.click('iframe');
  await u.keyboard.type('id -un; ls /root; sudo -n true; echo BITTI\n');
  await bekle(2000);
  await u.screenshot({path: CIKTI + '/3-uye-terminal.png'});
  const ekran = await u.frames()[1].evaluate(() => {
    const t = window.term; if (!t) return '';
    const b = t.buffer.active; let s = '';
    for (let i = 0; i < b.length; i++) s += b.getLine(i).translateToString(true) + '\n';
    return s;
  }).catch(() => '');
  kontrol('terminal üyenin kullanıcısıyla çalışır', ekran.includes('\n' + UYE + '\n') || ekran.includes(UYE), ekran.slice(-300));
  kontrol('/root okunamaz', /Permission denied|izin/i.test(ekran));
  const yabanci = await api(u, '/oturum/kapat', {ad: 'baskasi'});
  kontrol('yöneticinin screen\'ini kapatamaz', yabanci.kod === 400);

  // ---- üyenin panosu ve sohbeti
  const k = await api(u, '/pano/kart', {baslik: 'Üyenin ilk işi', proje: 'genel', durum: 'sirada'});
  kontrol('üye kendi panosuna kart açar', k.tamam);
  const s = await api(u, '/sohbet/yeni', {ad: 'Üye sohbeti', mesaj: 'merhaba, bu bir deneme'});
  kontrol('üye sohbet açar (kendi evinde)', s.tamam && s.sohbet.dizin === '/home/' + UYE, JSON.stringify(s).slice(0, 200));
  const sid = s.sohbet.id;
  kontrol('sohbet turu biter', await kosul(async () => (await api(u, '/sohbet/s/' + sid)).durum !== 'calisiyor', 90000));
  await u.goto(TABAN + '/sohbet#' + sid);
  await bekle(1500);
  await u.screenshot({path: CIKTI + '/4-uye-sohbet.png'});
  kontrol('üyede de ajan simgesi var', await u.evaluate(() => typeof window.ajan.laf('dusun') === 'string'));
  await u.goto(TABAN + '/pano');
  await bekle(1200);
  await u.screenshot({path: CIKTI + '/5-uye-pano.png'});
  kontrol('üye panosunda hesap seçici yok', await u.locator('nav.hesap-sec').count() === 0);

  // ---- yönetici
  const a = JSON.parse(fs.readFileSync(AYAR, 'utf8')); a.totp.son_adim = -1; fs.writeFileSync(AYAR, JSON.stringify(a));
  const y = await (await tarayici.newContext({viewport: {width: 1280, height: 800}})).newPage();
  await y.goto(TABAN + '/');
  await y.fill('input[name=k]', 'yonetici'); await y.fill('input[name=s]', SIFRE); await y.fill('input[name=kod]', totp(ANAHTAR));
  await Promise.all([y.waitForURL(TABAN + '/sohbet'), y.click('button[type=submit]')]);
  const yl = await api(y, '/oturumlar.json');
  kontrol('yönetici üyenin screen\'ini görür', yl.oturumlar.some(o => o.hedef === ac.oturum.hedef));
  await y.screenshot({path: CIKTI + '/6-yonetici-liste.png'});
  await y.goto(TABAN + '/pano?hesap=' + UYE);
  await bekle(1200);
  kontrol('yönetici üyenin panosunu görür', (await y.textContent('main')).includes('Üyenin ilk işi'));
  await y.screenshot({path: CIKTI + '/7-yonetici-uye-pano.png'});
  await y.goto(TABAN + '/sohbet#' + sid);
  await bekle(1500);
  kontrol('yönetici üyenin sohbetini görür', (await y.textContent('body')).includes('merhaba, bu bir deneme'));
  await y.screenshot({path: CIKTI + '/8-yonetici-sohbet.png'});
  const ys = await api(y, '/sohbet/yeni', {ad: 'yönetici gizli'});
  const gor = await api(u, '/sohbet/s/' + ys.sohbet.id);
  kontrol('üye yöneticinin sohbetini açamaz', gor.kod === 400);
  await api(y, '/sohbet/s/' + ys.sohbet.id + '/sil', {});
  await api(u, '/sohbet/s/' + sid + '/sil', {});
  const kap = await api(y, '/oturum/kapat', {ad: ac.oturum.hedef});
  kontrol('yönetici üyenin screen\'ini kapatabilir', kap.tamam);
} finally {
  await tarayici.close();
}
const hata = sonuclar.filter(x => !x).length;
console.log(`\n${sonuclar.length - hata}/${sonuclar.length} kontrol geçti`);
process.exit(hata ? 1 : 0);
