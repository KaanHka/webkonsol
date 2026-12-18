// Pano uçtan uca tarayıcı testi. tests/e2e.sh konsol testinden sonra aynı geçici sunucuyla çalıştırır.
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, AYAR, CIKTI, OTURUM } = process.env;

const sonuclar = [];
function kontrol(ad, tamam, ek = '') {
  sonuclar.push(!!tamam);
  console.log(`${tamam ? 'TAMAM' : 'HATA '}  ${ad}${ek ? ' — ' + ek : ''}`);
}
const bekle = ms => new Promise(r => setTimeout(r, ms));
async function kosul(fn, sure = 5000) {
  const bas = Date.now();
  while (Date.now() - bas < sure) {
    try { if (await fn()) return true; } catch (e) { /* tekrar */ }
    await bekle(60);
  }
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
  const a = JSON.parse(fs.readFileSync(AYAR, 'utf8'));
  a.totp.son_adim = -1;
  fs.writeFileSync(AYAR, JSON.stringify(a));
  await s.goto(TABAN + '/');
  await s.fill('input[name=k]', 'yonetici');
  await s.fill('input[name=s]', SIFRE);
  await s.fill('input[name=kod]', totp());
  await Promise.all([s.waitForURL(TABAN + '/sohbet'), s.click('button[type=submit]')]);
}
// istek aracı Secure çerezi http'de göndermez: API çağrıları sayfanın içinden
const api = (s, yol, govde) => s.evaluate(([u, g]) => fetch(u, g === null ? {cache: 'no-store'} :
  {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(g)}).then(r => r.json()), [TABAN + yol, govde ?? null]);
const kart = async (s, id) => (await api(s, '/pano/veri')).kartlar.find(k => k.id === id);
const panelAcik = s => s.evaluate(() => document.getElementById('panel').getAttribute('aria-hidden') === 'false');

const ACIKLAMA = 'Ne: Deneme kartının açıklaması, birkaç satırlık bir metin.\nNeden önemli: Bölüm başlıklarının doğru ayrıldığını görmek için.\n' +
  'Şu anki durum: Test sırasında oluşturuldu.\nSenden beklenen: Bir seçenek seç.\nTeknik not: tests/e2e_pano.mjs';
const TOHUM = [
  {proje: 'web', baslik: 'Deneme: karar bekleyen yüksek öncelikli kart', ozet: 'Kısa özet satırı.', durum: 'karar',
    oncelik: 'yuksek', oturum: OTURUM, secenekler: ['Birinci seçenek', 'İkinci seçenek'], aciklama: ACIKLAMA},
  {proje: 'api', baslik: 'Deneme: karar bekleyen düşük öncelikli kart', durum: 'karar', oncelik: 'dusuk'},
  {proje: 'web', baslik: 'Deneme: yapılıyor sütunundaki kart, başlığı iki satıra taşacak kadar uzun', durum: 'yapiliyor',
    oturum: OTURUM},
  {proje: 'analiz', baslik: 'Deneme: sıradaki kart', durum: 'sirada'},
  {proje: 'api', baslik: 'Deneme: testteki kart', durum: 'test', oncelik: 'yuksek'},
  {proje: 'web', baslik: 'Deneme: biten kart', durum: 'bitti', oncelik: 'dusuk'},
];

