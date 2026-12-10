# Webkonsol — sunucundaki Claude Code'u telefondan yönet

**Kendi Linux sunucuna kurduğun, tarayıcıdan ve telefondan açılan bir yönetim paneli: terminal, Claude Code
sohbeti, Claude'un kendi tuttuğu iş panosu ve kalıcı hafıza tek yerde. Telegram botu ve davetli ek hesaplar dahil.**

Webkonsol bir Claude Code'u uzaktan kullanma sistemi. Sunucuna kurulur; sonra bilgisayar başında olmasan da telefondan
"şu sayfayı düzelt", "logları incele", "yeni özelliği ekle" diye yazarsın. İşi sunucunda çalışan Claude Code yapar:
dosyalarına, depolarına, komutlarına erişir. Ne yaptığını canlı izlersin. İstersen aynı konuşmayı terminalde açıp
klavyeden sürdürürsün.

### Neden?

Claude Code güçlü ama terminale bağlı: bilgisayardan kalkınca iş durur, birden çok işi takip etmek zorlaşır, oturum
kapanınca bağlam kaybolur. Webkonsol bu üç sorunu çözer:

1. **Her yerden erişim.** Şifre + Google Authenticator ile korunan bir web sayfası; telefonda da rahat çalışır.
   Telegram'dan da yazabilir, iş bitince bildirim alabilirsin.
2. **İşler kendiliğinden takip edilir.** Her isteğin bir kart olur. Kartı Claude kendisi açar, "Yapılıyor"a çeker,
   bitirince "Test"e ya da "Bitti"ye taşır. Sana bir şey sorması gerekirse seçenekli bir karar kartı açar; sen
   bir seçeneğe dokunursun, cevabın doğrudan ona gider.
3. **Hiçbir şey unutulmaz.** Claude her aşamada ne istendiğini, ne yaptığını, ne kaldığını Markdown notlarına
   yazar. Oturum kesilse de sonraki oturum nottan devam eder.

### Neler var

- **Sohbet:** Claude Code ile mesajlaşma ekranı. Yanıt canlı akar, çalıştırdığı her komut bir zaman çizgisinde
  görünür. Çalışırken yazdığın mesaj sıraya girer; durdurabilir, geri alabilir, görsel ve belge ekleyebilirsin.
  Arayüzde Claude'un adı **Ajan**.
- **Canlı durum:** yanıtın altında "Ajan düşünüyor", "Ajan yazıyor", "Ajan çalışıyor" göstergesi ve süre;
  yazarken metnin sonunda imleç.
- **Alt ajanlar:** ajan işi alt ajanlara bölüp aynı anda çalıştırabilir. Her alt ajan kendi kartında: ne yaptığı,
  kaç adım attığı, şu an hangi adımda olduğu; üstte "3 alt ajan · 2 çalışıyor" özeti.
- **Model ve efor:** her sohbetin modelini ve eforunu yazma kutusundan tek dokunuşla değiştir; **Oto** seçiliyken
  sunucunun varsayılan modeli yanında yazar, örneğin "Oto (Opus)".
- **Hazır istemler:** sık yazdıklarını kaydet, sohbette `/` yazınca seç. Kod bloklarında Kopyala düğmesi ve renklendirme.
- **Mesajdan kart ve dışa aktarma:** mesajı tek dokunuşla Pano kartına çevir; sohbeti Markdown ya da PDF olarak al.
- **Claude'dan dosya al:** Claude bir PDF, sunum, tablo ya da görsel hazırladığında dosya mesajın içinde önizlemeli
  bir kart olarak çıkar. Karta dokununca yeni sekmede açılır, ⤓ ile indirilir. Senin eklediğin dosyalar da aynı
  kartla görünür. Telegram'dan başlattığın işte dosya bota fotoğraf ya da belge olarak da gelir.
