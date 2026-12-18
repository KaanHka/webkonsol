// Ana ekran uygulaması ve bildirim testi (tests/e2e.sh çalıştırır). Push sunucusu taklit, service worker gerçek.
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, AYAR, CIKTI } = process.env;

const sonuclar = [];
function kontrol(ad, tamam, ek = '') { sonuclar.push(!!tamam); console.log(`${tamam ? 'TAMAM' : 'HATA '}  ${ad}${ek ? ' — ' + ek : ''}`); }
const bekle = ms => new Promise(r => setTimeout(r, ms));
async function kosul(fn, sure = 5000) {
  const bas = Date.now();
  while (Date.now() - bas < sure) { try { if (await fn()) return true; } catch (e) { /* tekrar */ } await bekle(60); }
  return false;
}
function totp() {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bit = '';
  for (const c of ANAHTAR) bit += A.indexOf(c).toString(2).padStart(5, '0');
  const bayt = [];
  for (let i = 0; i + 8 <= bit.length; i += 8) bayt.push(parseInt(bit.slice(i, i + 8), 2));
  const b = Buffer.alloc(8);
  b.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 1000 / 30)));
  const h = crypto.createHmac('sha1', Buffer.from(bayt)).update(b).digest();
  return String((h.readUInt32BE(h[h.length - 1] & 15) & 0x7fffffff) % 1e6).padStart(6, '0');
}
async function girisYap(s) {
  const a = JSON.parse(fs.readFileSync(AYAR, 'utf8')); a.totp.son_adim = -1; fs.writeFileSync(AYAR, JSON.stringify(a));
  await s.goto(TABAN + '/');
  await s.fill('input[name=k]', 'yonetici'); await s.fill('input[name=s]', SIFRE); await s.fill('input[name=kod]', totp());
  await Promise.all([s.waitForURL(TABAN + '/sohbet'), s.click('button[type=submit]')]);
}