const tarayici = await chromium.launch({ headless: true });
try {
  const ctx = await tarayici.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'dark' });
  const s = await ctx.newPage();
  const hatalar = [];
  s.on('pageerror', e => hatalar.push('pageerror: ' + e.message));
  s.on('console', m => { if (m.type() === 'error') hatalar.push('console: ' + m.text()); });
  await girisYap(s);
  kontrol('üst çubukta Pano bağlantısı var', await s.locator('header.ust a', { hasText: 'Pano' }).count() === 1);
  await s.goto(TABAN + '/pano');
  await s.locator('#icerik .bos', { hasNotText: 'Yükleniyor' }).waitFor();
  kontrol('boş pano mesajı', (await s.textContent('#icerik')).includes('Henüz kart yok'));

  for (const t of TOHUM) await api(s, '/pano/kart', t);
  await s.reload();
  await s.waitForSelector('.sutunlar');
  const sayilar = await s.$$eval('.sutun', l => l.map(x => x.dataset.durum + ':' + x.querySelectorAll('.kart').length).join(' '));
  kontrol('sütunlar ve sayılar', sayilar === 'karar:2 yapiliyor:1 sirada:1 test:1 beklemede:0 bitti:1', sayilar);
  const ilk = await s.$eval('.sutun[data-durum=karar] .kart .b', e => e.textContent);
  kontrol('yüksek öncelik üstte', ilk.includes('yüksek'), ilk);
  await s.screenshot({ path: `${CIKTI}/pano-koyu.png` });

  // yeni kart
  await s.click('#yeni-kart');
  await s.fill('#panel-govde input[name=baslik]', 'E2E kartı');
  await s.selectOption('#panel-govde select[name=proje]', 'web');
  await s.selectOption('#panel-govde select[name=durum]', 'karar');
  await s.fill('#panel-govde textarea[name=secenekler]', 'Evet\nHayır');
  await s.fill('#panel-govde textarea[name=aciklama]', ACIKLAMA);
  await s.click('#panel-govde button[type=submit]');
  const yeniVar = await kosul(async () => (await s.textContent('#panel-ust')).includes('#7'), 3000);
  kontrol('yeni kart eklendi, panel kartı gösteriyor', yeniVar);
  kontrol('açıklama bölümlere ayrıldı', (await s.$$eval('#panel-govde .bolum h3', l => l.map(x => x.textContent))).join('|')
    .includes('Ne|Neden önemli|Şu anki durum|Senden beklenen|Teknik not / kaynak'));
  await s.screenshot({ path: `${CIKTI}/pano-panel.png` });

  // karar: ilk tık onay ister, ikinci tık kaydeder
  const secenek = s.locator('#panel-govde .secenek', { hasText: 'Evet' });
  await secenek.click();
  kontrol('karar ilk tıkla yazılmaz', (await secenek.textContent()).includes('Emin misin') && (await kart(s, 7)).durum === 'karar');
  await secenek.click();
  kontrol('ikinci tıkla karar yazıldı, kart sıraya geçti', await kosul(async () => (await kart(s, 7)).durum === 'sirada', 3000));
  kontrol('panelde verilen karar görünüyor', await kosul(async () => (await s.textContent('#panel-govde')).includes('Verilen karar'), 2000));

  // not ekle / sil
  await s.fill('#panel-govde textarea[aria-label="Not ekle"]', 'e2e notu');
  await s.press('#panel-govde textarea[aria-label="Not ekle"]', 'Enter');
  kontrol('not eklendi', await kosul(async () => (await kart(s, 7)).notlar.length === 1, 3000));
  await kosul(async () => await s.locator('#panel-govde .not-sil').count() === 1, 2000);
  await s.click('#panel-govde .not-sil');
  kontrol('not tek tıkla silinmez', (await kart(s, 7)).notlar.length === 1);
  await s.click('#panel-govde .not-sil');
  kontrol('ikinci tıkla not silindi', await kosul(async () => (await kart(s, 7)).notlar.length === 0, 3000));

  // kaydedilmemiş değişiklik: Esc kapatmaz, tazeleme paneli ezmez
  await s.fill('#panel-govde textarea[aria-label="Not ekle"]', 'yazılıyor, kaydedilmedi');
  await s.keyboard.press('Escape');
  kontrol('kirliyken Esc paneli kapatmaz', await panelAcik(s));
  await api(s, '/pano/kart', { id: 4, baslik: 'Deneme: dışarıdan değişen başlık' });
  const tazelendi = await kosul(async () => (await s.textContent('.sutunlar')).includes('dışarıdan değişen'), 20000);
  kontrol('15 sn tazeleme panoyu güncelledi', tazelendi);
  kontrol('tazeleme paneldeki yazıyı ezmedi',
    await s.inputValue('#panel-govde textarea[aria-label="Not ekle"]') === 'yazılıyor, kaydedilmedi');
  const kapat = s.locator('#panel-ust button', { hasText: 'Kapat' });
  await kapat.click();
  kontrol('kirliyken Kapat onay ister', await panelAcik(s));
  await s.locator('#panel-ust button.uyari').click();
  kontrol('ikinci tıkla panel kapandı', !(await panelAcik(s)));

  // sürükle-bırak
  await s.dragAndDrop('.kart[data-id="7"]', '.sutun[data-durum=yapiliyor] .sutun-govde');
  kontrol('sürükle-bırak durumu değiştirdi', await kosul(async () => (await kart(s, 7)).durum === 'yapiliyor', 3000));

  // arama, tablo, sekmeler
  await s.fill('#ara', 'dışarıdan');
  await bekle(250);
  kontrol('arama süzüyor', await s.locator('.kart').count() === 1);
  await s.click('.gorunum button[data-gorunum=tablo]');
  kontrol('tablo görünümü', await s.locator('table.pano-tablo tbody tr').count() === 1);
  await s.fill('#ara', '');
  await bekle(250);
  kontrol('tabloda bütün kartlar', await s.locator('table.pano-tablo tbody tr').count() === 7);
  await s.screenshot({ path: `${CIKTI}/pano-tablo.png` });
  await s.click('.gorunum button[data-gorunum=pano]');
  await s.click('.sekme.karar-sekmesi');
  kontrol('Karar bekleyenler sekmesi', await s.locator('.sutun').count() === 1 && await s.locator('.kart').count() === 2);
  await s.click('.sekme', { hasText: 'API' }).catch(() => {});
  await s.locator('.sekme', { hasText: 'API' }).click();
  const projeler = await s.$$eval('.kart .b', l => l.length);
  kontrol('proje sekmesi süzüyor', projeler === 2, String(projeler));
  await s.locator('.sekme', { hasText: 'Tümü' }).click();

  // kart silme: ikinci tıkla
  await s.click('.kart[data-id="2"]');
  const sil = s.locator('#panel-govde button', { hasText: 'Kartı sil' });
  await sil.click();
  kontrol('kart tek tıkla silinmez', !!(await kart(s, 2)));
  await s.locator('#panel-govde .sil-bolumu button').click();
  kontrol('ikinci tıkla kart silindi', await kosul(async () => !(await kart(s, 2)), 3000));
  kontrol('silinince panel kapandı', await kosul(async () => !(await panelAcik(s)), 2000));

  // açık tema görüntüsü
  const acik = await tarayici.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'light' });
  const sa = await acik.newPage();
  await girisYap(sa);
  await sa.goto(TABAN + '/pano#1');
  await sa.waitForSelector('#panel.acik');
  await bekle(300);
  await sa.screenshot({ path: `${CIKTI}/pano-acik-panel.png` });
  await acik.close();

  // mobil: yatay sütunlar, sayfa taşmaz, panel tam genişlik, durum seçimiyle değişir
  const mobil = await tarayici.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true,
    hasTouch: true, colorScheme: 'dark' });
  const m = await mobil.newPage();
  await girisYap(m);
  await m.goto(TABAN + '/pano');
  await m.waitForSelector('.sutunlar');
  const olcu = await m.evaluate(() => ({ sayfa: document.documentElement.scrollWidth - innerWidth,
    sutunlar: getComputedStyle(document.querySelector('.sutunlar')).overflowX,
    surukle: document.querySelector('.kart').getAttribute('draggable') }));
  kontrol('mobilde sayfa yana taşmıyor, sütunlar kayıyor, sürükleme kapalı',
    olcu.sayfa <= 0 && olcu.sutunlar === 'auto' && olcu.surukle === null, JSON.stringify(olcu));
  await m.screenshot({ path: `${CIKTI}/pano-mobil.png` });
  await m.click('.kart[data-id="4"]');
  await m.waitForSelector('#panel.acik');
  await bekle(250);
  const genislik = await m.evaluate(() => Math.round(document.getElementById('panel').getBoundingClientRect().width));
  kontrol('mobilde panel tam genişlik', genislik === 390, String(genislik));
  await m.selectOption('#panel-govde select[aria-label=Durum]', 'test');
  kontrol('mobilde durum seçimiyle değişti', await kosul(async () => (await kart(m, 4)).durum === 'test', 3000));
  await m.screenshot({ path: `${CIKTI}/pano-mobil-panel.png` });
  await mobil.close();

  kontrol('Pano sayfasında JS/CSP hatası yok', hatalar.length === 0, hatalar.slice(0, 3).join(' | '));
  await ctx.close();
} finally {
  await tarayici.close();
}
const basarisiz = sonuclar.filter(x => !x).length;
console.log(`\nPano: ${sonuclar.length - basarisiz}/${sonuclar.length} kontrol geçti`);
process.exit(basarisiz ? 1 : 0);
