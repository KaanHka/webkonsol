// Passkey uçtan uca: Chrome'un sanal authenticator'ı (CDP WebAuthn) ile ekle → çıkış → passkey ile giriş → sil.
// tests/e2e_passkey.sh çalıştırır.
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_CORE || '/root/.npm/_npx/705bc6b22212b352/node_modules/playwright-core');
const { TABAN, ANAHTAR, SIFRE, AYAR, CIKTI } = process.env;
const sonuclar = [];
const kontrol = (ad, tamam, ek = '') => { sonuclar.push(!!tamam); console.log(`${tamam ? 'TAMAM' : 'HATA '}  ${ad}${ek ? ' — ' + ek : ''}`); };
function b32(s) {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'; let bit = '';
  for (const c of s.replace(/=+$/, '')) bit += A.indexOf(c).toString(2).padStart(5, '0');
  const b = []; for (let i = 0; i + 8 <= bit.length; i += 8) b.push(parseInt(bit.slice(i, i + 8), 2));
  return Buffer.from(b);
}
function totp() {
  const b = Buffer.alloc(8); b.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 1000 / 30)));
  const h = crypto.createHmac('sha1', b32(ANAHTAR)).update(b).digest(); const o = h[h.length - 1] & 15;
  return String((h.readUInt32BE(o) & 0x7fffffff) % 1e6).padStart(6, '0');
}
function adimiSifirla() { const a = JSON.parse(fs.readFileSync(AYAR, 'utf8')); a.totp.son_adim = -1; fs.writeFileSync(AYAR, JSON.stringify(a)); }

const tarayici = await chromium.launch({ headless: true });
try {
  const sayfa = await (await tarayici.newContext()).newPage();
  const cdp = await sayfa.context().newCDPSession(sayfa);
  await cdp.send('WebAuthn.enable');
  const { authenticatorId } = await cdp.send('WebAuthn.addVirtualAuthenticator', { options: {
    protocol: 'ctap2', transport: 'internal', hasResidentKey: true, hasUserVerification: true, isUserVerified: true,
    automaticPresenceSimulation: true } });

  await sayfa.goto(TABAN + '/giris');
  kontrol('giriş sayfasında passkey düğmesi görünür', await sayfa.isVisible('#passkey-dugme'));
  await sayfa.fill('input[name=k]', 'yonetici'); await sayfa.fill('input[name=s]', SIFRE);
  adimiSifirla(); await sayfa.fill('input[name=kod]', totp());
  await Promise.all([sayfa.waitForNavigation(), sayfa.click('button[type=submit]')]);

  await sayfa.goto(TABAN + '/guvenlik');
  kontrol('menüde Güvenlik bağlantısı', await sayfa.locator('header nav a', { hasText: 'Güvenlik' }).count() === 1);
  kontrol('boş liste', (await sayfa.textContent('#pk-liste')).includes('Henüz passkey yok'));
  await sayfa.fill('#pk-form input[name=ad]', 'Test cihazı');
  adimiSifirla(); await sayfa.fill('#pk-form input[name=kod]', totp());
  await sayfa.click('#pk-form button');
  await sayfa.waitForFunction(() => document.getElementById('pk-liste').textContent.includes('Test cihazı') ||
    document.getElementById('pk-hata').textContent, null, { timeout: 8000 });
  kontrol('passkey eklendi', (await sayfa.textContent('#pk-liste')).includes('Test cihazı'), await sayfa.textContent('#pk-hata'));
  const { credentials } = await cdp.send('WebAuthn.getCredentials', { authenticatorId });
  kontrol('authenticator\'da keşfedilebilir anahtar', credentials.length === 1 && credentials[0].isResidentCredential);
  await sayfa.screenshot({ path: `${CIKTI}/guvenlik.png`, fullPage: true });

  await sayfa.goto(TABAN + '/cikis');
  await sayfa.waitForSelector('#passkey-dugme');
  await Promise.all([sayfa.waitForURL(u => !u.pathname.endsWith('/giris'), { timeout: 8000 }), sayfa.click('#passkey-dugme')]);
  kontrol('passkey ile giriş yapıldı', (await sayfa.request.get(TABAN + '/passkey/liste')).ok());
  await sayfa.screenshot({ path: `${CIKTI}/giris-sonrasi.png` });

  await sayfa.goto(TABAN + '/guvenlik');
  const sil = sayfa.locator('#pk-liste button', { hasText: 'Sil' });
  await sil.click(); await sayfa.locator('#pk-liste button', { hasText: 'Emin misin?' }).click();
  await sayfa.waitForFunction(() => document.getElementById('pk-liste').textContent.includes('Henüz passkey yok'), null, { timeout: 5000 });
  kontrol('passkey silindi', true);

  await sayfa.goto(TABAN + '/cikis');
  await sayfa.click('#passkey-dugme');
  await sayfa.waitForFunction(() => document.getElementById('passkey-hata').textContent, null, { timeout: 8000 });
  kontrol('silinen passkey ile giriş reddedildi', sayfa.url().endsWith('/giris'), await sayfa.textContent('#passkey-hata'));
  await sayfa.goto(TABAN + '/giris');
  await sayfa.screenshot({ path: `${CIKTI}/giris.png` });
} finally { await tarayici.close(); }
const hata = sonuclar.filter(x => !x).length;
console.log(`${sonuclar.length - hata}/${sonuclar.length} passkey kontrolü geçti`);
process.exit(hata ? 1 : 0);
