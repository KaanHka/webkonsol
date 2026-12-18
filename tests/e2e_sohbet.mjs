// Sohbet sayfası uçtan uca testi (sahte claude ile). tests/e2e.sh çalıştırır.
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';
import { execFileSync } from 'child_process';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, AYAR, CIKTI } = process.env;

const sonuclar = [];
function kontrol(ad, tamam, ek = '') {
  sonuclar.push(!!tamam);
  console.log(`${tamam ? 'TAMAM' : 'HATA '}  ${ad}${ek ? ' — ' + ek : ''}`);
}
const bekle = ms => new Promise(r => setTimeout(r, ms));
async function kosul(fn, sure = 6000) {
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
const api = (s, yol, govde) => s.evaluate(([u, g]) => fetch(u, g === null ? {cache: 'no-store'} :
  {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(g)}).then(r => r.json()), [TABAN + yol, govde ?? null]);

const tarayici = await chromium.launch({ headless: true });
try {
  const ctx = await tarayici.newContext({ viewport: { width: 1360, height: 860 }, colorScheme: 'dark' });
  const s = await ctx.newPage();
  const hatalar = [];
  s.on('pageerror', e => hatalar.push('pageerror: ' + e.message));
  s.on('console', m => { if (m.type() === 'error' && !m.text().includes('beforeunload')) hatalar.push('console: ' + m.text()); });
  await girisYap(s);
  kontrol('üst çubukta Sohbet bağlantısı', await s.locator('header.ust a', { hasText: 'Sohbet' }).count() === 1);
  await s.goto(TABAN + '/sohbet');
  kontrol('boş durum', await kosul(async () => !(await s.locator('#liste-bos').isHidden())));
  kontrol('karşılamada ajan boşta', await kosul(() => s.evaluate(() => document.getElementById('ajan').classList.contains('bosta'))));

  // yeni sohbet + mesaj + akış
  await s.click('#yeni-ac');
  await s.click('#ilk-secenek');
  await s.fill('#yeni-form input[name=ad]', 'E2E sohbet');
  await s.fill('#yeni-form input[name=dizin]', '/tmp');
  await s.click('#yeni-form button[type=submit]');
  kontrol('yeni sohbet seçildi', await kosul(async () => (await s.textContent('#s-ad')) === 'E2E sohbet'));
  await s.fill('#metin', 'selam claude');
  await s.press('#metin', 'Enter');
  kontrol('kullanıcı mesajı görünüyor', await kosul(async () => (await s.locator('.m-kullanici').allTextContents()).some(t => t.includes('selam claude'))));
  kontrol('yanıt aktı (Merhaba)', await kosul(async () => (await s.locator('.m-claude').allTextContents()).some(t => t.includes('Merhaba'))));
  kontrol('araç satırı', await kosul(async () => (await s.locator('.m-arac summary').allTextContents()).some(t => t.includes('Bash') && t.includes('ls /tmp'))));
  kontrol('son yanıt markdown ile', await kosul(async () => await s.locator('.m-claude strong', { hasText: 'iki' }).count() === 1));
  kontrol('bitince gönder düğmesi açık', await kosul(async () => !(await s.isDisabled('#gonder'))));
  await s.click('.m-arac summary');
  kontrol('araç sonucu açılıyor', (await s.textContent('.m-arac pre')).includes('dosya1'));
  await s.screenshot({ path: `${CIKTI}/sohbet-koyu.png` });

  // canlı evre: "Ajan düşünüyor" → yazıyor → alt ajan; alt ajanın adımları Agent satırında
  await s.fill('#metin', 'düşün araçsız alt ajan yavaş');
  await s.press('#metin', 'Enter');
  kontrol('evre: Ajan düşünüyor', await kosul(async () => !(await s.locator('#evre').isHidden()) && (await s.textContent('#evre-yazi')) === 'Düşünüyor…'));
  kontrol('küçük ajan düşünüyor', await s.locator('#evre-isaret .ajan.dusun').count() === 1);
  kontrol('üst çubukta da evre', (await s.textContent('#s-durum')).includes('Ajan düşünüyor'));
  await s.screenshot({ path: `${CIKTI}/sohbet-dusunuyor.png` });
  kontrol('evre: Alt ajan çalışıyor, son adım görünüyor', await kosul(async () => (await s.textContent('#s-durum')).includes('Alt ajan çalışıyor')
    && (await s.locator('.m-arac.ajan .alt-son').count()) === 1));
  await s.screenshot({ path: `${CIKTI}/sohbet-alt-ajan.png` });
  kontrol('alt ajan bitti: 2 adım, evre gizli', await kosul(async () => (await s.locator('.m-arac.ajan .alt-adimlar li').count()) === 2
    && (await s.locator('#evre').isHidden()) && (await s.locator('.m-arac.ajan .alt-son').count()) === 0));
  kontrol('bitince ajan kutluyor, sonra kalkıyor', await kosul(async () => await s.locator('.evre-son .ajan.kutla').count() === 1)
    && await kosul(async () => await s.locator('.evre-son').count() === 0));
  kontrol('alt ajan metni ana yanıta karışmadı', !(await s.locator('.m-claude').allTextContents()).some(t => t.includes('alt ajan metni')));
  kontrol('ajanın sırası başlıklı', (await s.locator('.m-kim').count()) >= 2);

  // aynı anda iki alt ajan: üstte özet, evrede sayı, her biri kendi kartında
  await s.fill('#metin', 'iki alt ajan yavaş araçsız');
  await s.press('#metin', 'Enter');
  kontrol('iki alt ajan için iki küçük ajan', await kosul(async () => await s.locator('#evre-isaret .ajan.calis').count() === 2));
  kontrol('evre: 2 alt ajan çalışıyor', await kosul(async () => (await s.textContent('#s-durum')).includes('2 alt ajan çalışıyor') && /^2 /.test(await s.textContent('#evre-yazi'))));
  kontrol('alt ajan özeti: 2 alt ajan · 2 çalışıyor', (await s.locator('.alt-ozet').last().textContent()) === '2 alt ajan · 2 çalışıyor');
  kontrol('her alt ajan ne yaptığıyla', (await s.locator('.m-arac.ajan .alt-is').allTextContents()).slice(-2).join('|') === 'Dosyaları tara|Logları incele');
  await s.screenshot({ path: `${CIKTI}/sohbet-iki-alt-ajan.png` });
  kontrol('ikisi de bitti: özet "hepsi bitti"', await kosul(async () => (await s.locator('#evre').isHidden())
    && (await s.locator('.alt-ozet').last().textContent()) === '2 alt ajan · hepsi bitti'));
  await s.locator('.m-arac.ajan summary').last().click();
  await s.screenshot({ path: `${CIKTI}/sohbet-iki-alt-ajan-bitti.png` });

  // çalışırken yazılanlar sıraya girer
  const sirada = () => s.locator('#sira-liste li .yazi').allTextContents();
  await s.fill('#metin', 'yavaş araçsız iş');
  await s.press('#metin', 'Enter');
  await kosul(async () => !(await s.locator('#durdur').isHidden()));
  for (const x of ['sıradaki bir', 'vazgeçilecek', 'sıradaki iki']) { await s.fill('#metin', x); await s.press('#metin', 'Enter'); }
  kontrol('çalışırken yazılanlar sırada', await kosul(async () => (await sirada()).length === 3), (await sirada()).join(' | '));
  await s.screenshot({ path: `${CIKTI}/sohbet-sira.png` });
  await s.locator('#sira-liste li', { hasText: 'vazgeçilecek' }).getByRole('button', { name: 'Çıkar' }).click();
  kontrol('sıradan çıkarıldı', await kosul(async () => !(await sirada()).includes('vazgeçilecek')));
  kontrol('sıradakiler okundu, sıra boşaldı', await kosul(async () => (await s.locator('#sira').isHidden()) && (await s.locator('#durdur').isHidden())));
  const yazilan = await s.locator('.m-kullanici').allTextContents();
  kontrol('konuşmada doğru sırayla', JSON.stringify(yazilan.slice(3)) === JSON.stringify(['yavaş araçsız iş', 'sıradaki bir', 'sıradaki iki']), yazilan.join(' | '));
  kontrol('canlı imleç ve evre kalıntısı yok', await s.locator('.imlec').count() === 0 && await s.locator('#evre').isHidden());

  // durdur: okunmamış mesaj yazma alanına döner
  await s.fill('#metin', 'uyu biraz');
  await s.press('#metin', 'Enter');
  kontrol('çalışırken Durdur görünür', await kosul(async () => !(await s.locator('#durdur').isHidden())));
  await s.fill('#metin', 'geri dönecek');
  await s.press('#metin', 'Enter');
  await kosul(async () => (await sirada()).length === 1);
  await s.click('#durdur');
  kontrol('durdurunca okunmamış mesaj geri geldi', await kosul(async () => (await s.inputValue('#metin')) === 'geri dönecek' && (await s.locator('#sira').isHidden())));
  kontrol('durdurulunca not düştü', await kosul(async () => (await s.locator('.m-sistem').allTextContents()).some(t => t.includes('durduruldu'))));

  // hemen gönder: Shift+Enter süren işi keser, sıranın önüne geçer
  const kullanici = () => s.locator('.m-kullanici').allTextContents();
  const bosta = () => kosul(async () => (await s.locator('#durdur').isHidden()) && (await s.locator('#sira').isHidden()), 9000);
  await bosta();
  await s.fill('#metin', 'uyu uzun');
  await s.press('#metin', 'Enter');
  await kosul(async () => !(await s.locator('#hemen').isHidden()));
  for (const x of ['bekleyen A araçsız', 'bekleyen B araçsız']) { await s.fill('#metin', x); await s.press('#metin', 'Enter'); }
  await kosul(async () => (await sirada()).length === 2);
  await s.press('#metin', 'ArrowUp');
  kontrol('yukarı ok sıradaki son mesajı düzenlemeye aldı', await kosul(async () => (await s.inputValue('#metin')) === 'bekleyen B araçsız' && (await sirada()).length === 1));
  await s.fill('#metin', 'ilk satır');
  await s.press('#metin', 'Control+Enter');
  await s.keyboard.type('acil araçsız');
  kontrol('Ctrl+Enter yeni satır', (await s.inputValue('#metin')) === 'ilk satır\nacil araçsız');
  await s.press('#metin', 'Shift+Enter');
  await bosta();
  const son3 = (await kullanici()).slice(-3);
  kontrol('Shift+Enter beklemeden gönderdi, sıradaki kaybolmadı', JSON.stringify(son3) === JSON.stringify(['uyu uzun', 'ilk satır\nacil araçsız', 'bekleyen A araçsız']), son3.join(' | '));
  kontrol('kesildi notu', (await s.locator('.m-sistem').allTextContents()).some(t => t.includes('yarıda kesildi')));

  // canlı süre sayacı: üstte, çalışan komutta ve listede; yenileyince kaldığı yerden; bitince "sürdü"
  await s.fill('#metin', 'uzun komut');
  await s.press('#metin', 'Enter');
  const sn = async sec => parseInt(await s.locator(sec).last().textContent(), 10);
  kontrol('süre sayıyor', await kosul(async () => (await sn('#s-durum .gecen')) >= 1 && (await sn('.m-arac .sure[data-bas]')) >= 1), await s.textContent('#s-durum'));
  await s.screenshot({ path: `${CIKTI}/sohbet-sure.png` });
  await s.reload();
  kontrol('yenileyince süre baştan başlamıyor', await kosul(async () => (await sn('#s-durum .gecen')) >= 2 && (await s.locator('.soh [data-bas]').count()) === 1
    && (await s.locator('.m-arac .sure[data-bas]').count()) === 1), await s.textContent('#s-durum'));
  await bosta();
  kontrol('bitince toplam süre yazıyor, sayaç duruyor', /^[4-6] sn sürdü$/.test(await s.locator('.m-sure').last().textContent()) && (await s.locator('[data-bas]:not(.zaman)').count()) === 0,
    await s.locator('.m-sure').last().textContent());
  await s.locator('.m-sar').last().hover();
  await s.locator('.m-sar').last().getByRole('button', { name: /Geri al|Emin|Bu mesaj/ }).click();
  await s.locator('.m-sar').last().getByRole('button', { name: /Geri al|Emin|Bu mesaj/ }).click();
  await kosul(async () => (await s.inputValue('#metin')) === 'uzun komut');
  await s.fill('#metin', '');

  // geri al: ikinci tıkla konuşma kısalır, metin yazma alanına döner
  const once = (await kullanici()).length;
  const geri = s.locator('.m-sar').last().getByRole('button', { name: /Geri al|Emin|Bu mesaj/ });
  await s.locator('.m-sar').last().hover();
  await geri.click();
  kontrol('Geri al tek tıkla silmez', (await kullanici()).length === once && (await geri.textContent()).includes('Tekrar tıkla'));
  await s.screenshot({ path: `${CIKTI}/sohbet-geri-al.png` });
  await geri.click();
  kontrol('geri alındı, metin yazma alanında', await kosul(async () => (await kullanici()).length === once - 1 && (await s.inputValue('#metin')) === 'bekleyen A araçsız'));
  await s.fill('#metin', '');

  // düzenle: mesaj yerinde düzeltilir, konuşma oradan sürer; yeniden üret son yanıtı yeniler
  const sayi1 = (await kullanici()).length;
  await s.locator('.m-sar').last().hover();
  await s.locator('.m-sar').last().getByRole('button', { name: 'Düzenle' }).click();
  kontrol('düzenle kutusu açıldı', await kosul(async () => (await s.locator('.m-duzen-metin').count()) === 1));
  await s.fill('.m-duzen-metin', 'düzeltilmiş araçsız');
  await s.screenshot({ path: `${CIKTI}/sohbet-mesaj-duzenle.png` });
  await s.press('.m-duzen-metin', 'Enter');
  await bosta();
  const sonK = await kullanici();
  kontrol('düzenlenen mesaj yerine geçti', await kosul(async () => (await kullanici()).length === sayi1 && (await kullanici()).at(-1) === 'düzeltilmiş araçsız'), sonK.slice(-2).join(' | '));
  kontrol('Yeniden üret son yanıtta', await kosul(async () => (await s.locator('.m-yeniden').count()) === 1));
  await s.locator('.m-yeniden').click();
  await s.locator('.m-yeniden').click();
  await bosta();
  kontrol('yeniden üretildi, mesaj sayısı aynı', await kosul(async () => (await kullanici()).length === sayi1 && (await s.locator('.m-yeniden').count()) === 1));

  // görsel: dosya seç + yapıştır, gönder, konuşmada görünür
  const png = Buffer.from(await s.evaluate(() => { const c = document.createElement('canvas'); c.width = 2600; c.height = 1300;
    const x = c.getContext('2d'); x.fillStyle = '#2b62d9'; x.fillRect(0, 0, 2600, 1300); x.fillStyle = '#fff'; x.fillRect(300, 300, 900, 500);
    return c.toDataURL('image/png').split(',')[1]; }), 'base64');
  await s.setInputFiles('#gorsel-sec', { name: 'ekran.png', mimeType: 'image/png', buffer: png });
  kontrol('seçilen görsel eklendi', await kosul(async () => (await s.locator('.ek img').count()) === 1));
  await s.evaluate(b => { const bayt = Uint8Array.from(atob(b), c => c.charCodeAt(0)); const v = new DataTransfer();
    v.items.add(new File([bayt], 'pano.png', { type: 'image/png' }));
    document.querySelector('#metin').dispatchEvent(new ClipboardEvent('paste', { clipboardData: v, bubbles: true, cancelable: true })); }, png.toString('base64'));
  kontrol('yapıştırılan görsel eklendi', await kosul(async () => (await s.locator('.ek img').count()) === 2));
  await s.screenshot({ path: `${CIKTI}/sohbet-gorsel-ekli.png` });
  await s.locator('.ek button').last().click();
  await s.setInputFiles('#gorsel-sec', { name: 'sahte.png', mimeType: 'image/png', buffer: Buffer.from('<svg/>') });
  kontrol('bozuk görsel reddedildi', await kosul(async () => (await s.textContent('#sohbet-hata')).includes('açılamadı')) && (await s.locator('.ek').count()) === 1);
  await s.fill('#metin', 'bu ekranda ne var');
  await s.press('#metin', 'Enter');
  kontrol('görsel konuşmada yüklendi (2000 px\'e küçültülmüş)', await kosul(() => s.evaluate(() => { const i = [...document.querySelectorAll('.m-kullanici img')].pop(); return i && i.naturalWidth === 2000; })));
  await bosta();
  await s.screenshot({ path: `${CIKTI}/sohbet-gorsel.png` });
  const gorselUrl = await s.evaluate(() => new URL([...document.querySelectorAll('.m-kullanici img')].pop().dataset.onizle, location.href).href);
  const svg = await s.evaluate(u => fetch(u.replace(/gorsel\/.*/, 'gorsel'), { method: 'POST', headers: { 'Content-Type': 'image/png' }, body: '<svg onload=alert(1)>' }).then(r => r.status).catch(() => 0), gorselUrl);
  kontrol('sunucu görsel olmayanı reddetti', svg === 400, String(svg));
  hatalar.splice(0, hatalar.length, ...hatalar.filter(h => !h.includes('400')));      // beklenen ret
  const yabanci = await (await tarayici.newContext()).newPage();
  kontrol('girişsiz görsel açılmaz', (await yabanci.goto(gorselUrl)).status() === 401);
  await yabanci.context().close();
  // belge
  await s.setInputFiles('#gorsel-sec', [{ name: 'Teklif şubat.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4 deneme') },
    { name: 'kötü.pdf', mimeType: 'application/pdf', buffer: Buffer.from('MZ') }]);
  kontrol('belge eklendi, sahte PDF reddedildi', await kosul(async () => (await s.locator('.ek .belge').count()) === 1 && (await s.textContent('#sohbet-hata')).includes('uyuşmuyor')));
  hatalar.splice(0, hatalar.length, ...hatalar.filter(h => !h.includes('400')));
  await s.screenshot({ path: `${CIKTI}/sohbet-belge.png` });
  await s.fill('#metin', 'şunu oku'); await s.press('#metin', 'Enter');
  const belge = s.locator('.m-kullanici a.ek-indir[download$=".pdf"]');
  await belge.waitFor(); await bosta();
  const iner = await s.evaluate(u => fetch(u).then(r => [r.status, r.headers.get('content-type'), r.headers.get('content-disposition')]), await belge.getAttribute('href'));
  kontrol('belge yalnız indirme olarak veriliyor', iner[0] === 200 && iner[1] === 'application/octet-stream' && iner[2].startsWith('attachment'), iner.join(' '));
  await s.screenshot({ path: `${CIKTI}/sohbet-belge2.png` });
  // Claude'un verdiği dosya: yanıttaki [[dosya: …]] satırı indirme kartına döner
  const sunum = `${CIKTI}/Sunum-taslak.pdf`;
  fs.writeFileSync(sunum, '%PDF-1.4 sunum');
  const resim = `${CIKTI}/kucuk.png`;
  fs.writeFileSync(resim, png);
  await s.fill('#metin', `araçsız dosyayı ver: ${sunum} ${resim}`); await s.press('#metin', 'Enter');
  const verilen = s.locator('.m-claude .ek-kart').first();
  kontrol('Claude dosyası indirme kartı oldu', await kosul(async () => (await verilen.count()) === 1 && (await verilen.textContent()).includes('Sunum-taslak.pdf') && (await verilen.locator('iframe').count()) === 1));
  await bosta();
  kontrol('dosya satırı metinde görünmüyor', !(await s.locator('.m-claude').allTextContents()).some(t => t.includes('[[dosya:')));
  kontrol('görsel kartında küçük resim yüklendi', await kosul(() => s.evaluate(() => { const i = document.querySelector('.m-claude .ek-kart img'); return !!i && i.src.startsWith('blob:') && i.naturalWidth > 0; })));
  kontrol('ek satırı metinde görünmüyor', !(await s.locator('.m-claude').allTextContents()).some(t => t.includes('[[ek:')));
  const acHref = await verilen.locator('a.ek-ac').getAttribute('href');
  const acilan = await s.evaluate(u => fetch(u).then(r => [r.status, r.headers.get('content-type'), r.headers.get('content-disposition')]), acHref);
  kontrol('kart tıklanınca PDF tarayıcıda açılıyor', acilan[0] === 200 && acilan[1] === 'application/pdf' && acilan[2].startsWith('inline'), acilan.join(' '));
  const cikan = await s.evaluate(u => fetch(u).then(async r => [r.status, r.headers.get('content-disposition'), await r.text()]), await verilen.locator('a.ek-indir').getAttribute('href'));
  kontrol('Claude dosyası iniyor', cikan[0] === 200 && cikan[1].includes('Sunum-taslak.pdf') && cikan[2] === '%PDF-1.4 sunum', cikan.join(' '));
  await s.reload(); await kosul(async () => (await s.locator('.m-claude .ek-kart').count()) === 2);
  kontrol('yenileyince kartlar duruyor', (await s.locator('.m-claude .ek-kart').count()) === 2);
  await s.screenshot({ path: `${CIKTI}/sohbet-claude-dosya.png` });
  const toplam = (await kullanici()).length;

  // gruplama: göreve ve screen'e bağla
  const gk = (await api(s, '/pano/kart', { proje: 'analiz', baslik: 'Gruplanan görev', durum: 'yapiliyor' })).kart;
  await api(s, '/sohbet/yeni', { ad: 'Aynı görevden ikinci sohbet', dizin: '/tmp', kart: gk.id });
  await api(s, '/sohbet/yeni', { ad: 'Bağsız sohbet', dizin: '/tmp' });
  await s.reload();
  await kosul(async () => (await s.locator('.soh').count()) === 3);
  await s.click('#duzenle');
  await s.selectOption('#ayar-form select[name=kart]', String(gk.id));
  await s.selectOption('#ayar-form select[name=screen]', process.env.OTURUM);
  await s.screenshot({ path: `${CIKTI}/sohbet-duzenle.png` });
  await s.click('#ayar-form button[type=submit]');
  kontrol('göreve göre: proje → kart → sohbetler', await kosul(async () => (await s.locator('.soh.dal2').count()) === 2 && (await s.locator('.kart-bas').count()) === 1
    && (await s.locator('.grup-ad').allTextContents()).at(-1) === 'Görevsiz'), (await s.locator('.grup-ad').allTextContents()).join(' | '));
  await s.screenshot({ path: `${CIKTI}/sohbet-gruplu.png` });
  await s.locator('.grup-bas button').first().click();
  kontrol('grup kapanıyor', (await s.locator('.soh').count()) === 1);
  await s.locator('.grup-bas button').first().click();
  await s.click('#gruplama [data-gore=screen]');
  kontrol("screen'e göre", (await s.locator('.grup-ad').allTextContents()).includes(process.env.OTURUM));
  await s.click('#gruplama [data-gore=gorev]');
  // taslak: sohbet değişince yazılan kaybolmaz, öbürüne karışmaz
  await s.fill('#metin', 'yarım kalan');
  await s.locator('.soh', { hasText: 'Bağsız sohbet' }).click();
  await kosul(async () => (await s.textContent('#s-ad')) === 'Bağsız sohbet');
  const bosTaslak = await s.inputValue('#metin');
  await s.locator('.soh', { hasText: 'E2E sohbet' }).click();
  kontrol('taslak sohbete özel', bosTaslak === '' && await kosul(async () => (await s.inputValue('#metin')) === 'yarım kalan'));

  // yenileyince geçmiş gelir
  const sid = (await s.evaluate(() => location.hash)).slice(1);
  await s.reload();
  kontrol('yenileyince geçmiş', await kosul(async () => (await s.locator('.m-kullanici').count()) === toplam && (await s.textContent('#s-ad')) === 'E2E sohbet'));

  // Pano'dan Claude'a gönder
  const kart = (await api(s, '/pano/kart', { proje: 'analiz', baslik: 'E2E görev kartı', durum: 'sirada' })).kart;
  await s.goto(TABAN + '/pano#' + kart.id);
  await s.waitForSelector('#panel.acik');
  const durumu = async no => (await api(s, '/pano/veri')).kartlar.find(k => k.id === no).durum;
  const sutunda = (no, d) => s.locator(`.sutun[data-durum=${d}] .kart[data-id="${no}"]`).count();
  await s.fill('#claude-metin', 'uyu araçsız');
  await s.click('#claude-yolla');
  kontrol('kart yapılıyor durumuna geçti', await kosul(async () => await durumu(kart.id) === 'yapiliyor' && await sutunda(kart.id, 'yapiliyor') === 1));
  kontrol('kart için sohbet açıldı', await kosul(async () => (await api(s, '/sohbet/liste')).sohbetler.some(x => x.kart === kart.id)));
  kontrol('kartta canlı süre', await kosul(async () => /Ajan çalışıyor · [1-9]/.test(await s.textContent(`.kart[data-id="${kart.id}"]`))));
  kontrol('panelde konuşma akıyor', await kosul(async () => await s.locator('#claude-akis .cm.claude').count() >= 1));
  await s.fill('#claude-metin', 'sıradaki not');
  await s.press('#claude-metin', 'Enter');
  kontrol('çalışırken yazılan sıraya girdi', await kosul(async () => (await s.textContent('#claude-sira')).includes('sıradaki not')));
  await s.screenshot({ path: `${CIKTI}/pano-claude.png` });
  await s.fill('#claude-metin', 'yarım kalan yazı');
  await s.click('#claude-durdur');
  kontrol('durdurunca kart sıraya döndü', await kosul(async () => await durumu(kart.id) === 'sirada' && await sutunda(kart.id, 'sirada') === 1));
  kontrol('durdurunca okunmamış mesaj ve taslak duruyor', await kosul(async () => { const v = await s.inputValue('#claude-metin'); return v.includes('sıradaki not') && v.includes('yarım kalan yazı'); }));
  await s.fill('#claude-metin', 'iki görev yavaş');
  await s.press('#claude-metin', 'Enter');
  kontrol('yazınca kart yeniden yapılıyor', await kosul(async () => await sutunda(kart.id, 'yapiliyor') === 1));
  kontrol('Claude iki kart daha açtı, panoda kendiliğinden göründü', await kosul(async () => await s.locator('.kart', { hasText: 'Birinci iş' }).count() === 1 && await s.locator('.kart', { hasText: 'İkinci iş' }).count() === 1));
  const bagli = (await api(s, '/sohbet/liste')).sohbetler.find(x => x.gorevler.some(g => g.id === kart.id));
  kontrol('üçü de aynı sohbete bağlı', bagli.gorevler.length === 3, JSON.stringify(bagli.gorevler.map(g => g.durum)));
  await kosul(async () => (await s.textContent('#claude-durum')) === 'Hazır');
  // karar: sohbete iletilir, kart işe döner
  await api(s, '/pano/kart', { id: kart.id, durum: 'karar', secenekler: ['Yavaş olsun', 'Hızlı olsun'] });
  const sec = s.locator('#panel-govde .secenek').first();
  await sec.waitFor();
  kontrol("karar Claude'a iletilsin işaretli", await s.isChecked('.ilet input'));
  await s.screenshot({ path: `${CIKTI}/pano-karar.png` });
  await sec.click(); await sec.click();
  kontrol('karar sohbete gitti, kart yapılıyor', await kosul(async () => await durumu(kart.id) === 'yapiliyor' && (await s.textContent('#claude-akis')).includes('Kararım: Yavaş olsun')));
  await Promise.all([s.waitForURL(/\/sohbet#/), s.click('#claude-git')]);
  kontrol('görevler varsayılan kapalı', await kosul(async () => (await s.locator('#gorev-ac').isVisible()) && (await s.locator('#gorevler').isHidden())));
  await s.screenshot({ path: `${CIKTI}/sohbet-gorev-kapali.png` });
  await s.click('#gorev-ac');
  kontrol('sohbette görev şeridi', await kosul(async () => await s.locator('#gorevler a').count() === 3));
  await s.screenshot({ path: `${CIKTI}/sohbet-gorevler.png` });
  kontrol('bağlantı sohbeti açtı', await kosul(async () => (await s.textContent('#s-ad')).includes('E2E görev kartı')));
  kontrol('görev metni kartı içeriyor', await kosul(async () => (await s.locator('.m-kullanici').first().textContent()).includes(`Pano kartı #${kart.id}`)));

  // aynı konuşma screen'de
  const sc = (await api(s, '/sohbet/yeni', { ad: `E2E screen ${process.pid}`, dizin: '/tmp' })).sohbet;
  await s.goto(TABAN + '/sohbet#' + sc.id); await s.reload();
  kontrol("screen'siz sohbette Screen oluştur", await kosul(async () => (await s.textContent('#screen')) === 'Screen oluştur'));
  await s.fill('#metin', 'webden başladı araçsız'); await s.press('#metin', 'Enter');
  await kosul(async () => (await api(s, '/sohbet/s/' + sc.id)).durum === 'hazir' && (await api(s, '/sohbet/s/' + sc.id)).mesajlar.length > 2);
  await s.click('#screen');
  if (!await kosul(async () => /\/k\?ad=/.test(s.url()), 15000)) throw new Error('screen açılmadı: ' + s.url() + ' ' + await s.textContent('#sohbet-hata') + ' ' + await s.evaluate(() => [document.getElementById('screen').disabled, document.getElementById('screen').hidden, document.getElementById('s-durum').textContent].join(',')));
  const ekran = new URL(s.url()).searchParams.get('ad');
  try {
    await bekle(2500);
    await s.screenshot({ path: `${CIKTI}/sohbet-screen.png` });
    execFileSync('screen', ['-S', ekran, '-p', '0', '-X', 'stuff', 'terminalden yazdim\r']);
    await s.goto(TABAN + '/sohbet#' + sc.id);
    kontrol("screen'de yazılan sohbette", await kosul(async () => (await s.textContent('#akis')).includes('terminalden yazdim') && (await s.textContent('#akis')).includes('Screen yanıtı'), 10000));
    kontrol("düğme artık Screen'e gir", await kosul(async () => (await s.textContent('#screen')) === "Screen'e gir"));
    kontrol("durum: screen'de açık", await kosul(async () => (await s.textContent('#s-durum')) === "Screen'de açık"));
    await s.screenshot({ path: `${CIKTI}/sohbet-screende.png` });
    await Promise.all([s.waitForURL(/\/k\?ad=/), s.click('#screen')]);
    kontrol('ikinci girişte aynı screen, aynı pencere', new URL(s.url()).searchParams.get('ad') === ekran
      && execFileSync('screen', ['-S', ekran, '-Q', 'windows']).toString().trim().split(/\s{2,}/).length === 1);
    await s.goto(TABAN + '/sohbet#' + sc.id);
    await kosul(async () => (await s.textContent('#s-ad')).includes('E2E screen'));
    await s.fill('#metin', 'yine webden araçsız'); await s.press('#metin', 'Enter');
    kontrol("web'den yazınca konuşma web'e geçti", await kosul(async () => (await api(s, '/sohbet/s/' + sc.id)).mesajlar.at(-1).metin.startsWith('Bitti'), 10000));
  } finally { execFileSync('screen', ['-S', ekran, '-X', 'quit']); }
  await bekle(500);
  await api(s, `/sohbet/s/${sc.id}/sil`, {});
  await s.goto(TABAN + '/sohbet'); await s.reload();
  await s.locator('.soh', { hasText: 'E2E görev kartı' }).first().click();

  // model ve efor, "/" istemleri, kod kopyalama, mesajdan kart, dışa aktar
  await api(s, '/ayarlar/istemler', { istemler: [{ ad: 'log', metin: 'Son hata loglarına bak, özetle' }, { ad: 'deploy', metin: 'Deploy durumunu kontrol et' }] });
  await s.goto(TABAN + '/sohbet#' + sid); await s.reload();
  await kosul(async () => (await s.textContent('#s-ad')) === 'E2E sohbet');
  await s.selectOption('#model-sec', 'sonnet');
  await s.selectOption('#efor-sec', 'high');
  kontrol('model ve efor kaydedildi', await kosul(async () => { const v = await api(s, `/sohbet/s/${sid}`); return v.model === 'sonnet' && v.efor === 'high'; }));
  await s.reload();
  kontrol('model ve efor sayfa yenilenince yerinde', await kosul(async () => (await s.inputValue('#model-sec')) === 'sonnet' && (await s.inputValue('#efor-sec')) === 'high'));
  await s.fill('#metin', ''); await s.type('#metin', '/de');
  kontrol('"/" ile istem önerisi', await kosul(async () => !(await s.locator('#istem-oneri').isHidden())
    && (await s.locator('#istem-oneri .i-ad').allTextContents()).join() === '/deploy'));
  await s.screenshot({ path: `${CIKTI}/sohbet-istem.png` });
  await s.press('#metin', 'Enter');
  kontrol('Enter istemi kutuya koyar, göndermez', (await s.inputValue('#metin')) === 'Deploy durumunu kontrol et' && await s.locator('#istem-oneri').isHidden());
  await s.fill('#metin', 'araçsız yankı\n```python\ndef selam(ad):\n    return "merhaba " + ad  # yorum\n```');
  await s.click('#gonder');
  kontrol('kod bloğu renkli', await kosul(async () => (await s.locator('.m-claude pre .k-a').count()) > 0 && (await s.locator('.m-claude pre .k-y').count()) > 0));
  await s.locator('.m-claude pre .kod-kopyala').last().click();
  kontrol('kopyala düğmesi', await kosul(async () => (await s.locator('.m-claude pre .kod-kopyala').last().textContent()).startsWith('Kopyala')));
  await kosul(async () => (await api(s, `/sohbet/s/${sid}`)).durum !== 'calisiyor');
  await bekle(300);
  await s.locator('.m-sar').last().hover();
  await s.locator('.m-sar .m-kart-ac').last().click();
  kontrol('kart formu başlık önerisiyle', await kosul(async () => (await s.locator('.kart-form input[name=baslik]').inputValue()) === 'araçsız yankı'));
  await s.fill('.kart-form input[name=baslik]', 'E2E mesajdan kart');
  await s.click('.kart-form button[type=submit]');
  kontrol('mesajdan kart açıldı ve sohbete bağlandı', await kosul(async () => (await s.locator('.kart-form .tamam-not').count()) === 1
    && (await api(s, '/pano/veri')).kartlar.some(k => k.baslik === 'E2E mesajdan kart' && k.sohbet === sid)));
  await s.screenshot({ path: `${CIKTI}/sohbet-kart-yap.png` });
  const mk = (await api(s, '/pano/veri')).kartlar.find(k => k.baslik === 'E2E mesajdan kart');
  await api(s, '/pano/kart/sil', { id: mk.id });
  await s.click('#duzenle');
  kontrol('düzenle panelinde dışa aktar', (await s.getAttribute('#disa-md', 'href')).endsWith(`/sohbet/s/${sid}/disa`));
  const indirme = await Promise.all([s.waitForEvent('download'), s.click('#disa-md')]).then(([d]) => d);
  kontrol('Markdown iniyor', indirme.suggestedFilename() === 'E2E-sohbet.md');
  await s.click('#duzenle');
  await api(s, `/sohbet/s/${sid}/duzenle`, { model: '', efor: '' });
  await api(s, '/ayarlar/istemler', { istemler: [] });

  // uzun sohbet: yalnız son mesajlar çizilir, yukarı kayınca öncekiler gelir
  const uzun = (await api(s, '/sohbet/yeni', { ad: 'E2E uzun', dizin: '/tmp' })).sohbet;
  for (let i = 0; i < 30; i++) {
    await api(s, `/sohbet/s/${uzun.id}/mesaj`, { metin: `araçsız ${i}. mesaj` });
    await kosul(async () => (await api(s, `/sohbet/s/${uzun.id}`)).durum !== 'calisiyor', 8000);
  }
  const uzunToplam = (await api(s, `/sohbet/s/${uzun.id}`)).mesajlar.length;
  await s.goto(TABAN + '/sohbet#' + uzun.id); await s.reload();
  kontrol('uzun sohbette yalnız son 80 mesaj', await kosul(async () => (await s.locator('#akis-ic [data-sira]').count()) === 80
    && (await s.locator('.eski-yukle').count()) === 1), `toplam ${uzunToplam}`);
  await s.evaluate(() => { document.querySelector('#akis').scrollTop = 0; });
  kontrol('yukarı kayınca eskiler geldi', await kosul(async () => (await s.locator('#akis-ic [data-sira]').count()) === uzunToplam
    && (await s.locator('.eski-yukle').count()) === 0));
  await api(s, `/sohbet/s/${uzun.id}/sil`, {});

  // sil (ikinci tıkla)
  await s.goto(TABAN + '/sohbet#' + sid);
  await kosul(async () => (await s.textContent('#s-ad')) === 'E2E sohbet');
  await s.click('#sil');
  kontrol('Sil tek tıkla silmez', (await s.textContent('#sil')).includes('Emin') && (await api(s, '/sohbet/liste')).sohbetler.some(x => x.id === sid));
  await s.click('#sil');
  const silindi = await kosul(async () => !(await api(s, '/sohbet/liste')).sohbetler.some(x => x.id === sid));
  kontrol('ikinci tıkla silindi', silindi, silindi ? '' : `hata satırı: "${await s.textContent('#sohbet-hata')}" düğme: "${await s.textContent('#sil')}" durum: ${JSON.stringify((await api(s, '/sohbet/liste')).sohbetler.find(x => x.id === sid))}`);

  // açık tema
  const acik = await tarayici.newContext({ viewport: { width: 1360, height: 860 }, colorScheme: 'light' });
  const sa = await acik.newPage();
  await girisYap(sa);
  const ilk = (await api(sa, '/sohbet/liste')).sohbetler[0];
  await sa.goto(TABAN + '/sohbet#' + ilk.id);
  await kosul(async () => (await sa.locator('.m-claude').count()) > 0);
  await bekle(300);
  await sa.screenshot({ path: `${CIKTI}/sohbet-acik.png` });
  await acik.close();

  // mobil: liste → konuşma → geri
  // plan modu, bağlam göstergesi, turu geri al
  const pdizin = fs.mkdtempSync('/tmp/wk-e2e-plan-');
  const pdosya = pdizin + '/not.txt';
  fs.writeFileSync(pdosya, 'birinci\nikinci\n');
  const ps = (await api(s, '/sohbet/yeni', { ad: 'E2E plan', dizin: pdizin })).sohbet;
  await s.goto(TABAN + '/sohbet#' + ps.id); await s.reload();
  await kosul(async () => (await s.textContent('#s-ad')) === 'E2E plan');
  kontrol('plan şeridi başta kapalı', await s.locator('#plan-serit').isHidden());
  await s.selectOption('#mod-sec', 'plan');
  kontrol('Plan seçilince şerit görünüyor', await kosul(async () => !(await s.locator('#plan-serit').isHidden())));
  await s.fill('#metin', 'araçsız argümanlar'); await s.click('#gonder');
  kontrol('plan modunda ajan izin=plan ile çalıştı', await kosul(async () => (await s.locator('.m-claude', { hasText: 'izin=plan' }).count()) === 1, 10000));
  kontrol('yanıt bitince "Planı uygula"', await kosul(async () => !(await s.locator('#plan-uygula').isHidden()), 10000));
  kontrol('bağlam göstergesi %16', await kosul(async () => (await s.textContent('#baglam-yazi')) === '%16'));
  await s.click('#baglam');
  kontrol('bağlam ayrıntısı: token, limit, maliyet', await kosul(async () => {
    const t = await s.textContent('#baglam-ayrinti'); return t.includes('32K / 200K') && t.includes('5 saatlik limit') && t.includes('%42') && t.includes('$'); }));
  await s.screenshot({ path: `${CIKTI}/sohbet-plan.png` });
  await s.click('#s-ad');
  kontrol('dışarı tıklayınca ayrıntı kapanıyor', await kosul(async () => await s.locator('#baglam-ayrinti').isHidden()));
  await s.click('#plan-uygula');
  kontrol('Planı uygula: mod kalktı, onay ajana gitti', await kosul(async () => (await s.locator('#plan-serit').isHidden())
    && (await s.inputValue('#mod-sec')) === '' && (await s.locator('.m-kullanici', { hasText: 'Planı onaylıyorum' }).count()) === 1, 10000));
  await kosul(async () => (await api(s, `/sohbet/s/${ps.id}`)).durum !== 'calisiyor', 10000);
  await s.fill('#metin', `araçsız dosya düzenle: ${pdosya}`); await s.click('#gonder');
  const gb = s.locator('.m-degisiklik .dg-islem button');
  await kosul(async () => await gb.count() > 0);
  const ab = s.locator('.adim-bas').last();
  kontrol('araç adımları kapalı tek satırda', (await ab.getAttribute('aria-expanded')) === 'false' && (await ab.textContent()).includes('3 adım')
    && (await s.locator('.m-arac.toplu:visible').count()) === 0, await ab.textContent());
  await s.screenshot({ path: `${CIKTI}/adim-kapali.png` });
  await ab.click();
  kontrol('okla açılıyor', (await ab.getAttribute('aria-expanded')) === 'true' && (await s.locator('.adim-bas + .m-arac:visible').count()) >= 1);
  await s.screenshot({ path: `${CIKTI}/adim-acik.png` });
  await ab.click();
  kontrol('yeniden kapanıyor', (await ab.getAttribute('aria-expanded')) === 'false');
  kontrol('değişiklik kartında "Bu turu geri al"', await kosul(async () => await gb.count() === 1 && await gb.isVisible(), 10000));
  await kosul(async () => (await api(s, `/sohbet/s/${ps.id}`)).durum !== 'calisiyor', 10000);
  await s.screenshot({ path: `${CIKTI}/sohbet-geri-al.png` });
  await gb.click();
  kontrol('ilk tık onay sorar, kart açılmaz', (await gb.textContent()) === 'Dosyalar eski hâline dönsün mü?'
    && !(await s.locator('.m-degisiklik').last().evaluate(d => d.open)));
  await gb.click();
  kontrol('tur geri alındı: dosyalar eski hâlinde', await kosul(async () => (await s.locator('.dg-islem .geri-alindi').count()) === 1
    && fs.readFileSync(pdosya, 'utf8') === 'birinci\nikinci\n' && !fs.existsSync(pdosya + '.yeni')));
  kontrol('sohbete geri alma notu düştü', (await s.locator('.m-sistem', { hasText: 'Tur geri alındı' }).count()) === 1);
  await s.reload();
  kontrol('yenileyince "Bu tur geri alındı" kalıyor', await kosul(async () => (await s.locator('.dg-islem .geri-alindi').count()) === 1));
  await api(s, `/sohbet/s/${ps.id}/sil`, {});
  fs.rmSync(pdizin, { recursive: true, force: true });

  // kabuk: etkin sayfa, Ctrl+K paleti, kenar çubuğunu daraltma
  await s.goto(TABAN + '/sohbet');
  await s.waitForSelector('.soh');
  kontrol('kenar çubuğunda Sohbet etkin', (await s.getAttribute('header.ust nav a[href$="/sohbet"]', 'aria-current')) === 'page');
  await s.keyboard.press('Control+k');
  kontrol('Ctrl+K paleti açıyor', await kosul(async () => await s.locator('dialog.komut[open]').count() === 1));
  kontrol('palette sohbetler listeleniyor', await kosul(async () => (await s.locator('.komut-grup').allTextContents()).includes('Sohbetler')));
  await s.screenshot({ path: `${CIKTI}/kabuk-palet.png` });
  await s.keyboard.type('pano');
  kontrol('aramada önce Pano', await kosul(async () => (await s.textContent('.komut-oge[aria-selected=true] .komut-ad')) === 'Pano'));
  await Promise.all([s.waitForURL(/\/pano$/), s.keyboard.press('Enter')]);
  kontrol('Enter sayfaya gidiyor', (await s.getAttribute('header.ust nav a[href$="/pano"]', 'aria-current')) === 'page');
  await s.keyboard.press('Control+k');
  await s.waitForSelector('dialog.komut[open]');
  await s.keyboard.type('yeni sohbet');
  await Promise.all([s.waitForURL(/\/sohbet$/), s.keyboard.press('Enter')]);
  kontrol('paletten Yeni sohbet karşılamayı açıyor', await kosul(async () => await s.evaluate(() => document.activeElement.id === 'metin' && document.querySelector('#sayfa').classList.contains('ilk'))));
  await s.screenshot({ path: `${CIKTI}/karsilama.png` });
  await s.click('#ilk-secenek');
  await s.fill('#yeni-form input[name=dizin]', '/tmp');
  await s.screenshot({ path: `${CIKTI}/karsilama-secenek.png` });
  await s.selectOption('#efor-sec', 'high');
  await s.setInputFiles('#gorsel-sec', { name: 'ilk-not.txt', mimeType: 'text/plain', buffer: Buffer.from('deneme') });
  kontrol('karşılamada dosya eklenir', await kosul(async () => (await s.textContent('#ekler')).includes('ilk-not')));
  await s.fill('#metin', 'doğrudan yazılan ilk mesaj');
  await s.press('#metin', 'Enter');
  kontrol('yazınca sohbet kendiliğinden açılıyor', await kosul(async () => (await s.textContent('#s-ad')) === 'doğrudan yazılan ilk mesaj'
    && /#[0-9a-f]{8}$/.test(s.url()) && (await s.locator('.m-claude').allTextContents()).some(t => t.includes('Merhaba'))));
  kontrol('seçilen dizin, efor ve dosya ilk mesajla gidiyor', (await s.textContent('#s-dizin')).includes('/tmp') && (await s.inputValue('#efor-sec')) === 'high'
    && (await s.locator('.m-kullanici').first().innerHTML()).includes('ilk-not'));
  await s.screenshot({ path: `${CIKTI}/karsilama-sonrasi.png` });
  await s.click('#ara-ac');
  await s.fill('#ara', 'doğrudan yazılan');
  kontrol('menüdeki listede içerik araması', await kosul(async () => await s.locator('.soh mark').count() > 0));
  await s.click('#ara-ac');
  kontrol('arama kapanınca liste geri geliyor', await kosul(async () => await s.locator('.grup-bas').count() > 0));
  // sol menü her sayfada Sohbet'tekiyle aynı: her ögenin yazısı, yeri, boyutu ve hesaplanmış bütün stilleri (seçili sohbet yokken)
  await s.goto(TABAN + '/sohbet');
  await kosul(async () => (await s.locator('.soh').count()) > 1 && (await s.locator('.soh .nokta.calisiyor').count()) === 0);
  const menuHali = async () => { await s.mouse.move(900, 600); await bekle(500);
    return s.evaluate(() => [...document.querySelectorAll('header.ust .marka, .sohbet-liste, .sohbet-liste *')].map(e => {
      const r = e.getBoundingClientRect(), c = getComputedStyle(e);
      return [e.tagName + '.' + e.className.replace(' kabuk-liste', ''), e.children.length ? '' : e.textContent, [r.x, r.y, r.width, r.height].map(x => Math.round(x * 10) / 10).join(),
        ...[null, '::before', '::after'].map(z => { const y = z ? getComputedStyle(e, z) : c; return [...y].filter(k => !k.startsWith('--')).map(k => k + ':' + y.getPropertyValue(k)).join(';'); })];
    })); };
  const asilMenu = await menuHali();
  await s.screenshot({ path: `${CIKTI}/menu-sohbet.png` });
  for (const yol of ['/pano', '/oturumlar', '/karsilastir', '/hafiza', '/rutinler', '/ayarlar', '/guvenlik']) {
    await s.goto(TABAN + yol);
    const dolu = await s.evaluate(() => document.querySelectorAll('.sohbet-liste .soh').length);      // önbellekten: ağ beklenmeden
    const m = await menuHali(), fark = [];
    m.forEach((x, n) => { const a = asilMenu[n] || []; x.forEach((y, b) => { if (y !== a[b]) { const A = (a[b] || '').split(';'); fark.push(x[0] + ': ' + y.split(';').filter(q => !A.includes(q)).slice(0, 4).join(' ')); } }); });
    kontrol(`sol menü ${yol} sayfasında Sohbet'tekiyle aynı`, dolu > 1 && m.length === asilMenu.length && !fark.length, JSON.stringify([dolu, m.length, asilMenu.length, fark.length, fark.slice(0, 6)]));
  }
  await s.screenshot({ path: `${CIKTI}/menu-guvenlik.png` });
  await s.goto(TABAN + '/pano');
  await s.click('.kabuk-liste [data-gore=tarih]');
  kontrol('öteki sayfada gruplama çalışıyor', await kosul(async () => await s.locator('.kabuk-liste .grup-bas').count() === 0 && await s.locator('.kabuk-liste .soh').count() > 1));
  await s.click('.kabuk-liste [data-gore=gorev]');
  const boyOnce = s.viewportSize(); await s.setViewportSize({ width: boyOnce.width, height: 520 }); await bekle(200);
  await s.locator('.kabuk-liste .soh-liste').evaluate(e => { e.scrollTop = 90; });
  await s.goto(TABAN + '/rutinler');
  kontrol('kaydırma yeri sayfa değişince duruyor', await kosul(async () => (await s.locator('.kabuk-liste .soh-liste').evaluate(e => e.scrollTop)) === 90));
  await s.setViewportSize(boyOnce);
  await s.click('.kabuk-liste .ara-ac');
  await s.fill('.kabuk-liste .ara-kutu input', 'doğrudan yazılan');
  kontrol('öteki sayfada arama çalışıyor', await kosul(async () => await s.locator('.kabuk-liste .soh mark').count() > 0));
  await s.locator('.kabuk-liste .soh').first().click();
  kontrol('aramadan bulunan mesaja gidiliyor', await kosul(async () => await s.locator('.m-vurgu').count() > 0 || (await s.textContent('#s-ad')).includes('doğrudan')));
  await s.goto(TABAN + '/hafiza');
  await s.click('.kabuk-liste .soh-yeni');
  kontrol('öteki sayfadan Yeni → karşılama', await kosul(async () => /\/sohbet$/.test(s.url()) && await s.locator('#sayfa.ilk').count() === 1));
  await s.goto(TABAN + '/pano');
  kontrol('öteki sayfalarda da sohbetler menüde', await kosul(async () => await s.locator('.kabuk-liste .soh').count() > 1));
  await s.screenshot({ path: `${CIKTI}/pano-menu.png` });
  await s.locator('.kabuk-liste .soh').first().click();
  kontrol('menüden sohbete gidiliyor', await kosul(async () => (await s.textContent('#s-ad')).length > 0));
  for (const en of [1100, 1300, 1330, 1530, 1440]) {
    await s.setViewportSize({ width: en, height: 860 });
    const r = await s.evaluate(() => { const b = q => document.querySelector(q).getBoundingClientRect();
      return { nav: b('#komut-ac2').right, ad: b('.akis-ust').left, yana: document.documentElement.scrollWidth - innerWidth, y: b('.akis-ust').height }; });
    kontrol(`üst çubuk ${en}px: menü ve sohbet adı çakışmıyor`, r.nav <= r.ad && r.yana <= 0, JSON.stringify(r));
  }
  await s.screenshot({ path: `${CIKTI}/ust-1440.png` });
  await s.setViewportSize({ width: 1200, height: 860 });
  await s.screenshot({ path: `${CIKTI}/ust-1200.png` });
  await s.setViewportSize({ width: 1360, height: 860 });
  await s.click('#kenar-daralt');
  kontrol('Daralt simge şeridine geçiyor', await kosul(async () => (await s.evaluate(() => document.querySelector('header.ust').getBoundingClientRect().width)) < 80));
  await s.reload();
  await s.waitForSelector('.soh', { state: 'attached' });
  kontrol('daraltma yeniden yüklemede kalıyor', await s.evaluate(() => document.querySelector('header.ust').classList.contains('dar')));
  await s.screenshot({ path: `${CIKTI}/kabuk-dar.png` });
  await s.click('#kenar-daralt');
  kontrol('Genişlet geri açıyor', await kosul(async () => (await s.evaluate(() => document.querySelector('header.ust').getBoundingClientRect().width)) > 200));

  const mobil = await tarayici.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true,
    hasTouch: true, colorScheme: 'dark' });
  const m = await mobil.newPage();
  await girisYap(m);
  await m.goto(TABAN + '/sohbet');
  kontrol('mobilde doğrudan yazma ekranıyla açılıyor', await kosul(async () => (await m.locator('.ilk-baslik').isVisible()) && (await m.locator('#metin').isVisible())));
  await m.click('#geri');
  await m.waitForSelector('.soh');
  kontrol('mobilde geri ile liste', await m.locator('.sohbet-akis').isHidden());
  await m.locator('.soh').first().click();
  kontrol('mobilde konuşma tam ekran', await kosul(async () => (await m.locator('.sohbet-liste').isHidden()) && !(await m.locator('#metin').isHidden())));
  const olcu = await m.evaluate(() => ({ yana: document.documentElement.scrollWidth - innerWidth,
    yazmaAlt: Math.round(document.querySelector('.yazma').getBoundingClientRect().bottom), boy: innerHeight }));
  kontrol('mobilde taşma yok, yazma alanı altta', olcu.yana <= 0 && Math.abs(olcu.yazmaAlt - olcu.boy) < 3, JSON.stringify(olcu));
  await m.screenshot({ path: `${CIKTI}/sohbet-mobil.png` });
  kontrol('mobilde menü kapalı, ☰ görünüyor', (await m.locator('header.ust nav').isHidden()) && !(await m.locator('.menu-dugme').isHidden()));
  await m.click('.menu-dugme');
  kontrol('☰ menüyü açıyor', await kosul(async () => !(await m.locator('header.ust nav').isHidden())
    && !(await m.locator('header.ust nav a', { hasText: 'Ayarlar' }).isHidden())));
  await m.screenshot({ path: `${CIKTI}/sohbet-mobil-menu.png` });
  await m.click('.akis', { position: { x: 20, y: 300 } });
  kontrol('dışarı dokununca menü kapanıyor', await kosul(async () => await m.locator('header.ust nav').isHidden()));
  kontrol('mobilde başlıkta Sil/Screen yok', (await m.locator('.akis-ust #sil').isHidden()) && (await m.locator('.akis-ust #screen').isHidden()));
  await m.click('#geri');
  kontrol('geri ile listeye dönüş', await kosul(async () => !(await m.locator('.sohbet-liste').isHidden())));
  await m.click('#yeni-ac');
  kontrol('mobilde Yeni karşılamayı açıyor', await kosul(async () => (await m.locator('.ilk-baslik').isVisible()) && (await m.locator('#metin').isVisible())));
  await m.screenshot({ path: `${CIKTI}/karsilama-mobil.png` });
  await m.fill('#metin', 'telefondan yeni sohbet');
  await m.click('#gonder');
  kontrol('mobilde yazınca sohbet açılıyor', await kosul(async () => (await m.textContent('#s-ad')) === 'telefondan yeni sohbet'));
  await mobil.close();

  kontrol('Sohbet sayfasında JS/CSP hatası yok', hatalar.length === 0, hatalar.slice(0, 3).join(' | '));
  await ctx.close();
} finally {
  await tarayici.close();
}
const basarisiz = sonuclar.filter(x => !x).length;
console.log(`\nSohbet: ${sonuclar.length - basarisiz}/${sonuclar.length} kontrol geçti`);
process.exit(basarisiz ? 1 : 0);