const tarayici = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chromium' }), args: ['--no-sandbox'] });
try {
  const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1';
  const ac = async uygulama => {
    const bag = await tarayici.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: 'dark', userAgent: IPHONE });
    await bag.grantPermissions(['notifications'], { origin: new URL(TABAN).origin });
    await bag.addInitScript(uygulama => {
      if (uygulama) Object.defineProperty(navigator, 'standalone', { value: true });
      let abone = null;                                   // FCM'ye çıkma: abonelik taklidi
      PushManager.prototype.getSubscription = async () => abone;
      PushManager.prototype.subscribe = async o => {
        if (new Uint8Array(o.applicationServerKey).length !== 65) throw new Error('anahtar yanlış');
        return abone = { unsubscribe: async () => { abone = null; return true; }, toJSON: () => ({ endpoint: 'https://web.push.apple.com/e2e-yok',
          keys: { p256dh: 'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4', auth: 'BTBZMqHH6r4Tts7J_aSIgg' } }) };
      };
    }, uygulama);
    const s = await bag.newPage(); await girisYap(s); return s;
  };
  const tarama = await ac(false);
  await tarama.goto(TABAN + '/ayarlar#telefon');
  kontrol('Safari: ekleme adımları var, aç düğmesi yok', await kosul(async () => await tarama.locator('#telefon-ekle').isVisible()
    && await tarama.locator('#telefon-ac').isHidden() && (await tarama.textContent('#telefon-durum')).includes('ana ekrandaki')));
  await tarama.screenshot({ path: `${CIKTI}/telefon-safari.png` });

  const s = await ac(true), hatalar = [];
  s.on('pageerror', e => hatalar.push(e.message)); s.on('console', m => { if (/Content Security|Refused/.test(m.text())) hatalar.push(m.text()); });
  await s.goto(TABAN + '/ayarlar#telefon');
  kontrol('uygulama: aç düğmesi', await kosul(async () => await s.locator('#telefon-ac').isVisible() && await s.locator('#telefon-ekle').isHidden()));
  const cdp = await s.context().newCDPSession(s);
  const { data, errors } = await cdp.send('Page.getAppManifest');
  kontrol('manifest geçerli', !errors.length && JSON.parse(data).display === 'standalone', JSON.stringify(errors));
  await s.click('#telefon-ac');
  kontrol('bildirim açıldı', await kosul(async () => (await s.textContent('#telefon-durum')) === 'Bu cihazda bildirimler açık.'), await s.textContent('#ayar-hata'));
  kontrol('cihaz listede', (await s.textContent('#telefon-cihazlar')).includes('iPhone · uygulama (bu cihaz)'));
  await s.screenshot({ path: `${CIKTI}/telefon-uygulama.png` });

  // gerçek service worker'a push: bildirim görünür
  let kayit = ''; cdp.on('ServiceWorker.workerRegistrationUpdated', e => { for (const r of e.registrations) kayit = r.registrationId; });
  await cdp.send('ServiceWorker.enable'); await kosul(() => kayit);
  await cdp.send('ServiceWorker.deliverPushMessage', { origin: new URL(TABAN).origin, registrationId: kayit,
    data: JSON.stringify({ baslik: 'Deneme işi', metin: 'bitti', yol: '/pano#3', etiket: 'kart-3' }) });
  const bildirimler = () => s.evaluate(async () => (await (await navigator.serviceWorker.ready).getNotifications()).map(b => [b.title, b.body, b.data.yol]));
  kontrol('bildirim gösterildi', await kosul(async () => JSON.stringify(await bildirimler()) === '[["Deneme işi","bitti","/pano#3"]]'), JSON.stringify(await bildirimler()));
  const sw = s.context().serviceWorkers()[0];
  await sw.evaluate(async () => {                        // dokunma: açık pencere doğru sayfaya gider (headless'ta odak izni yok)
    WindowClient.prototype.focus = async function () { return this; };
    const b = (await self.registration.getNotifications())[0];
    self.dispatchEvent(new NotificationEvent('notificationclick', { notification: b }));
  });
  kontrol('dokununca kart açılır', await kosul(() => s.url().startsWith(TABAN + '/pano')), s.url());

  // ekrandaki sohbet sunucuya bildirilir
  const istekler = [], kodlar = [];
  await s.exposeFunction('bakisKaydet', m => istekler.push(JSON.parse(m)));
  await s.addInitScript(() => { const asil = navigator.sendBeacon.bind(navigator); navigator.sendBeacon = (u, b) => { b.text().then(window.bakisKaydet); return asil(u, b); }; });
  s.on('response', r => { if (r.url().endsWith('/bildirim/bakis')) kodlar.push(r.status()); });
  await s.goto(TABAN + '/sohbet');
  await s.fill('#metin', 'selam araçsız'); await s.click('#gonder');
  kontrol('bakılan sohbet haber verildi', await kosul(() => istekler.some(x => x.gorunur && /^[0-9a-f]{8}$/.test(x.sohbet)) && kodlar[0] === 200, 8000), JSON.stringify([istekler, kodlar]));
  kontrol('yazma alanı yakınlaştırmaz', await s.evaluate(() => getComputedStyle(document.getElementById('metin')).fontSize) === '16px');

  // karar bildirimi: tam ekran karar, vazgeçme payı, gönderim
  const post = (yol, g) => s.evaluate(([u, v]) => fetch(u, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(v)}).then(r => r.json()), [TABAN + yol, g]);
  const kartOku = id => s.evaluate(([u, i]) => fetch(u).then(r => r.json()).then(j => j.kartlar.find(k => k.id === i)), [TABAN + '/pano/veri', id]);
  const kr = (await post('/pano/kart', {proje: 'web', baslik: 'Yedek ne zaman alınsın?', durum: 'karar', secenekler: ['Gece', 'Sabah']})).kart.id;
  kontrol('ajan simgesi araca göre durum metni verir', await s.evaluate(() => [['Bash', 'Komut'], ['Edit', 'Dosya düzen'], ['Grep', 'Dosyalar'], ['WebSearch', 'Web']]
    .every(([arac, m]) => window.ajan.laf(window.ajan.is(arac)).startsWith(m))));
  kontrol('karşılama başlığı sabit', (await s.textContent('#ilk-baslik')) === 'Ne üzerinde çalışalım?');
  await s.goto(TABAN + '/karar?k=' + kr);
  const boy = await s.locator('#kr-sec button').first().boundingBox();
  kontrol('karar düğmeleri büyük', boy.height >= 56 && boy.width > 300, JSON.stringify(boy));
  await s.click('#kr-sec button >> nth=0'); await s.click('text=Vazgeç'); await bekle(4500);
  kontrol('vazgeçince karar gitmez', (await kartOku(kr)).durum === 'karar' && await s.isVisible('#kr-sec'));
  await s.click('#kr-sec button >> nth=1');
  kontrol('karar kaydedildi ve iletildi', await kosul(async () => { const k = await kartOku(kr); return k.karar === 'Sabah' && k.durum !== 'karar'; }, 9000));
  kontrol('sohbete bağlantı', await kosul(() => s.isVisible('.kr-sonuc a:has-text("Sohbete git")')));
  kontrol('karar ekranı taşmaz', await s.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

  await s.goto(TABAN + '/ayarlar#telefon');
  await kosul(async () => (await s.locator('#telefon-cihazlar li .metin-dugme').count()) === 1);
  await s.click('#telefon-cihazlar li .metin-dugme');
  kontrol('cihaz kaldırıldı', await kosul(async () => (await s.textContent('#telefon-cihazlar')).includes('Kayıtlı cihaz yok')));
  kontrol('sayfa hatası yok', hatalar.length === 0, hatalar.join(' | '));
} finally { await tarayici.close(); }
const ok = sonuclar.filter(Boolean).length;
console.log(`telefon: ${ok}/${sonuclar.length}`);
if (ok !== sonuclar.length) process.exit(1);
