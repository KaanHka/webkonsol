// Bütün sayfaların ekran görüntüsü (tasarım denetimi). Kullanım: E2E_BETIK=tests/goruntu.mjs tests/e2e.sh <dizin>
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, AYAR, CIKTI, OTURUM } = process.env;
function totp() {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  const bit = [...ANAHTAR].map(c => A.indexOf(c).toString(2).padStart(5, '0')).join('');
  const bayt = []; for (let i = 0; i + 8 <= bit.length; i += 8) bayt.push(parseInt(bit.slice(i, i + 8), 2));
  const b = Buffer.alloc(8); b.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 1000 / 30)));
  const h = crypto.createHmac('sha1', Buffer.from(bayt)).update(b).digest();
  return String((h.readUInt32BE(h[h.length - 1] & 15) & 0x7fffffff) % 1e6).padStart(6, '0');
}
const tarayici = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ['--no-sandbox'] });
let hatali = 0;
try {
  const bag = await tarayici.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'dark' });
  const s = await bag.newPage();
  await s.goto(TABAN + '/giris'); await s.waitForTimeout(300); await s.screenshot({ path: `${CIKTI}/giris.png` });
  const a = JSON.parse(fs.readFileSync(AYAR, 'utf8')); a.totp.son_adim = -1; fs.writeFileSync(AYAR, JSON.stringify(a));
  await s.fill('input[name=k]', 'yonetici'); await s.fill('input[name=s]', SIFRE); await s.fill('input[name=kod]', totp());
  await Promise.all([s.waitForURL(/sohbet/), s.click('button[type=submit]')]);
  const post = (yol, g) => s.evaluate(async ([u, g]) => (await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(g) })).json(), [TABAN + yol, g]);
  const kartlar = [['web', 'Ödeme sağlayıcısı hangisi olsun?', 'karar', 'yuksek'], ['web', 'Giriş sayfasında yükleme hatası', 'yapiliyor', 'yuksek'], ['api', 'Sipariş uçlarına sayfalama ekle', 'yapiliyor', 'orta'],
    ['analiz', 'Haftalık rapora karşılaştırma sütunu', 'sirada', 'orta'], ['altyapi', 'Yedeklerin geri yüklenmesini dene', 'sirada', 'dusuk'], ['web', 'Arama kutusu Türkçe harfleri ayırt etmesin', 'test', 'orta'],
    ['api', 'Bildirimler iki kez gidiyor', 'test', 'yuksek'], ['altyapi', 'Sertifika yenilemesi', 'beklemede', 'orta'], ['web', 'Menüyü sola taşı', 'bitti', 'orta'], ['api', 'Hata kayıtlarını topla', 'bitti', 'orta']];
  for (const [proje, baslik, durum, oncelik] of kartlar) await post('/pano/kart', { proje, baslik, durum, oncelik, ozet: 'Örnek özet: ne istendiği bir cümleyle burada durur.', deneme: '1. Sayfayı aç\n2. Sonucu kontrol et', adres: '/sohbet', secenekler: ['Birinci yol', 'İkinci yol'] });
  await post('/rutinler/kaydet', { ad: 'Sabah kontrolü', metin: 'Sunucuların disk ve servis durumuna bak, sorun varsa yaz.', saat: '09:00', gunler: [0, 1, 2, 3, 4], dizin: '/tmp', acik: true });
  await post('/ayarlar/profiller', { profiller: [{ ad: 'Kod gözden geçirici', aciklama: 'Farkı okur, bulguları listeler', istem: 'Değişiklik yapma; hata ve güvenlik açığı ara.', model: 'sonnet', efor: '', izin: 'duzenlemesiz' }] });
  await post('/ayarlar/istemler', { istemler: [{ ad: 'log', metin: 'Son hata kayıtlarına bak, özetle' }] });
  const sayfalar = { sohbet: '/sohbet', pano: '/pano', 'pano-panel': '/pano#6', oturumlar: '/oturumlar', karsilastir: '/karsilastir', hafiza: '/hafiza', rutinler: '/rutinler', ayarlar: '/ayarlar', projeler: '/ayarlar#projeler', profiller: '/ayarlar#profiller', istemler: '/ayarlar#istemler', guvenlik: '/guvenlik', terminal: '/k?ad=' + OTURUM };
  const boylar = { genis: { viewport: { width: 1440, height: 900 }, colorScheme: 'dark' }, acik: { viewport: { width: 1440, height: 900 }, colorScheme: 'light' },
    orta: { viewport: { width: 900, height: 760 }, colorScheme: 'dark' }, mobil: { viewport: { width: 390, height: 780 }, colorScheme: 'dark', isMobile: true, hasTouch: true } };
  const durum = await bag.storageState();
  for (const [boy, ayar] of Object.entries(boylar)) {
    const p = await (await tarayici.newContext({ ...ayar, storageState: durum })).newPage();
    p.on('pageerror', e => { hatali++; console.log('HATA', boy, e.message); });
    for (const [ad, yol] of Object.entries(sayfalar)) {
      await p.goto('about:blank'); await p.goto(TABAN + yol); await p.waitForTimeout(700);
      if (ad === 'hafiza' && boy !== 'mobil') { await p.click('.hz-liste a:has-text("proje-ornek")'); await p.waitForTimeout(300); }
      const tasma = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      if (tasma > 0) { hatali++; console.log('HATA yana taşma', boy, ad, tasma); }
      await p.screenshot({ path: `${CIKTI}/${ad}-${boy}.png`, fullPage: boy === 'mobil' && ['ayarlar', 'guvenlik', 'rutinler'].includes(ad) });
    }
  }
} finally { await tarayici.close(); }
console.log(hatali ? `${hatali} sorun` : 'sorun yok');
process.exit(hatali ? 1 : 0);