- **Pano:** proje/karar panosu: Karar bekliyor → Yapılıyor → Sırada → Test → Beklemede → Bitti. Bir sohbette
  birden çok kart olabilir; karttan "Claude'a gönder" ile iş başlatılır.
- **Terminal:** sunucudaki GNU screen oturumları tarayıcıda (paylaşımlı `screen -x`). Bir sohbeti tek tuşla
  screen'de açıp terminalden sürdürebilirsin; terminalde yazdıkların sohbete de düşer.
- **Değişiklik özeti:** Claude dosya değiştirdiğinde turun sonunda "3 dosya değişti +12 −4" kartı çıkar;
  dosyaya dokununca farkı satır satır görürsün. Telegram özetinde de dosya adları yazar.
- **Sohbetlerde arama:** eski sohbetlerin başlığında ve mesajlarında ara. Türkçe harf ve büyük/küçük harf fark
  etmez ("isik" yazınca "Işık" da bulunur); sonuca dokununca o mesaja gidilir ve vurgulanır.
- **Rutinler:** "her hafta içi 09:00'da logları tara" gibi zamanlanmış işler. Her çalıştırma kendi sohbetini açar,
  sonuç Telegram'a gelir (istersen yalnız sorun varsa). Durdurma, düzenleme ve "Şimdi çalıştır" var.
- **Kart yorumları:** Pano kartına Claude için yorum yaz; Claude o kartın işine döndüğünde okunmamış yorumları
  alır, kartta "✓ Ajan okudu" görünür.
- **Sunucu durumu:** üst çubukta CPU, bellek ve disk göstergesi. Disk %90'ı geçince Telegram'a uyarı gelir.
- **Ayarlar:** Oturumlar, Pano, Notlar ve yukarıdaki her özellik tek dokunuşla açılıp kapanır.
- **Telegram botu:** Pano özeti, kart açma, karar verme, sohbete yazma ve bildirimler.
- **Ek hesaplar:** davet linkiyle ikinci bir kişi. Ayrı ve yalıtılmış bir Linux kullanıcısı olur, yalnız kendi
  klasöründe çalışır, senin oturumlarını göremez; sen onunkileri görürsün. Claude onu da hatırlar: sohbetleri
  kendi geçmiş dosyasına yazılır, her yeni sohbette profili Claude'a verilir. Sohbet listesinde her hesabın kendi
  sekmesi vardır.

Yalnız Python standart kütüphanesiyle yazıldı, bağımlılık yok. Arayüz Türkçe.

> **English.** Webkonsol is a self-hosted web panel for running **Claude Code on your own Linux server from a
> browser or phone**. It combines a chat UI for Claude Code (live tool-call timeline, thinking/writing indicator, parallel sub-agents shown as cards, message queue, attachments, change summaries with diffs, and files Claude makes for you shown as preview cards), scheduled routines, chat search, a settings page to toggle every feature, a
> project/decision board that Claude **maintains by itself** (it opens, moves and closes cards and asks you
> multiple-choice questions), persistent Markdown memory so work survives session restarts, a browser terminal for
> GNU screen sessions (a chat can be continued in the terminal and vice versa), a Telegram bot, and invite-only extra
> accounts isolated as separate Linux users. Pure Python standard library, password + TOTP login, Turkish UI.
> It gives root shell access through the browser, so read the security section before installing.

## Ekranlar

**Sohbet:** ajanın yanıtları, komutların zaman çizgisi, alt ajan kartları

![Sohbet](docs/sohbet.png)

**Model, efor ve hazır istemler:** her sohbete ayrı model/efor; `/` ile kayıtlı istemler

![Model ve efor seçimi, hazır istemler](docs/istem-model.png)

**Kod blokları ve mesajdan kart:** renkli kod, tek dokunuşla kopyala; bir mesajdan Pano kartı aç

| | |
|---|---|
| ![Kod bloğu](docs/kod-blogu.png) | ![Kart yap](docs/kart-yap.png) |

