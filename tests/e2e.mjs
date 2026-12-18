// Webkonsol uçtan uca tarayıcı testi (headless Chromium, playwright-core). tests/e2e.sh çalıştırır.
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, FARE_LOG, AYAR, CIKTI, OTURUM } = process.env;

const sonuclar = [];
function kontrol(ad, tamam, ek = '') {
  sonuclar.push(!!tamam);
  console.log(`${tamam ? 'TAMAM' : 'HATA '}  ${ad}${ek ? ' — ' + ek : ''}`);
}
const bekle = ms => new Promise(r => setTimeout(r, ms));
async function kosul(fn, sure = 5000) {
  const bas = Date.now();
  while (Date.now() - bas < sure) {
    try { if (await fn()) return true; } catch (e) { /* tekrar dene */ }
    await bekle(50);
  }
  return false;
}
function b32(s) {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bit = '';
  for (const c of s.replace(/=+$/, '')) bit += A.indexOf(c).toString(2).padStart(5, '0');
  const bayt = [];
  for (let i = 0; i + 8 <= bit.length; i += 8) bayt.push(parseInt(bit.slice(i, i + 8), 2));
  return Buffer.from(bayt);
}
function totp() {
  const b = Buffer.alloc(8);
  b.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 1000 / 30)));
  const h = crypto.createHmac('sha1', b32(ANAHTAR)).update(b).digest();
  const o = h[h.length - 1] & 15;
  return String((h.readUInt32BE(o) & 0x7fffffff) % 1e6).padStart(6, '0');
}
function adimiSifirla() {     // aynı kod ikinci kez geçmez; test girişlerinde son adımı geri al
  const a = JSON.parse(fs.readFileSync(AYAR, 'utf8'));
  a.totp.son_adim = -1;
  fs.writeFileSync(AYAR, JSON.stringify(a));
}
async function girisYap(sayfa) {
  adimiSifirla();
  await sayfa.goto(TABAN + '/');
  await sayfa.fill('input[name=k]', 'yonetici');
  await sayfa.fill('input[name=s]', SIFRE);
  await sayfa.fill('input[name=kod]', totp());
  await Promise.all([sayfa.waitForURL(TABAN + '/sohbet'), sayfa.click('button[type=submit]')]);
  await sayfa.goto(TABAN + '/oturumlar');
}
async function terminalMetni(cerceve) {
  return cerceve.evaluate(() => {
    const b = window.term.buffer.active, s = [];
    for (let i = 0; i < b.length; i++) { const l = b.getLine(i); if (l) s.push(l.translateToString(true)); }
    return s.join('\n');
  });
}
const fareLog = () => fs.readFileSync(FARE_LOG, 'utf8');
const girdi = () => { try { return fs.readFileSync(FARE_LOG + '.girdi', 'utf8'); } catch (e) { return ''; } };

