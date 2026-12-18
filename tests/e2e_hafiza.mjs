// Hafıza paneli uçtan uca tarayıcı testi (tests/e2e.sh çalıştırır; notlar sahte, $HAFIZA dizininde).
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';
import { execFileSync } from 'child_process';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, AYAR, CIKTI, HAFIZA } = process.env;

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

const tarayici = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ['--no-sandbox'] });
try {
  const bag = await tarayici.newContext({ viewport: { width: 1280, height: 820 }, colorScheme: 'dark' });
  const s = await bag.newPage();
  const hatalar = []; s.on('pageerror', e => hatalar.push(e.message));
  await girisYap(s);
  kontrol('menüde Hafıza', await s.locator('.ust nav a', { hasText: 'Hafıza' }).count() === 1);
  await s.goto(TABAN + '/hafiza');
  kontrol('liste dolu', await kosul(async () => await s.locator('.hz-liste a').count() === 5));
  kontrol('gruplar', (await s.locator('.hz-grup').allTextContents()).join(',') === 'Süreç,Sunucular,Projeler,Beceriler');
  await s.click('.hz-liste a:has-text("proje-ornek")');
  kontrol('markdown çizildi', await kosul(async () => await s.locator('.hz-md h2').count() >= 1 && await s.locator('.hz-md table').count() === 1));
  kontrol('iç bağlantı', await s.locator('.hz-md a[href="#kurallar.md"]').count() === 1);
  kontrol('sır satırı gizli', !(await s.locator('.hz-md').textContent()).includes('Gizli123456') && await s.locator('.hz-md .sir').count() === 1);
  await s.screenshot({ path: `${CIKTI}/hafiza.png` });
  await s.click('.hz-md a[href="#kurallar.md"]');
  kontrol('bağlantıdan nota geçiş', await kosul(async () => (await s.locator('.hz-bas .ad').textContent()) === 'kurallar.md'));
  await s.click('#hz-duzenle');
  await s.locator('.hz-duzen').press('End');
  await s.locator('.hz-duzen').evaluate(t => { t.value += '\n- panelden eklendi\n'; t.dispatchEvent(new Event('input')); });
  kontrol('kaydedilmedi uyarısı', (await s.locator('#hz-durum').textContent()) === 'Kaydedilmedi');
  await s.screenshot({ path: `${CIKTI}/hafiza-duzenle.png` });
  await s.keyboard.press('Control+s');
  kontrol('kaydedildi', await kosul(async () => (await s.locator('#hz-durum').textContent()) === 'Kaydedildi'));
  kontrol('dosyaya yazıldı', fs.readFileSync(`${HAFIZA}/kurallar.md`, 'utf8').includes('- panelden eklendi'));
  // ajan arada yazdıysa ezme
  await s.click('#hz-duzenle');
  fs.appendFileSync(`${HAFIZA}/kurallar.md`, '- ajan yazdı\n');
  await s.locator('.hz-duzen').evaluate(t => { t.value += 'x'; t.dispatchEvent(new Event('input')); });
  await s.click('#hz-kaydet');
  kontrol('çakışma reddedildi', await kosul(async () => (await s.locator('#hz-durum').textContent()).includes('değişti')));
  kontrol('ajanın satırı duruyor', fs.readFileSync(`${HAFIZA}/kurallar.md`, 'utf8').includes('- ajan yazdı'));
  s.once('dialog', d => d.accept());
  await s.click('.hz-bas button:has-text("Vazgeç")');
  // salt okunur
  await s.goto(TABAN + '/hafiza#proje-durum-panosu.md');
  kontrol('Pano özeti salt okunur', await kosul(async () => await s.locator('.hz-uyari').isVisible()) && await s.locator('#hz-duzenle').count() === 0);
  // arama
  await s.fill('#hz-ara', 'sunucu');
  kontrol('arama süzer', await kosul(async () => await s.locator('.hz-liste a').count() === 2));
  // yeni not
  await s.fill('#hz-ara', '');
  await s.click('#hz-yeni-ac'); await s.fill('#hz-yeni-ad', 'proje-yeni'); await s.click('#hz-yeni button[type=submit]');
  kontrol('yeni not açıldı', await kosul(async () => (await s.locator('.hz-bas .ad').textContent()) === 'proje-yeni.md') && fs.existsSync(`${HAFIZA}/proje-yeni.md`));
  // telefon
  const t = await (await tarayici.newContext({ viewport: { width: 390, height: 780 }, colorScheme: 'light', storageState: await bag.storageState() })).newPage();
  await t.goto(TABAN + '/hafiza');
  kontrol('telefonda liste', await kosul(async () => await t.locator('.hz-liste a').first().isVisible()));
  await t.click('.hz-liste a:has-text("proje-ornek")');
  kontrol('telefonda not tam ekran', await kosul(async () => await t.locator('.hz-md').isVisible() && !(await t.locator('.hz-yan').isVisible())));
  await t.screenshot({ path: `${CIKTI}/hafiza-mobil.png` });
  await t.click('.hz-geri');
  kontrol('geri dönüş', await kosul(async () => await t.locator('.hz-yan').isVisible()));
  // günlük özet ve "nasıl denerim"
  const kartAc = g => s.evaluate(async ([kok, g]) => (await (await fetch(kok + '/pano/kart', { method: 'POST',
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(g) })).json()).kart.id, [TABAN, g]);
  await s.goto(TABAN + '/sohbet');
  const k1 = await kartAc({ proje: 'web', baslik: 'Arama kutusu Türkçe harfleri ayırt etmesin', durum: 'test', deneme: '1. Sohbeti aç\n2. Arama kutusuna "gorev" yaz', adres: '/sohbet' });
  const k2 = await kartAc({ proje: 'api', baslik: 'Bozuk kart', durum: 'test' });
  await kartAc({ proje: 'web', baslik: 'Ödeme sağlayıcısı hangisi olsun?', durum: 'karar' });
  await kartAc({ proje: 'api', baslik: 'Biten iş', durum: 'bitti' });
  await s.goto(TABAN + '/sohbet');
  kontrol('özet: üç bölüm', await kosul(async () => (await s.locator('#ozet h3').allTextContents()).map(x => x.replace(/\d+$/, '')).join('|') === 'Cevabını bekliyor|Denemen gerekiyor|Sen yokken bitti'));
  kontrol('yazma kutusu görevlerin altında, ekranın dibinde', await s.evaluate(() => {
    const y = document.querySelector('#yazma-kutu').getBoundingClientRect();
    return document.querySelector('#karsilama').getBoundingClientRect().bottom <= y.top && innerHeight - y.bottom < 60; }));
  kontrol('özet taşmıyor', await s.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await s.screenshot({ path: `${CIKTI}/ozet.png` });
  await s.setViewportSize({ width: 1100, height: 560 });
  kontrol('kısa ekranda başlık ve özet erişilebilir', await s.evaluate(() => {
    const a = document.querySelector('#karsilama'); a.scrollTop = 0;
    return document.querySelector('.ilk-baslik').getBoundingClientRect().top >= a.getBoundingClientRect().top; }));
  await s.setViewportSize({ width: 1440, height: 900 });
  await t.goto(TABAN + '/sohbet');
  await kosul(async () => await t.locator('#ozet h3').count() === 3);
  kontrol('telefonda özet taşmıyor', await t.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await t.screenshot({ path: `${CIKTI}/ozet-mobil.png` });
  await s.locator(`#ozet a[href$="/pano#${k1}"]`).click();
  kontrol('özetten karta gidiliyor, adımlar listeli', await kosul(async () => (await s.locator('.deneme li').allTextContents()).join('|') === 'Sohbeti aç|Arama kutusuna "gorev" yaz'));
  kontrol('sayfa bağlantısı', (await s.getAttribute('.deneme a', 'href')).endsWith('/sohbet'));
  await bekle(250); await s.screenshot({ path: `${CIKTI}/deneme.png` });
  await s.click('#deneme-tamam');
  const durumu = id => s.evaluate(async ([kok, id]) => (await (await fetch(kok + '/pano/veri')).json()).kartlar.find(k => k.id === id), [TABAN, id]);
  kontrol('Çalışıyor → kart bitti', await kosul(async () => (await durumu(k1)).durum === 'bitti'));
  await s.goto(TABAN + '/sohbet'); await s.goto(TABAN + '/pano#' + k2);
  await s.click('#deneme-sorun'); await s.fill('#deneme-metin', 'düğme çalışmıyor'); await s.click('#deneme-ilet');
  kontrol('Sorun var → not ajana gitti', await kosul(async () => { const k = await durumu(k2); return k.durum === 'yapiliyor' && !!k.sohbet && k.notlar[0].metin.includes('düğme çalışmıyor'); }));
  // çalışma paneli: varsayılan kapalı; adımlar, dosyalar ve testler canlı
  const pd = `${CIKTI}/panel.txt`; fs.writeFileSync(pd, 'bir\nikinci\n');
  await s.goto(TABAN + '/sohbet');
  await s.fill('#metin', `araçsız test çalıştır dosya düzenle: ${pd}`); await s.press('#metin', 'Enter');
  kontrol('çalışma paneli kapalı başlıyor', await kosul(async () => await s.locator('#calisma-ac').isVisible()) && await s.locator('#calisma').isHidden());
  await s.click('#calisma-ac');
  kontrol('panel: süren adım', await kosul(async () => (await s.locator('.cp-simdi p').textContent({ timeout: 500 })).includes('npm run build'), 4000));
  await s.screenshot({ path: `${CIKTI}/panel-canli.png` });
  kontrol('panel: ajan beklemede', await kosul(async () => (await s.textContent('.cp-simdi')).includes('Ajan beklemede'), 10000));
  const et = async b => (await s.locator(`#calisma section:has(h3:has-text("${b}")) li`).allTextContents()).join('|');
  kontrol('testler: kanıtı olan geçti/hatalı, olmayan bitti', (await et('Testler')) === 'npm run buildbitti|python3 -m unittest2 hata|npm test12 geçti', await et('Testler'));
  kontrol('dosyalar: satır sayısıyla', (await et('Dosyalar')).startsWith('panel.txt+2 −1'), await et('Dosyalar'));
  await s.screenshot({ path: `${CIKTI}/panel.png` });
  const once = [await et('Testler'), await et('Dosyalar')].join();
  await s.reload();
  kontrol('yenileyince panel açık ve aynı', await kosul(async () => [await et('Testler'), await et('Dosyalar')].join() === once));
  kontrol('panel yazma alanını örtmüyor', await s.evaluate(() => document.querySelector('#yazma-kutu').getBoundingClientRect().right <= document.querySelector('#calisma').getBoundingClientRect().left));
  await s.click('#calisma-kapat');
  kontrol('panel kapanıyor', await s.locator('#calisma').isHidden());
  await t.goto(s.url()); await t.reload(); await kosul(async () => await t.locator('#calisma-ac').isVisible());
  await t.screenshot({ path: `${CIKTI}/panel-dugme-mobil.png` });
  await t.click('#calisma-ac'); await bekle(200);
  kontrol('telefonda panel tam genişlik', await t.evaluate(() => Math.round(document.querySelector('#calisma').getBoundingClientRect().width) === innerWidth));
  await t.screenshot({ path: `${CIKTI}/panel-mobil.png` });
  // dallandırma: mesajdan ve sondan; asıl sohbet aynı kalır
  await s.goto(TABAN + '/sohbet'); await s.fill('#metin', 'dal için birinci'); await s.press('#metin', 'Enter');
  const bitti = () => kosul(async () => await s.locator('.m-son .m-dal').count() === 1 && await s.locator('#durdur').isHidden(), 9000);
  await bitti(); await s.fill('#metin', 'dal için ikinci'); await s.press('#metin', 'Enter'); await bekle(300); await bitti();
  const asilAdres = s.url();
  await s.screenshot({ path: `${CIKTI}/dal-dugme.png` });
  await s.locator('.m-sar').last().hover();
  await s.locator('.m-sar').last().locator('button', { hasText: 'Dallandır' }).click();
  kontrol('mesajdan dal: metin yazma alanında, önceki konuşma duruyor', await kosul(async () => (await s.inputValue('#metin')) === 'dal için ikinci'
    && (await s.locator('.m-kullanici').count()) === 1 && (await s.textContent('#s-ad')).endsWith('· dal')));
  await s.fill('#metin', 'dalda başka yol'); await s.press('#metin', 'Enter'); await bekle(300);
  kontrol('dal yanıt veriyor', await bitti() && (await s.locator('.m-kullanici').count()) === 2);
  await s.screenshot({ path: `${CIKTI}/dal.png` });
  await s.locator('.m-son .m-dal').click();
  kontrol('sondan dal', await kosul(async () => (await s.textContent('#s-ad')).endsWith('· dal 2') && (await s.locator('.m-kullanici').count()) === 2));
  await s.goto('about:blank'); await s.goto(asilAdres);
  kontrol('asıl sohbet değişmedi', await kosul(async () => (await s.locator('.m-kullanici').allTextContents()).join('|') === 'dal için birinci|dal için ikinci'));
  // önce/sonra görseli
  const kom = (...x) => execFileSync(new URL('../deploy/goruntu', import.meta.url).pathname, x, { env: { ...process.env, NODE: process.execPath } });
  for (const [ad, zemin] of [['once', '#7a2e2e'], ['sonra', '#2e7a46']]) fs.writeFileSync(`${CIKTI}/${ad}.html`, `<body style="margin:0;background:${zemin};color:#fff;font:60px sans-serif;padding:80px">${ad}`);
  kom(`${CIKTI}/once.html`, `${CIKTI}/k-once.png`); kom(`${CIKTI}/sonra.html`, `${CIKTI}/k-sonra.png`);
  kontrol('goruntu komutu dosya üretiyor', fs.statSync(`${CIKTI}/k-once.png`).size > 1000 && fs.statSync(`${CIKTI}/k-sonra.png`).size > 1000);
  await s.goto(TABAN + '/sohbet'); await s.fill('#metin', `araçsız önce sonra: ${CIKTI}/k-once.png ${CIKTI}/k-sonra.png`); await s.press('#metin', 'Enter');
  kontrol('önce/sonra kartı, iki görsel yüklü', await kosul(async () => await s.locator('.karsi').count() === 1
    && await s.evaluate(() => [...document.querySelectorAll('.karsi-alan img')].filter(i => i.naturalWidth > 100).length === 2), 9000));
  kontrol('görseller ayrıca ek kart olmuyor, işaret görünmüyor', (await s.locator('.ek-kart').count()) === 0 && !(await s.textContent('#akis-ic')).includes('[['));
  await bitti();
  await s.locator('.karsi-alan input').fill('30');
  kontrol('kaydırınca sınır taşınıyor', (await s.locator('.karsi-alan').evaluate(e => e.style.getPropertyValue('--x'))) === '30%');
  await s.screenshot({ path: `${CIKTI}/once-sonra.png` });
  await s.locator('.karsi-islem button', { hasText: 'Olmuş' }).click();
  kontrol('Olmuş → ajana gitti, düğmeler kalktı', await kosul(async () => (await s.locator('.m-kullanici').last().textContent()).includes('Yeni görünüm olmuş') && (await s.textContent('.karsi-islem')) === 'Onayladın'));
  await bekle(300); await bitti(); await s.reload();
  kontrol('yenileyince karar duruyor', await kosul(async () => (await s.textContent('.karsi-islem')) === 'Onayladın'));
  // ajan profilleri: Ayarlar'da tanımla, yeni sohbette seç
  await s.goto(TABAN + '/ayarlar');
  await s.goto(TABAN + '/ayarlar#projeler');
  // projeler: renk ve simge; yeni proje kendiliğinden renk alır
  kontrol('projeler ayarda listeleniyor', await kosul(async () => await s.locator('.proje-satir').count() >= 5));
  await s.fill('#proje-yeni [name=ad]', 'Işık deneme'); await s.click('#proje-yeni button');
  const ps = s.locator('.proje-satir').last();
  kontrol('yeni proje renk ve simge alıyor', await kosul(async () => (await s.textContent('#proje-durum')) === 'Eklendi'
    && (await ps.locator('.proje-im').textContent()) === 'ID' && !!(await ps.locator('.proje-im').getAttribute('data-renk'))));
  await ps.locator('.renk-sec [data-renk=gul]').click();
  kontrol('proje rengi değişiyor', await kosul(async () => (await ps.locator('.proje-im').getAttribute('data-renk')) === 'gul'));
  await ps.locator('.simge').fill('★'); await ps.locator('.simge').blur();
  kontrol('proje simgesi değişiyor', await kosul(async () => (await ps.locator('.proje-im').textContent()) === '★'));
  await s.screenshot({ path: `${CIKTI}/projeler.png` });
  await s.goto(TABAN + '/pano');
  kontrol('Pano sekmesinde proje simgesi', await kosul(async () => (await s.locator('.sekme:has-text("Işık deneme") .proje-im').textContent()) === '★'));
  await s.screenshot({ path: `${CIKTI}/pano-renk.png` });
  await s.goto(TABAN + '/ayarlar#profiller'); await s.reload();
  await s.click('#profil-ekle');
  const pk = s.locator('.profil-kart').last();
  await pk.locator('[name=ad]').fill('Kod gözden geçirici');
  await pk.locator('[name=aciklama]').fill('Farkı okur, bulguları önem sırasıyla listeler');
  await pk.locator('[name=istem]').fill('Değişiklik yapma. Farkı oku; hata, güvenlik açığı ve gereksiz karmaşıklık ara.');
  await pk.locator('[name=model]').selectOption('sonnet');
  await pk.locator('[name=izin]').selectOption('duzenlemesiz');
  await s.click('#profil-kaydet');
  kontrol('profil kaydedildi', await kosul(async () => (await s.textContent('#profil-durum')) === 'Kaydedildi'));
  await s.locator('.profil-kart').last().scrollIntoViewIfNeeded();
  await s.screenshot({ path: `${CIKTI}/profiller.png` });
  await s.goto(TABAN + '/sohbet');
  await s.click('#yeni-ac');
  await s.click('#ilk-secenek');
  kontrol('yeni sohbette profil seçimi', await kosul(async () => await s.locator('#profil-sec-et').isVisible()));
  await s.selectOption('#yeni-form [name=profil]', 'Kod gözden geçirici');
  kontrol('profil açıklaması', (await s.textContent('#profil-aciklama')).includes('dosya düzenlemez'));
  await s.fill('#yeni-form [name=dizin]', '/tmp');
  await s.fill('#yeni-form [name=ad]', 'İnceleme');
  await s.screenshot({ path: `${CIKTI}/profil-sec.png` });
  await s.click('#yeni-form button[type=submit]');
  kontrol('sohbette profil rozeti', await kosul(async () => (await s.textContent('#s-profil')) === 'Kod gözden geçirici' && await s.locator('#s-profil').isVisible()));
  kontrol('model seçiminde profil', (await s.locator('#model-sec option').first().textContent()) === 'Profil (Sonnet)');
  // öğrenen beceriler: ajan önerir, kullanıcı onaylar
  await s.fill('#metin', 'beceri öner'); await s.press('#metin', 'Enter');
  kontrol('beceri öneri kartı', await kosul(async () => await s.locator('.beceri-kart').count() === 1, 9000));
  await s.locator('.beceri-kart').scrollIntoViewIfNeeded();
  await s.screenshot({ path: `${CIKTI}/beceri-oneri.png` });
  await kosul(async () => await s.locator('#durdur').isHidden(), 9000);
  await s.locator('.beceri-kart button', { hasText: 'Kaydet' }).click();
  kontrol('onay sonrası durum', await kosul(async () => (await s.textContent('.beceri-kart .bk-islem')).includes('ajan yazıyor')));
  kontrol('ajana yazma talimatı gitti', await kosul(async () => (await s.locator('.m-kullanici').last().textContent()).includes('SKILL.md')));
  // zengin önizleme: Mermaid, KaTeX, HTML önizleme (betik çalışmaz)
  await kosul(async () => await s.locator('#durdur').isHidden() && await s.locator('#sira').isHidden(), 9000);
  await s.fill('#metin', 'zengin göster'); await s.press('#metin', 'Enter');
  kontrol('Mermaid diyagramı çizildi', await kosul(async () => await s.locator('.diyagram svg').count() === 1, 15000),
    hatalar.join(' | ') + ' // ' + (await s.locator('.m-claude', { hasText: 'Akış' }).count()) + ' ' + (await s.locator('.m-kullanici').allTextContents()).slice(-3).join(' / ').slice(0, 600));
  kontrol('formüller çizildi', await kosul(async () => await s.locator('.m-claude .katex').count() >= 2, 8000));
  await s.locator('.kod-onizle').last().click();
  kontrol('HTML önizleme çerçevesi', await kosul(async () => await s.locator('iframe.kod-cerceve').count() === 1));
  const cerceve = s.frameLocator('iframe.kod-cerceve');
  kontrol('çerçevede içerik', await kosul(async () => (await cerceve.locator('h1').textContent()) === 'Merhaba'));
  kontrol('çerçevede betik çalışmadı', (await s.title()) !== 'kaçtı');
  await s.locator('.diyagram').scrollIntoViewIfNeeded();
  await s.screenshot({ path: `${CIKTI}/zengin-onizleme.png` });
  // model karşılaştırma
  kontrol('menüde Karşılaştır', await s.locator('header.ust nav a[href$="/karsilastir"]').isVisible());
  await s.click('header.ust nav a[href$="/karsilastir"]');
  await s.waitForURL(/\/karsilastir/);
  await s.fill('#ks-form [name=soru]', 'Kısa bir selam yaz araçsız');
  await s.fill('#ks-form [name=dizin]', '/tmp');
  await s.click('#ks-form button[type=submit]');
  kontrol('iki kolon', await kosul(async () => await s.locator('.ks-kolon').count() === 2));
  kontrol('iki model de yanıtladı', await kosul(async () => (await s.locator('.ks-kolon .hz-md').count()) >= 2
    && (await s.locator('.ks-durum.hazir').count()) === 2, 12000));
  kontrol('kolon başlıkları', (await s.locator('.ks-bas strong').allTextContents()).join(',') === 'Opus,Sonnet');
  kontrol('listede karşılaştırma', await s.locator('.ks-liste a[aria-current]').count() === 1);
  await s.screenshot({ path: `${CIKTI}/karsilastir.png` });
  await s.fill('#ks-yaz textarea', 'ikinci soru araçsız'); await s.press('#ks-yaz textarea', 'Enter');
  kontrol('ikisine de gitti', await kosul(async () => (await s.locator('.ks-kullanici', { hasText: 'ikinci soru' }).count()) === 2, 9000));
  await s.goto(TABAN + '/hafiza');
  kontrol('Hafıza\'da beceriler', await kosul(async () => await s.locator('.hz-liste a[href="#beceri:sunucu-dagitimi"]').count() === 1));
  await s.click('.hz-liste a[href="#beceri:sunucu-dagitimi"]');
  kontrol('beceri açıldı', await kosul(async () => (await s.locator('.hz-md h1').textContent()) === 'Sunucu dağıtımı'));
  await s.screenshot({ path: `${CIKTI}/hafiza-beceri.png` });
  kontrol('sayfa hatası yok', hatalar.length === 0, hatalar.join(' | '));
} finally { await tarayici.close(); }
const ok = sonuclar.filter(Boolean).length;
console.log(`hafıza: ${ok}/${sonuclar.length}`);
if (ok !== sonuclar.length) process.exit(1);