**Alt ajanlar:** aynı anda çalışan iki alt ajan, her biri ne yaptığıyla; altta canlı durum göstergesi

![Alt ajanlar](docs/alt-ajanlar.png)

**Değişiklik özeti:** turun sonunda değişen dosyalar ve renkli fark

![Değişiklik özeti](docs/degisiklik-ozeti.png)

**Rutinler ve Ayarlar:** zamanlanmış işler, istersen yalnız sorun varsa bildirim; her bölümü ve özelliği açıp kapatma

| | |
|---|---|
| ![Rutinler](docs/rutin-bildirim.png) | ![Ayarlar](docs/ayarlar.png) |

**Arama ve kart yorumları**

| | |
|---|---|
| ![Arama](docs/arama.png) | ![Kart yorumları](docs/kart-yorumu.png) |

**Pano:** proje sekmeleri, karar bekleyenler, sütunlar

![Pano](docs/pano.png)

**Dosya kartları:** Claude'un hazırladığı görsel, sunum, tablo ve metin; dokun aç, ⤓ indir

![Dosya kartları](docs/dosya-kartlari.png)

**Telefonda:** ☰ menü, sade sohbet başlığı

<p align="center"><img src="docs/mobil-menu.png" alt="Telefonda menü" width="320"></p>

## Nasıl çalışır

```
Tarayıcı / telefon ──HTTPS──> Caddy :443   (yalnız gizli yol; başka her şey 404, noindex)
                                  │
                                  ▼
                    giris.py 127.0.0.1:7682   şifre + 2FA, sayfalar, Pano, Sohbet, Telegram
                       │                  │
          oturum geçerliyse          sohbet mesajı
                       ▼                  ▼
     ttyd (unix soket, TCP yok)     claude -p (akışlı JSON)
                       │
                       ▼
          screen-baglan <ad> → screen -x <ad>
```

- Dışarı açık tek kapı Caddy'dir; giris.py yalnız 127.0.0.1'de dinler, ttyd'nin TCP portu yoktur.
- Adres tahmin edilemeyen bir "gizli yol" altındadır (`https://alan-adin/<gizli-yol>/`); başka her yol 404 döner.
- Giriş: kullanıcı adı + şifre + Google Authenticator (TOTP) kodu.

## Gereksinimler