const tarayici = await chromium.launch({ headless: true });
try {
  // 1) girişsiz erişim
  const yabanci = await tarayici.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: 'dark' });
  const yp = await yabanci.newPage();
  let r = await yp.request.get(TABAN + '/t/', { maxRedirects: 0 });
  kontrol('girişsiz /t/ → 401', r.status() === 401, String(r.status()));
  r = await yp.request.get(TABAN + '/', { maxRedirects: 0 });
  kontrol('girişsiz liste → giriş sayfası', r.status() === 303 && r.headers()['location'].endsWith('/giris'));
  kontrol('X-Robots-Tag: noindex', (r.headers()['x-robots-tag'] || '').includes('noindex'));
  await yp.goto(TABAN + '/giris');
  const wsAcildi = await yp.evaluate(url => new Promise(res => {
    const ws = new WebSocket(url, ['tty']);
    ws.onopen = () => res(true); ws.onerror = () => res(false); ws.onclose = () => res(false);
    setTimeout(() => res(false), 3000);
  }), TABAN.replace(/^http/, 'ws') + '/t/ws');
  kontrol('girişsiz WebSocket açılmaz', wsAcildi === false);
  await yp.screenshot({ path: `${CIKTI}/giris-koyu.png` });
  await yabanci.close();

  // 2) masaüstü: giriş → liste → terminal
  const ctx = await tarayici.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: 'dark',
    permissions: ['clipboard-read', 'clipboard-write'] });
  const sayfa = await ctx.newPage();
  const hatalar = [];
  sayfa.on('pageerror', e => hatalar.push('pageerror: ' + e.message));
  sayfa.on('console', m => { if (m.type() === 'error') hatalar.push('console: ' + m.text()); });
  await girisYap(sayfa);
  const satir = sayfa.locator('#oturumlar tr', { hasText: OTURUM });
  kontrol('listede test oturumu var', await satir.count() === 1);
  await sayfa.screenshot({ path: `${CIKTI}/liste-koyu.png` });

  const t0 = Date.now();
  await satir.locator('a').first().click();
  await sayfa.waitForURL(/\/k\?ad=/);
  const cerceve = await (await sayfa.waitForSelector('#terminal')).contentFrame();
  const hazir = await kosul(async () => (await terminalMetni(cerceve)).includes('FARE-TEST HAZIR'), 8000);
  const sure = Date.now() - t0;
  kontrol('terminal 2 sn içinde açıldı', hazir && sure < 2000, `${sure} ms`);
  kontrol('Türkçe karakterler doğru görünüyor', (await terminalMetni(cerceve)).includes('ğüşıöç ĞÜŞİÖÇ'));
  await bekle(1800);                                   // screen-baglan'ın Ctrl-L'i geçsin
  await sayfa.screenshot({ path: `${CIKTI}/terminal.png` });

  const g = await cerceve.evaluate(() => {
    const r = document.querySelector('.xterm-screen').getBoundingClientRect();
    return { x: r.left, y: r.top, w: r.width / term.cols, h: r.height / term.rows };
  });
  const kutu = await sayfa.locator('#terminal').boundingBox();
  const hucre = (c, s) => ({ x: kutu.x + g.x + (c - 0.5) * g.w, y: kutu.y + g.y + (s - 0.5) * g.h });

  // 3) tekerlek ve tek tık uygulamaya gider
  fs.writeFileSync(FARE_LOG, '');
  const orta = hucre(20, 6);
  await sayfa.mouse.move(orta.x, orta.y);
  await sayfa.mouse.wheel(0, -120);
  await bekle(150);
  await sayfa.mouse.wheel(0, 120);
  const tekerlek = await kosul(() => /TEKERLEK-YUKARI/.test(fareLog()) && /TEKERLEK-ASAGI/.test(fareLog()), 3000);
  kontrol('tekerlek uygulamaya iletildi', tekerlek, fareLog().trim().split('\n').slice(0, 4).join(' | '));
  fs.writeFileSync(FARE_LOG, '');
  await sayfa.mouse.click(orta.x, orta.y);
  const tik = await kosul(() => /TIK 20 6/.test(fareLog()), 3000);
  kontrol('tek tık uygulamaya iletildi', tik, fareLog().trim().split('\n').join(' | '));

  // 4) sürükle = seç, panoya kopyalanır
  fs.writeFileSync(FARE_LOG, '');
  // pencere büyüyünce screen içeriği aşağı kaydırır: seçilecek satırı ekrandan bul
  const satirNo = await cerceve.evaluate(() => {
    const b = window.term.buffer.active;
    for (let r = 0; r < window.term.rows; r++) {
      const l = b.getLine(b.viewportY + r);
      if (l && l.translateToString(true).includes('SECILECEK')) return r + 1;
    }
    return 0;
  });
  const bas = hucre(1, satirNo), son = hucre(22, satirNo);   // bitiş hücresinin ortası seçime girmez
  await sayfa.mouse.move(bas.x, bas.y);
  await sayfa.mouse.down();
  await sayfa.mouse.move((bas.x + son.x) / 2, son.y, { steps: 6 });
  await sayfa.mouse.move(son.x, son.y, { steps: 6 });
  await sayfa.mouse.up();
  const secim = await cerceve.evaluate(() => window.term.getSelection());
  kontrol('sürükleyince metin seçildi', secim.includes('SECILECEK-METIN-12345'), JSON.stringify(secim));
  const pano = await kosul(async () => (await sayfa.evaluate(() => navigator.clipboard.readText())).includes('SECILECEK'), 2000);
  kontrol('seçim panoya kopyalandı', pano);
  kontrol('sürüklerken uygulamaya tık gitmedi', !/TIK/.test(fareLog()), fareLog().trim());

  // 5) klavye: Türkçe metin uygulamaya ulaşır
  await sayfa.mouse.click(orta.x, orta.y);
  await sayfa.keyboard.type('merhaba ğüşİ');
  kontrol('klavye girdisi (Türkçe) uygulamaya ulaştı', await kosul(() => girdi().includes('merhaba ğüşİ'), 3000),
    JSON.stringify(girdi()));

  // 6) notlar: bir cihazda yazılan diğerinde görünür, Temizle tek tıkla silmez
  await sayfa.click('#notlar-ac');
  await sayfa.fill('#notlar-metin', 'e2e notu ğüş');
  await sayfa.press('#notlar-metin', 'Enter');
  await kosul(async () => (await sayfa.locator('#notlar-liste p').allTextContents()).includes('e2e notu ğüş'), 3000);
  await sayfa.screenshot({ path: `${CIKTI}/notlar.png` });
  await sayfa.keyboard.press('Escape');
  const ctx2 = await tarayici.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: 'light' });
  const sayfa2 = await ctx2.newPage();
  await girisYap(sayfa2);
  await sayfa2.screenshot({ path: `${CIKTI}/liste-acik.png` });
  await sayfa2.click('#notlar-ac');
  const gorundu = await kosul(async () => (await sayfa2.locator('#notlar-liste p').allTextContents()).includes('e2e notu ğüş'), 3000);
  kontrol('not diğer cihazda görünüyor', gorundu);
  await sayfa2.screenshot({ path: `${CIKTI}/notlar-acik.png` });
  await sayfa2.click('#notlar-temizle');
  const birTik = await sayfa2.locator('#notlar-temizle').textContent();
  // istek aracı Secure çerezi http'de göndermez: sayım tarayıcının içinden
  const notSayisi = async () => sayfa2.evaluate(u => fetch(u, {cache: 'no-store'}).then(r => r.json()).then(j => j.notlar.length),
    TABAN + '/notlar');
  kontrol('Temizle tek tıkla silmez', birTik.includes('Emin') && await notSayisi() === 1, birTik);
  await sayfa2.click('#notlar-temizle');
  kontrol('ikinci tıkla silindi', await kosul(async () => await notSayisi() === 0, 3000));
  await ctx2.close();

  // 6b) Webkonsol'dan oturum aç / kapat (ikinci tıkla onay)
  const yeniAd = 'konsol-yeni-' + Date.now().toString(36);
  await sayfa.goto(TABAN + '/oturumlar');
  await sayfa.click('#yeni-ac');
  await sayfa.fill('#yeni-form input[name=ad]', yeniAd);
  await sayfa.fill('#yeni-form input[name=dizin]', '/tmp');
  await Promise.all([sayfa.waitForURL(/\/k\?ad=/), sayfa.click('#yeni-form button[type=submit]')]);
  const yc = await (await sayfa.waitForSelector('#terminal')).contentFrame();
  kontrol('formdan açılan oturumun terminali açıldı', await kosul(async () => /[#$] *$/m.test(await terminalMetni(yc)), 8000));
  await sayfa.goto(TABAN + '/oturumlar');
  const yeniSatir = sayfa.locator('#oturumlar tr', { hasText: yeniAd });
  kontrol('yeni oturum listede', await yeniSatir.count() === 1);
  const kapatDugme = yeniSatir.locator('td.islem button');
  await yeniSatir.hover();
  await kapatDugme.click();
  const onayMetni = await kapatDugme.textContent();   // az önce bağlanıldıysa 'Bağlı ekran var, yine de kapat?'
  kontrol('Kapat tek tıkla kapatmaz', /Emin|yine de/.test(onayMetni) && await yeniSatir.count() === 1, onayMetni);
  await kapatDugme.click();
  kontrol('ikinci tıkla oturum kapandı', await kosul(async () => await sayfa.locator('#oturumlar tr', { hasText: yeniAd }).count() === 0, 4000));
  await sayfa.screenshot({ path: `${CIKTI}/liste-yeni-form.png` });

  // 7) mobil: sayfa kaydırması yok, terminal tam ekran, not paneli gizli
  const mobil = await tarayici.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: 'dark',
    isMobile: true, hasTouch: true });
  const mp = await mobil.newPage();
  await girisYap(mp);
  await mp.screenshot({ path: `${CIKTI}/mobil-liste.png` });
  await mp.goto(TABAN + '/k?ad=' + encodeURIComponent(OTURUM));
  const mc = await (await mp.waitForSelector('#terminal')).contentFrame();
  await kosul(async () => (await terminalMetni(mc)).includes('FARE-TEST'), 8000);
  const olcu = await mp.evaluate(() => ({
    kaydirma: document.documentElement.scrollHeight - innerHeight,
    alt: Math.round(document.getElementById('terminal').getBoundingClientRect().bottom), yukseklik: innerHeight,
    notlar: getComputedStyle(document.getElementById('notlar-ac')).display }));
  kontrol('mobilde sayfa kaydırması yok, terminal tam ekran', olcu.kaydirma <= 0 && Math.abs(olcu.alt - olcu.yukseklik) < 2,
    JSON.stringify(olcu));
  kontrol('mobilde not paneli gizli', olcu.notlar === 'none');
  await bekle(1200);
  await mp.screenshot({ path: `${CIKTI}/mobil-terminal.png` });
  await mobil.close();

  const csp = hatalar.filter(h => /Content Security Policy|pageerror/i.test(h));
  kontrol('sayfada CSP / JS hatası yok', csp.length === 0, csp.slice(0, 3).join(' | '));
  if (hatalar.length) console.log('bilgi: konsol iletileri:', hatalar.slice(0, 5).join(' | '));
  await ctx.close();
} finally {
  await tarayici.close();
}
const basarisiz = sonuclar.filter(x => !x).length;
console.log(`\n${sonuclar.length - basarisiz}/${sonuclar.length} kontrol geçti`);
process.exit(basarisiz ? 1 : 0);