- Debian/Ubuntu benzeri, systemd'li bir Linux sunucusu ve root erişimi
- Python 3.11+, GNU screen, [ttyd](https://github.com/tsl0922/ttyd) (1.7+), [Caddy](https://caddyserver.com) (HTTPS için)
- Sunucuya yönlenen bir alan adı
- Sohbet ve Pano için: sunucuda [Claude Code](https://docs.claude.com/en/docs/claude-code) kurulu ve giriş yapılmış (`claude`)
- İsteğe bağlı: Telegram botu (BotFather'dan anahtar)

```bash
apt install python3 screen ttyd caddy
```

> Debian'ın `ttyd` paketi kendi servisini açar (`lo:7681`, `login`). Webkonsol ttyd'yi kendisi başlatır; o servisi
> kapat: `systemctl disable --now ttyd && systemctl mask ttyd`.

## Kurulum

```bash
git clone https://github.com/KaanHka/webkonsol.git && cd webkonsol
sudo python3 ayar.py kurulum-linki --alan konsol.ornek.com   # ayar + gizli yol + tek kullanımlık kurulum bağlantısı
sudo ./kur.sh --caddy                                        # /opt/webkonsol, systemd servisleri, Caddy
```

1. `kurulum-linki` çıktısındaki bağlantıyı aç; kullanıcı adı ve şifreni belirle, QR kodu Google Authenticator ile okut.
   Şifre ve 2FA anahtarı hiçbir yerde düz metin olarak durmaz; bağlantı tek kullanımlıktır ve süresi dolar.
2. Sonraki güncellemelerde yalnız `sudo ./kur.sh`.
3. Caddy sertifikayı 443 üzerinden (TLS-ALPN) alır; 80 portunun açık olması gerekmez.

Ayar ve sırlar `/etc/webkonsol/` (700) altında durur: `ayar.json` (şifre özeti, 2FA anahtarı, gizli yol, alan adı),
isteğe bağlı `telegram.json`. Çalışma verisi (oturumlar, sohbetler, pano, günlükler) `/var/lib/webkonsol/` (700).
Bunların hiçbiri depoya girmez.

## Kullanım

### Oturumlar (terminal)

Ana sayfa açık screen oturumlarını listeler. Birine tıklayınca terminali açılır. "Yeni oturum" ad, kabuk ya da
Claude ve çalışma dizini sorar. "Kapat" ikinci tıkla `screen -X quit` yapar. Oturumlar kendi systemd scope'unda açılır;
webkonsol yeniden başlasa da kapanmaz.

### Sohbet (Claude Code)

`<gizli-yol>/sohbet`: solda sohbetler, sağda konuşma. Her yanıtı ekransız bir `claude -p` süreci verir:

```
claude -p --input-format stream-json --output-format stream-json --verbose --include-partial-messages \
       --replay-user-messages --permission-mode auto --append-system-prompt <sohbet notu> \
       (ilk mesaj: --session-id <uuid>; sonrakiler: --resume <uuid>)
```

- Yanıt canlı akar; araç çağrıları tek satır görünür, tıklayınca sonucu açılır. Turun ve komutun süresi canlı sayar.
- Claude çalışırken yazdığın mesaj sıraya girer ve aynı sürece iletilir; "Çıkar" ile geri çekilir.
  "Hemen gönder" (Shift+Enter) süren yanıtı keser.
- "Geri al" konuşmayı o mesajın öncesine sarar (dosya değişiklikleri geri alınmaz).
- Görsel (PNG/JPEG/GIF/WebP) ve belge (PDF, Office, OpenDocument, RTF, metin; 20 MB) eklenebilir. Tür içerikten
  denetlenir, makrolu Office dosyası reddedilir, Office belgeleri tarayıcıda açılmaz, yalnız indirilir.
- Claude dosya vermek için yanıtına kendi satırında `[[dosya: /mutlak/yol]]` yazar; sunucu dosyayı aynı denetimden
  geçirip sohbete ekler, satırın yerine kart koyar. Eklenemeyen dosya için mesaja kısa bir uyarı düşer. Üye
  hesabında dosya üyenin kendisi olarak okunur, yalnız onun okuyabildiği dosya verilebilir.
- Kartlarda görselin küçük resmi, PDF ve metnin ilk sayfası görünür; Office dosyaları tür etiketiyle çıkar. PDF
  tarayıcının kendi görüntüleyicisinde, metin `sandbox` içinde düz metin olarak açılır.
- "Screen oluştur / Screen'e gir" aynı konuşmayı terminalde açar; web'den ve terminalden sırayla aynı konuşma sürer.
- İzin modu `auto`: riskli komutları Claude Code'un sınıflandırıcısı durdurur, Claude bunu sohbette söyler.
- Aynı anda en çok 3 Claude süreci; fazlası sırada bekler.

### Pano

`<gizli-yol>/pano` sayfası ve komut satırındaki `pano` komutu aynı veriyi kullanır.

- Kartın başlığı, özeti, açıklaması (`Ne:` / `Neden önemli:` / `Şu anki durum:` / `Senden beklenen:` / `Teknik not:`),
  önceliği, screen oturumu ve notları olur. Karar kartı seçenek taşır; seçtiğin karar istersen doğrudan Claude'a gider.
- "Claude'a gönder" kartı görev olarak gönderir: kartın sohbeti sürer ya da yenisi açılır.
- Sohbetlerin Claude'u `pano` ile kartları kendisi açar/taşır/kapatır. Bir sohbette birden çok kart olabilir.
- Yanıtın sonunda bir denetim çalışır (`pano tur-sonu`, Claude Code Stop kancası): iş yapılmış ama Pano ya da hafıza
  güncellenmemişse Claude bir kez geri çevrilir.
- Yazmalar dosya kilidiyle (`flock` + geçici dosya + `os.replace`) yapılır; web ve komut satırı aynı anda yazınca veri bozulmaz.

```bash
pano ozet                     # sütunlara göre özet
pano --yazan Claude-gorev ekle --proje genel --baslik "Giriş sayfasını sadeleştir" --durum karar \
     --secenek "Tek sütun" --secenek "İki sütun"
pano guncelle 12 --durum test
pano not 12 "Deploy edildi, tarayıcıda denenecek"
pano --help
```

Projeler: ilk pano tek "Genel" projeyle başlar. `pano proje "Ad"` ya da web'den eklenir. Kurulumda toplu vermek için
`PANO_PROJELER="web:Web sitesi,api:API"`.

### Kalıcı hafıza

Claude'a verilen sohbet notu her işte "ne istendi, ne yapıldı, ne kaldı" bilgisini hafıza klasörüne
(`WEBKONSOL_HAFIZA`, varsayılan `/root/memory`) yazmasını söyler. Pano her değişiklikte bu klasöre
`proje-durum-panosu.md` özetini de yazar. Böylece yeni bir oturum, kesilen işi nottan sürdürebilir.
Kendi kurallarını `kurallar.md` olarak oraya koyabilirsin; görev metinleri Claude'dan önce onu okumasını ister.

### Telegram botu

```bash
echo '{"token": "<BotFather anahtarı>"}' | sudo tee /etc/webkonsol/telegram.json && sudo chmod 600 /etc/webkonsol/telegram.json
sudo systemctl restart webkonsol-giris
sudo python3 /opt/webkonsol/ayar.py telegram-eslestir      # 6 haneli kod → bota: /start <kod>
```

Bot yalnız eşleştirilmiş tek özel sohbetle konuşur (uzun yoklama; gelen bağlantı gerekmez). Komutlar:
`/ozet /bekleyen /kart 12 /ekle proje Başlık /not 12 metin /karar 12 metin /gonder 12 /gorevler /sohbetler /yeni ad
/aktif /hemen metin /geri /devam /dur`. Komut olmayan metin ve fotoğraf seçili sohbete gider, yanıt bota döner.
Karar seçenekleri düğme olarak gelir.

### Ek hesaplar

```bash
sudo python3 /opt/webkonsol/ayar.py hesap-linki     # süresiz; hesap açılınca geçersiz olur
sudo python3 /opt/webkonsol/ayar.py hesaplar
```

- Davetle açılan hesap ayrı bir Linux kullanıcısıdır (`wk-<ad>`, ev klasörü 700). Shell'i, screen'leri ve Claude
  süreçleri kendi kullanıcısıyla, korumalı systemd birimlerinde çalışır: `ProtectProc=invisible` (başkasının
  süreçlerini görmez), `NoNewPrivileges` (sudo yok), `PrivateTmp`, `ProtectSystem=full`, bellek/süreç sınırı.
- Kendi screen'lerini, sohbetlerini, Pano'sunu ve notlarını görür; yöneticininkileri göremez. Terminal bağlantısı
  da yalnız kendi oturumlarına açılır.
- Yönetici hepsini görür: Pano'da hesap seçicisi, Sohbet listesinde hesap etiketi, Oturumlar'da onun screen'leri.
- Üye Telegram bildirimi göndermez.
- Üyenin her sohbet turu `~/hafiza/sohbet-gecmisi.md`'ye otomatik yazılır; `~/hafiza/kullanici.md` profili ve son
  sohbetler her yeni sohbette Claude'a verilir; Claude kişiyi tanır ve yeni öğrendiğini profile işler.
- Claude: üye, sunucudaki Claude oturumunun **o anki erişim anahtarıyla** çalışır (yönetici aboneliği). Sunucu bu
  anahtarı dakikada bir üyenin `~/.claude/.credentials.json` dosyasına yazar; çalışan Claude dosya değişince yenisini
  kendisi okur. Yenileme anahtarı asla verilmez (kopyalanırsa iki taraf birbirini düşürür). Not: üye bu birkaç saatlik
  anahtarı kendi klasöründe okuyabilir. İstersen bunun yerine ayrı bir uzun süreli anahtar ver
  (`claude setup-token` çıktısını `/etc/webkonsol/claude-uye-token`'a koy).

## Yapılandırma

| Değişken | Varsayılan | Ne |
|---|---|---|
| `WEBKONSOL_AYAR` | `/etc/webkonsol/ayar.json` | şifre özeti, 2FA, gizli yol, alan adı |
| `WEBKONSOL_VERI` | `/var/lib/webkonsol` | oturumlar, sohbetler, pano, günlükler |
| `WEBKONSOL_HAFIZA` | `/root/memory` | Claude'un kalıcı notları |
| `WEBKONSOL_CALISMA` | `/root/work` | yeni oturum/sohbet formunda önerilen klasörler |
| `WEBKONSOL_CLAUDE` | `/usr/local/bin/claude` | Claude Code çalıştırılabilir dosyası |
| `PANO_PROJELER` | `genel:Genel` | yeni panonun projeleri |

Kart için açılan sohbetin çalışma dizini: `/var/lib/webkonsol/proje-dizinleri.json` (`{"web": "/root/work/site"}`);
yoksa `/root`.

## İşletim

- Şifre ya da telefon değişti: `ayar.py kurulum-linki` → yeni bağlantı. Kullanılınca eski şifre, 2FA ve açık oturumlar düşer.
- Engel kaldırma: `ayar.py engelleri-sifirla`. Durum: `ayar.py durum`.
- Günlükler: `/var/lib/webkonsol/giris.log`, `oturum.log`, `journalctl -u webkonsol-giris -u webkonsol-ttyd -u caddy`.
- Sohbetin içinden güncelleme (giris yeniden başlayınca süren yanıt kesilir): `deploy/bosta-kur.sh` çalışan yanıt
  kalmayınca `kur.sh`'ı çalıştırır, sağlık denetimi geçmezse önceki sürüme döner:
  `systemd-run --collect --unit=webkonsol-bosta-kur <depo>/deploy/bosta-kur.sh`.

## Güvenlik

**Webkonsol tarayıcıdan root kabuğu demektir.** Yönetici oturumları ve yöneticinin Claude'u root olarak çalışır.
Kurmadan önce bunu bil; kapıyı küçük tutmak için:

- Dışarı açık yalnız Caddy 443. giris.py 127.0.0.1'de; ttyd'nin TCP portu yok, soketi yalnız root'un dizininde.
- Şifre PBKDF2-HMAC-SHA256 (600.000 tur). 2FA kodu ±30 sn kabul edilir, aynı kod ikinci kez geçmez.
- IP başına 3 hatalı deneme → 1 gün engel (kalıcı kayıt). Geçersiz kurulum/davet bağlantısı da hata sayılır.
- Çerez `Secure; HttpOnly; SameSite=Strict`, 12 saat; diskte yalnız SHA-256 özeti. Sayfalarda CSP nonce,
  yabancı `Origin`'li POST 403, JSON uçları `application/json` ister.
- Gerçek IP Caddy'nin `X-Real-IP`'sinden; `CF-Connecting-IP`'ye yalnız istek bir Cloudflare adresinden geldiyse güvenilir.
- Ek hesaplar ayrı Linux kullanıcısı ve korumalı systemd birimleriyle yalıtılır; root, üyenin klasörüne yazarken
  sembolik bağ izlemez.
- Claude `--permission-mode auto` ile çalışır: sınıflandırıcı riskli işlemleri durdurur ama bu bir güvenlik sınırı
  değildir. Sunucuda Claude'un erişmemesi gereken sırlar tutuyorsan buna göre düzenle.

Bir açık bulursan lütfen herkese açık issue yerine depo sahibine özel olarak bildir.

## Testler

```bash
python3 -m unittest discover -s tests   # birim + sunucu + Pano + sohbet + Telegram (sahte ttyd, sahte claude, sahte Telegram API)
tests/e2e.sh [çıktı-dizini]             # gerçek ttyd + headless Chrome (konsol, Pano, Sohbet)
sudo tests/e2e_hesap.sh [çıktı-dizini]  # ek hesap: gerçek geçici Linux kullanıcısı açar, sonunda siler
```

e2e testleri Node 22 ve playwright-core ister (`NODE`, `PW_CORE` ile yol verilir).

## Dosyalar

| Dosya | Ne |
|---|---|
| `giris.py` | HTTP sunucusu: giriş, kurulum/davet, sayfalar, Pano/Sohbet uçları, ttyd'ye HTTP/WebSocket aktarımı |
| `guvenlik.py` | PBKDF2, TOTP (RFC 6238), gerçek IP, hatalı giriş kilidi, oturum deposu |
| `arayuz.py` | Sayfa şablonları, CSS, ortak betikler |
| `ayar.py` | `kurulum-linki`, `hesap-linki`, `hesaplar`, `durum`, `engelleri-sifirla`, `oturumlari-kapat`, `telegram-eslestir` |
| `oturum.py` | screen oturumlarını listeleme, açma, kapatma |
| `hesap.py` | ek hesaplar: Linux kullanıcısı, korumalı birimler, screen'ler, hafıza ve Claude anahtarı |
| `sohbet.py` | Claude sohbetleri: süreç yönetimi, sıra, canlı olaylar, kayıt |
| `sohbet_screen.py` | sohbetin konuşmasını screen penceresinde açan sarmal |
| `pano.py` | Pano'nun veri/işlem modülü ve `pano` komutu |
| `telegram_bot.py` | Telegram botu (giris süreci içinde) |
| `dosya.py` | belge türü ve içerik denetimi |
| `ozellik.py` | Ayarlar'da açılıp kapanan özelliklerin listesi |
| `rutin.py` | zamanlanmış işler (rutinler) |
| `sunucu_durum.py` | CPU, bellek, disk örnekleyici ve disk uyarısı |
| `sohbet_arayuz.html`, `pano_arayuz.html` | Sohbet ve Pano sayfaları |
| `screen-baglan`, `ttyd-baslat` | ttyd'nin çalıştırdığı bağlanma betiği, ttyd başlatıcı |
| `kur.sh`, `deploy/` | kurulum betiği, systemd ve Caddy şablonları, `bosta-kur.sh` |

## Yaşanmış tuzaklar

- `Referrer-Policy: no-referrer` olunca Chrome form POST'unda `Origin: null` yollar → `same-origin` kullanılıyor.
- `screen -ls` tarih biçimi yerele göre değişir; `LC_ALL=C` ile okunur.
- GNU screen 4.09 SGR fare kodunu bozar; tekerlek ve tık X10 olarak gönderilir.
- Ekransız `claude -p` stdin boru gibi görününce 3 sn girdi bekler → `stdin=DEVNULL`.
- `systemd-run --pipe --wait` istemcisini öldürmek birimi durdurmaz; `systemctl stop` gerekir.
- Çalışan Claude Code, `.credentials.json` değişince yeni anahtarı kendisi okur (uzun açık oturumlar yeniden açılmadan sürer).

## Lisans

[MIT](LICENSE)

Webkonsol bağımsız bir topluluk projesidir; Anthropic ile bağlantılı değildir. Claude ve Claude Code, Anthropic'in markalarıdır.
