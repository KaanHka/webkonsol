# Webkonsol

**Claude Code için özelleştirilmiş, kendi sunucunda barındırılan web arayüzü.**

Webkonsol, Linux sunucuna kurduğun ve tarayıcıdan ya da telefondan açtığın bir çalışma ortamıdır. Sunucundaki
[Claude Code](https://docs.claude.com/en/docs/claude-code)'u sohbet ekranından yönetirsin; ajanın attığı her adımı
canlı izlersin, işleri ajanın kendisinin tuttuğu bir panoda takip edersin, iş bitince telefonuna bildirim gelir.
Gerektiğinde aynı konuşmayı tarayıcıdaki terminalde açıp klavyeden sürdürürsün.

| Depo | Ne |
|---|---|
| **[Webkonsol](https://github.com/KaanHka/webkonsol)** | Sunucu ve web arayüzü (bu depo) |
| [Mackonsol](https://github.com/KaanHka/mackonsol) | macOS masaüstü uygulaması: Mac'i Webkonsol'a cihaz olarak bağlar |
| [Winkonsol](https://github.com/KaanHka/winkonsol) | Windows masaüstü uygulaması: Windows bilgisayarı Webkonsol'a cihaz olarak bağlar |

Python standart kütüphanesiyle yazıldı; tek dış bağımlılık passkey ve Web Push için `cryptography`. Arayüz Türkçe.

![Karşılama ekranı](docs/karsilama.png)

## İçindekiler

- [Özellikler](#özellikler)
- [Masaüstü uygulamaları](#masaüstü-uygulamaları)
- [Ekranlar](#ekranlar)
- [Mimari](#mimari)
- [Gereksinimler](#gereksinimler)
- [Kurulum](#kurulum)
- [Yapılandırma](#yapılandırma)
- [Kullanım](#kullanım)
- [Güvenlik](#güvenlik)
- [Testler](#testler)
- [Dosyalar](#dosyalar)
- [English summary](#english-summary)

## Özellikler

### Sohbet

- **Canlı yanıt akışı:** her yanıt ekransız bir `claude -p` sürecinden akışlı JSON olarak gelir; metin yazıldıkça görünür.
- **Araç zaman çizgisi:** ajanın çalıştırdığı her komut ve araç tek satırda görünür, dokununca sonucu açılır.
  Turun ve komutun süresi canlı sayar; ardışık adımlar tek satırda toplanır.
- **Canlı durum:** "Ajan düşünüyor", "Ajan yazıyor", "Komut çalıştırılıyor…", "Dosyalar inceleniyor…" gibi nötr
  durum metinleri ve süre; yanıt beklerken küçük bir ajan simgesi durumu gösterir.
- **Alt ajan kartları:** ajan işi alt ajanlara bölüp aynı anda çalıştırabilir. Her alt ajan kendi kartında: ne
  yaptığı, kaç adım attığı, şu an hangi adımda olduğu; üstte "3 alt ajan · 2 çalışıyor" özeti.
- **Model ve efor seçimi:** her sohbetin modeli ve eforu yazma kutusundan değişir; **Oto** seçiliyken sunucudaki
  varsayılan model yanında görünür ("Oto (Opus)").
- **Plan modu:** ajan yalnız okuyup plan çıkarır, dosya değiştirmez; "Planı uygula" ile işe başlar.
- **Mesaj sırası:** ajan çalışırken yazdığın mesaj sıraya girer; "Hemen gönder" süren yanıtı keser, sıradan çıkarılabilir.
- **Dosya kartları:** görsel ve belge ekleyebilirsin (PNG/JPEG/GIF/WebP, PDF, Office, OpenDocument, metin; 20 MB).
  Ajan sana dosya hazırladığında yanıtın içinde önizlemeli bir kart olarak çıkar: dokun aç, indir. Tür içerikten
  denetlenir, makrolu Office dosyası reddedilir.
- **Değişiklik özeti:** ajan dosya değiştirdiğinde turun sonunda "3 dosya değişti +12 −4" kartı; dokununca satır
  satır fark. **Turu geri al** ile ajanın o turda düzenlediği dosyalar eski hâline döner (komutla yapılanlar hariç).
- **Önce/sonra görseli:** ajan bir arayüzü değiştirince eski ve yeni ekran görüntüsü kaydırarak karşılaştırılır.
- **Düzenle, yeniden üret, dallandır:** eski bir mesajı düzeltip oradan sürdür, son yanıtı yeniden ürettir ya da bir
  mesajdan asıl sohbeti bozmadan ikinci bir sohbet aç.
- **Hazır istemler:** sık yazdıklarını kaydet, sohbette `/` yazınca seç.
- **Zengin önizleme:** Mermaid diyagramları ve KaTeX formülleri çizilir, HTML/SVG kod bloklarına "Önizle" gelir;
  kod bloklarında renklendirme ve Kopyala düğmesi.
- **Bağlam ve kullanım göstergesi:** sohbetin bağlamının ne kadar dolu olduğu, hesabın kullanım limiti ve sohbetin
  API fiyatıyla maliyeti.
- **Çalışma paneli:** sohbetin yanında ajanın o anki adımı, dokunduğu dosyalar ve test sonuçları.
- **Dışa aktarma:** sohbeti Markdown olarak indir ya da yazdır / PDF al; mesajı tek dokunuşla Pano kartına çevir.
- **Arka plan işleri:** ajan bir işi arka plana verip yanıtı bitirdiğinde süreç kapanmaz; iş bitince ajan kendiliğinden devam eder.

### Pano ve takip

- **Pano (kanban):** Karar bekliyor → Yapılıyor → Sırada → Test → Beklemede → Bitti. Kartları ajan kendisi açar,
  taşır ve kapatır (`pano` komutu); sana sorması gereken bir şey olursa seçenekli karar kartı açar.
- **Bildirimden karar:** karar bildirimi büyük düğmeli tam ekran bir sayfa açar (`/karar?k=<kart>`); seçimden sonra
  4 saniye vazgeçme payı vardır, karar doğrudan ajana gider.
- **Nasıl denerim:** Test kartında deneme adımları ve adres; "Çalışıyor" kartı bitirir, "Sorun var" ajana iletir.
- **Kart yorumları:** karta ajan için yorum yaz; ajan o kartın işine döndüğünde okunmamış yorumları alır.
- **Projeler:** proje sekmeleri, renk ve simge; tablo görünümü, arama ve filtreler.
- **Günlük özet:** karşılama ekranında cevabını bekleyenler, denemen gerekenler ve sen yokken bitenler.
- **Tur sonu denetimi:** iş yapılmış ama Pano ya da hafıza güncellenmemişse ajan yanıtı bitirmeden bir kez uyarılır
  (Claude Code Stop kancası).

### Hafıza, profiller ve beceriler

- **Hafıza paneli:** ajanın kalıcı Markdown notlarını (`WEBKONSOL_HAFIZA`) tarayıcıdan oku, ara, düzenle, yeni not
  aç. Sır gibi görünen satırlar maskelenir ve sır içeren kayıt reddedilir; ajan araya girip notu değiştirdiyse kayıt
  ezilmez. Her kayıttan önce eski hâl yedeklenir.
- **Ajan profilleri:** "Kod gözden geçirici" gibi kendi talimatı, modeli, eforu ve izin düzeyi olan ajanlar.
- **Öğrenen beceriler:** ajan zor bir işi çözünce "beceri olarak kaydedeyim mi?" diye sorar; onaylarsan yöntemi
  Claude Code becerisi (`~/.claude/skills/<ad>/SKILL.md`) olarak kaydeder.
- **Model karşılaştırma:** aynı soruyu iki modele sor; yanıtları, süreyi ve maliyeti yan yana gör.

### Sunucu ve terminal

- **Oturumlar ve terminal:** sunucudaki GNU screen oturumları tarayıcıda (ttyd, paylaşımlı `screen -x`). Bir sohbeti
  tek dokunuşla screen'de açıp terminalden sürdürebilirsin; terminalde yazdıkların sohbete de düşer.
- **Rutinler:** "her hafta içi 09:00'da logları tara" gibi zamanlanmış görevler. Her çalıştırma kendi sohbetini açar;
  istersen yalnız sorun varsa bildirim gelir.
- **Sunucu durumu:** kenar çubuğunda CPU, bellek ve disk göstergesi; disk %90'ı geçince bildirim.
- **Arama:** sohbet başlıklarında ve mesajlarda Türkçe harf ve büyük/küçük harf duyarsız arama; "Ara ve git"
  paleti (Ctrl K) ile sayfalar ve sohbetler arasında hızlı geçiş.
- **Notlar:** bütün cihazlarda aynı olan küçük bir not defteri.
- **Ayarlar:** her bölüm ve özellik tek dokunuşla açılıp kapanır.

### Hesaplar, güvenlik ve cihazlar

- **Giriş:** kullanıcı adı + şifre + TOTP (Google Authenticator vb.) ya da **passkey** (parmak izi, yüz, cihaz kilidi).
  Passkey'ler Güvenlik sayfasından, o anki 2FA koduyla eklenir.
- **PWA ve Web Push bildirimleri:** Webkonsol telefonun ana ekranına uygulama gibi eklenir. Yanıt bitince, kart karar
  ya da deneme bekleyince ve disk dolunca bildirim gelir (RFC 8291 şifreli Web Push, VAPID). Sayfa içeriği cihazda
  önbelleğe alınmaz.
- **Üye hesapları:** davet bağlantısıyla açılan her hesap ayrı ve yalıtılmış bir Linux kullanıcısıdır; yalnız kendi
  screen'lerini, sohbetlerini, Pano'sunu ve hafızasını görür.
- **Cihaz eşleştirme:** [Mackonsol](https://github.com/KaanHka/mackonsol) ve
  [Winkonsol](https://github.com/KaanHka/winkonsol) uygulamaları Webkonsol'a cihaz olarak bağlanır; sohbet o
  bilgisayarda çalışır, ayarlanan klasörler senkron edilir.

## Masaüstü uygulamaları

Webkonsol tek başına sunucudaki Claude Code'u çalıştırır. Ajanın **kendi bilgisayarında** çalışmasını istiyorsan
(yerel depolar, yerel araçlar, o bilgisayarı yönetmek) masaüstü uygulamalarından birini kur:

| Uygulama | Platform | Depo |
|---|---|---|
| **Mackonsol** | macOS | [github.com/KaanHka/mackonsol](https://github.com/KaanHka/mackonsol) |
| **Winkonsol** | Windows | [github.com/KaanHka/winkonsol](https://github.com/KaanHka/winkonsol) |

Nasıl çalışır:

1. Uygulamayı açıp Webkonsol adresini verirsin; uygulama kısa bir eşleşme kodu gösterir ve onay sayfasını açar.
2. Webkonsol'da (2FA'lı oturumla) kodu onaylarsın. Sunucuda yalnız cihaz belirtecinin SHA-256 özeti durur; kod 10
   dakika geçerlidir.
3. Yeni sohbet açarken **Nerede çalışsın** alanından bilgisayarı seçersin. Claude Code o bilgisayarda çalışır,
   konuşma, araç adımları ve Pano Webkonsol'da görünür. Bilgisayar kapalıyken mesaj sırada bekler.
4. `ayar.json`'daki `senk` kökleri (ör. `~/.claude/CLAUDE.md`, ortak not klasörün) bilgisayara kopyalanır, orada
   değişen dosya sunucuya döner. Çakışmada sunucu kazanır, cihazdaki hâl ayrı bir kopya olarak saklanır.

Bağlantıyı her zaman uygulama açar (uzun yoklama); bilgisayarda dışarıdan gelen bağlantı için port açılmaz. Bağlı
bilgisayarlar **Ayarlar → Bilgisayarlar** sekmesinde listelenir ve oradan kaldırılır; kaldırılan cihazın bağlantısı
hemen kesilir.

## Ekranlar

**Sohbet:** araç zaman çizgisi ve canlı durum

![Sohbet](docs/sohbet.png)

**Alt ajanlar:** aynı anda çalışan alt ajanlar, her biri kendi kartında adımlarıyla

![Alt ajanlar](docs/alt-ajanlar.png)

**Pano:** proje sekmeleri, karar bekleyenler, sütunlar; kart paneli ve "Nasıl denerim"

![Pano](docs/pano.png)

![Pano kartı](docs/pano-kart.png)

**Hafıza ve karşılaştırma**

| | |
|---|---|
| ![Hafıza](docs/hafiza.png) | ![Karşılaştır](docs/karsilastir.png) |

**Rutinler, Ayarlar ve Güvenlik**

| | |
|---|---|
| ![Rutinler](docs/rutinler.png) | ![Ayarlar](docs/ayarlar.png) |
| ![Güvenlik](docs/guvenlik.png) | ![Açık tema](docs/sohbet-acik.png) |

**Telefonda**

<p align="center"><img src="docs/mobil.png" alt="Telefonda sohbet" width="320"></p>

## Mimari

```
Tarayıcı / telefon ──HTTPS──> Caddy :443   (yalnız gizli yol; başka her şey 404, noindex)
                                  │
                                  ▼
                    giris.py 127.0.0.1:7682   giriş, sayfalar, Pano, Sohbet, bildirim, cihaz API'si
                       │                  │                    │
          oturum geçerliyse          sohbet mesajı        cihaz sohbeti
                       ▼                  ▼                    ▼
     ttyd (unix soket, TCP yok)     claude -p (akışlı JSON)   Mackonsol / Winkonsol (uzun yoklama)
                       │
                       ▼
          screen-baglan <ad> → screen -x <ad>
```

- Dışarı açık tek kapı Caddy'dir; `giris.py` yalnız 127.0.0.1'de dinler, ttyd'nin TCP portu yoktur.
- Adres tahmin edilemeyen bir gizli yol altındadır (`https://alan-adin/<gizli-yol>/`); başka her yol 404 döner.
- Aynı anda en çok 3 sunucu sohbeti çalışır, fazlası sırada bekler (cihazdaki sohbetler bu sınıra sayılmaz).

## Gereksinimler

- systemd'li bir Linux sunucusu (Debian/Ubuntu benzeri) ve root erişimi
- Python 3.11+, GNU screen, [ttyd](https://github.com/tsl0922/ttyd) 1.7+, [Caddy](https://caddyserver.com) (HTTPS için)
- Sunucuya yönlenen bir alan adı
- Sunucuda kurulu ve giriş yapılmış [Claude Code](https://docs.claude.com/en/docs/claude-code) (`claude`)
- İsteğe bağlı: önce/sonra görseli ve e2e testleri için Node 22 ve `playwright-core`

```bash
apt install python3 python3-cryptography screen ttyd caddy
```

> Debian'ın `ttyd` paketi kendi servisini açar (`lo:7681`, `login`). Webkonsol ttyd'yi kendisi başlatır; o servisi
> kapat: `systemctl disable --now ttyd && systemctl mask ttyd`.

## Kurulum

```bash
git clone https://github.com/KaanHka/webkonsol.git && cd webkonsol
sudo python3 ayar.py kurulum-linki --alan konsol.example.com   # ayar + gizli yol + tek kullanımlık kurulum bağlantısı
sudo ./kur.sh --caddy                                          # /opt/webkonsol, systemd servisleri, Caddy
```

1. `kurulum-linki` çıktısındaki bağlantıyı aç; kullanıcı adını ve şifreni belirle, QR kodu bir TOTP uygulamasıyla
   okut. Bağlantı tek kullanımlıktır ve süresi dolar; şifre ve 2FA anahtarı düz metin olarak saklanmaz.
2. Giriş yaptıktan sonra **Güvenlik** sayfasından passkey ekleyebilir, **Ayarlar → Telefon**'dan bildirimleri açabilirsin.
3. Sonraki güncellemelerde yalnız `sudo ./kur.sh`.
4. Caddy sertifikayı 443 üzerinden (TLS-ALPN) alır; 80 portunun açık olması gerekmez.

Ayar ve sırlar `/etc/webkonsol/` (700) altında, çalışma verisi (oturumlar, sohbetler, Pano, günlükler)
`/var/lib/webkonsol/` (700) altında durur. Hiçbiri depoya girmez.

## Yapılandırma

### `ayar.json`

`/etc/webkonsol/ayar.json` (600) çoğunlukla `ayar.py` ve arayüz tarafından yazılır. Elle düzenlenebilecek alanlar:

| Alan | Ne |
|---|---|
| `alan` | alan adı (`ayar.py kurulum-linki --alan …` ile verilir); Caddy, passkey ve Web Push bunu kullanır |
| `kok` | gizli yol, ör. `/abcd2345efgh` (kurulumda üretilir) |
| `koken` | passkey kökeni; varsayılan `https://<alan>` (yalnız yerel tarayıcı testi için) |
| `senk` | masaüstü cihazlarına senkron edilecek kökler: `{"göreli ad": "sunucudaki yol"}` |
| `senk_gizli` | dosyaları 600 izniyle yazılacak (gizli) kök adları |
| `ozellikler`, `istemler`, `profiller` | Ayarlar sayfasının kaydı (özellik aç/kapa, hazır istemler, ajan profilleri) |
| `kullanici`, `hash`, `salt`, `iter`, `totp`, `hesaplar`, `davet`, `kurulum` | kimlik bilgileri; elle değiştirme, `ayar.py` kullan |

**Senkron kökleri** (`senk`): anahtar, cihazdaki senkron klasöründe (`~/Webkonsol/sunucu/`) göreli addır (dosya ya da klasör); değer
sunucudaki mutlak yoldur, `~` sunucu sürecinin ev dizinine açılır. Geçersiz ad (`..`, mutlak yol) ve göreli hedef
yok sayılır. `senk` yazılmamışsa yalnız `{".claude/CLAUDE.md": "~/.claude/CLAUDE.md"}` senkron edilir; boş sözlük
(`{}`) senkronu kapatır.

```json
{
  "senk": {
    ".claude/CLAUDE.md": "~/.claude/CLAUDE.md",
    "hafiza": "~/hafiza",
    "sirlar": "/srv/ornek/sirlar"
  },
  "senk_gizli": ["sirlar"]
}
```

Cihazın gördüğü liste yanıtı (`POST <gizli-yol>/cihaz/api/senk/liste`):

```json
{
  "dosyalar": {"hafiza/kurallar.md": {"h": "<sha256>", "t": 1766000000, "b": 1234}},
  "kokler": [".claude/CLAUDE.md", "hafiza", "sirlar"],
  "gizli": ["sirlar"]
}
```

Gizli kök senkronu, o dosyaları eşleşen her bilgisayara kopyalar; yalnız gerçekten gerekiyorsa ekle.

### Ortam değişkenleri

| Değişken | Varsayılan | Ne |
|---|---|---|
| `WEBKONSOL_AYAR` | `/etc/webkonsol/ayar.json` | ayar dosyası |
| `WEBKONSOL_VERI` | `/var/lib/webkonsol` | oturumlar, sohbetler, Pano, günlükler |
| `WEBKONSOL_HAFIZA` | `~/hafiza` | ajanın kalıcı notları (Hafıza paneli) |
| `WEBKONSOL_BECERI` | `~/.claude/skills` | Claude Code becerileri |
| `WEBKONSOL_CALISMA` | `/root/work` | yeni oturum/sohbet formunda önerilen klasörler |
| `WEBKONSOL_CLAUDE` | `/usr/local/bin/claude` | Claude Code çalıştırılabilir dosyası |
| `WEBKONSOL_PORT` | `7682` | `giris.py`'nin dinlediği yerel port |
| `WEBKONSOL_ARKA_PLAN_SN` | `14400` | arka plan işi için en uzun bekleme (sn) |
| `WEBKONSOL_SENK_JSON` | (yok) | test için: `{"senk": …, "senk_gizli": …}` biçiminde, `ayar.json`'un senkron alanlarının yerine geçer |
| `PANO_PROJELER` | `genel:Genel` | yeni panonun projeleri, ör. `web:Web sitesi,api:API` |

Kart için açılan sohbetin çalışma dizini `/var/lib/webkonsol/proje-dizinleri.json` dosyasından gelir
(`{"web": "/srv/site"}`); yoksa ev dizini.

## Kullanım

### Sohbet

Her yanıtı ekransız bir `claude -p` süreci verir:

```
claude -p --input-format stream-json --output-format stream-json --verbose --include-partial-messages \
       --replay-user-messages --permission-mode auto --append-system-prompt <sohbet notu> \
       (ilk mesaj: --session-id <uuid>; sonrakiler: --resume <uuid>)
```

- İzin modu varsayılan olarak `auto`: riskli komutları Claude Code'un sınıflandırıcısı durdurur, ajan bunu sohbette söyler.
  Ajan profilleri daha kısıtlı bir izin düzeyi seçebilir (ör. dosya düzenlemez).
- Ajan sana dosya vermek için yanıtına kendi satırında `[[dosya: /mutlak/yol]]` ekler; sunucu dosyayı denetleyip
  sohbete kart olarak ekler.
- "Screen oluştur / Screen'e gir" aynı konuşmayı terminalde açar; web'den ve terminalden sırayla aynı konuşma sürer.

### Pano

`<gizli-yol>/pano` sayfası ve komut satırındaki `pano` komutu aynı veriyi kullanır. Yazmalar dosya kilidiyle yapılır;
web ve komut satırı aynı anda yazınca veri bozulmaz.

```bash
pano ozet                     # sütunlara göre özet
pano --yazan Claude-gorev ekle --proje genel --baslik "Giriş sayfasını sadeleştir" --durum karar \
     --secenek "Tek sütun" --secenek "İki sütun"
pano guncelle 12 --durum test --deneme $'Sayfayı aç\nFormu gönder'
pano not 12 "Yüklendi, tarayıcıda denenecek"
pano --help
```

### Kalıcı hafıza

Sohbet notu ajana her işte "ne istendi, ne yapıldı, ne kaldı" bilgisini hafıza klasörüne yazmasını söyler. Pano her
değişiklikte bu klasöre `proje-durum-panosu.md` özetini de üretir. Kendi çalışma kurallarını `kurallar.md` olarak
oraya koyabilirsin; görev metinleri ajandan önce onu okumasını ister.

### Üye hesapları

```bash
sudo python3 /opt/webkonsol/ayar.py hesap-linki           # süresiz davet; hesap açılınca geçersiz olur
sudo python3 /opt/webkonsol/ayar.py hesaplar              # üye listesi
sudo python3 /opt/webkonsol/ayar.py hesap-pano ornek kapat   # üyenin sohbetlerinde otomatik Pano kartı
```

- Davetle açılan hesap ayrı bir Linux kullanıcısıdır (`wk-<ad>`, ev klasörü 700). Shell'i, screen'leri ve Claude
  süreçleri kendi kullanıcısıyla, korumalı systemd birimlerinde çalışır (`ProtectProc=invisible`, `NoNewPrivileges`,
  `PrivateTmp`, `ProtectSystem=full`, bellek/süreç sınırı).
- Üye yalnız kendi screen'lerini, sohbetlerini, Pano'sunu ve notlarını görür; yönetici hepsini görür.
- Üyenin hafızası kendi evindedir (`~/hafiza`): sohbet geçmişi ve profili her yeni sohbette ajana verilir.
- Üye, sunucudaki Claude oturumunun o anki kısa ömürlü erişim anahtarıyla çalışır (yenileme anahtarı verilmez).
  İstersen ayrı bir uzun süreli anahtar ver: `claude setup-token` çıktısını `/etc/webkonsol/claude-uye-token`'a koy.

### İşletim

- Şifre ya da telefon değişti: `ayar.py kurulum-linki` ile yeni bağlantı; kullanılınca eski şifre, 2FA, passkey'ler
  ve açık oturumlar düşer.
- Engel kaldırma: `ayar.py engelleri-sifirla`. Durum: `ayar.py durum`. Bütün oturumları kapatma: `ayar.py oturumlari-kapat`.
- Günlükler: `/var/lib/webkonsol/giris.log`, `oturum.log`, `journalctl -u webkonsol-giris -u webkonsol-ttyd -u caddy`.
- Sohbetin içinden güncelleme: `deploy/bosta-kur.sh` çalışan yanıt kalmayınca `kur.sh`'ı çalıştırır, sağlık denetimi
  geçmezse önceki sürüme döner: `systemd-run --collect --unit=webkonsol-bosta-kur <depo>/deploy/bosta-kur.sh`.

## Güvenlik

**Webkonsol tarayıcıdan root kabuğu demektir.** Yönetici oturumları ve yöneticinin ajanı root olarak çalışır.
Kurmadan önce bunu bil. Kapıyı küçük tutmak için:

- Dışarı açık yalnız Caddy 443. `giris.py` 127.0.0.1'de; ttyd'nin TCP portu yok, soketi yalnız root'un dizininde.
- Şifre PBKDF2-HMAC-SHA256 (600.000 tur). TOTP kodu ±30 sn kabul edilir, aynı kod ikinci kez geçmez.
- Passkey'de kullanıcı doğrulaması zorunlu; köken ve alan adı denetlenir, imza sayacı geriye giderse reddedilir.
- IP başına 3 hatalı deneme → 1 gün engel (kalıcı kayıt). Geçersiz kurulum/davet bağlantısı ve hatalı passkey de sayılır.
- Çerez `Secure; HttpOnly; SameSite=Strict`, 12 saat; diskte yalnız SHA-256 özeti. Sayfalarda CSP nonce, yabancı
  `Origin`'li POST 403, JSON uçları `application/json` ister.
- Gerçek IP Caddy'nin `X-Real-IP`'sinden; `CF-Connecting-IP`'ye yalnız istek bir Cloudflare adresinden geldiyse güvenilir.
- Cihaz eşleşmesi yalnız 2FA'lı yönetici oturumuyla onaylanır; cihaz belirteci sunucuda özet olarak durur.
  `senk_gizli` kökleri eşleşen her bilgisayara kopyalanır: kaybolan bir cihazı hemen kaldır.
- Hafıza paneli sır gibi görünen satırları göstermez ve sır içeren kaydı reddeder; yine de sırları hafıza notlarında tutma.
- `--permission-mode auto` bir güvenlik sınırı değildir. Sunucuda ajanın erişmemesi gereken sırlar varsa buna göre düzenle.

Bir güvenlik açığı bulursan lütfen herkese açık issue yerine depo sahibine özel olarak bildir.

## Testler

```bash
python3 -m unittest discover -s tests   # birim + sunucu + Pano + sohbet + cihaz + passkey + bildirim (sahte claude)
tests/e2e.sh [çıktı-dizini]             # gerçek ttyd + headless Chromium: konsol, Pano, Sohbet, Hafıza, telefon
tests/e2e_passkey.sh [çıktı-dizini]     # passkey: sanal authenticator ile kayıt ve giriş
sudo tests/e2e_hesap.sh [çıktı-dizini]  # üye hesabı: geçici bir Linux kullanıcısı açar, sonunda siler
```

e2e testleri Node 22 ve `playwright-core` ister (`NODE`, `PW_CORE` ile yol verilir). Testler kendi geçici dizinlerinde
ve kendi screen oturumlarında çalışır; canlı veriye dokunmaz.

## Dosyalar

| Dosya | Ne |
|---|---|
| `giris.py` | HTTP sunucusu: giriş, kurulum/davet, sayfalar, Pano/Sohbet/cihaz uçları, ttyd'ye HTTP/WebSocket aktarımı |
| `guvenlik.py` | PBKDF2, TOTP (RFC 6238), gerçek IP, hatalı giriş kilidi, oturum deposu |
| `passkey.py` | WebAuthn kayıt ve giriş doğrulaması |
| `arayuz.py` | sayfa şablonları, CSS, ortak betikler |
| `ajan.py` | arayüzdeki ajan simgesi ve nötr durum metinleri (yalnız görünüm) |
| `sohbet_arayuz.html`, `pano_arayuz.html` | Sohbet ve Pano sayfaları |
| `sohbet.py` | Claude sohbetleri: süreç yönetimi, sıra, canlı olaylar, kayıt |
| `sohbet_screen.py` | sohbetin konuşmasını screen penceresinde açan sarmal |
| `tur_yedek.py` | turu geri al: düzenleme öncesi dosya yedeği (PreToolUse kancası) ve geri yükleme |
| `cihaz.py` | masaüstü cihazları: eşleşme, belirteç, uzak süreç, senkron |
| `pano.py` | Pano'nun veri/işlem modülü ve `pano` komutu |
| `bildirim.py` | Web Push: aboneler, VAPID, RFC 8291 şifreleme, gönderim |
| `hafiza.py` | Hafıza paneli: notlar, sır maskeleme, çakışma denetimli kayıt; beceriler |
| `hesap.py` | üye hesapları: Linux kullanıcısı, korumalı birimler, hafıza ve Claude anahtarı |
| `oturum.py` | screen oturumlarını listeleme, açma, kapatma |
| `rutin.py` | zamanlanmış işler |
| `sunucu_durum.py` | CPU, bellek, disk örnekleyici ve disk uyarısı |
| `dosya.py` | belge türü ve içerik denetimi |
| `ozellik.py` | Ayarlar'da açılıp kapanan özelliklerin listesi |
| `ayar.py` | `kurulum-linki`, `hesap-linki`, `hesaplar`, `hesap-pano`, `durum`, `engelleri-sifirla`, `oturumlari-kapat` |
| `screen-baglan`, `ttyd-baslat` | ttyd'nin çalıştırdığı bağlanma betiği, ttyd başlatıcı |
| `kur.sh`, `deploy/` | kurulum betiği; systemd ve Caddy şablonları, `pano` ve `goruntu` komutları, `bosta-kur.sh` |
| `vendor/` | Mermaid ve KaTeX (MIT), uygulama simgeleri |

## Lisans ve bağımsızlık

[MIT](LICENSE)

Webkonsol bağımsız bir topluluk projesidir; Anthropic ile bağlantılı değildir, Anthropic tarafından desteklenmez ya da
onaylanmaz. Claude ve Claude Code, Anthropic'in markalarıdır. Webkonsol, sunucuna kendi kurduğun Claude Code'u kendi
hesabınla çalıştırır; kullanım koşulları ve ücretlendirme senin Anthropic hesabına tabidir.

## English summary

**Webkonsol is a customized, self-hosted web interface for Claude Code.** You install it on your own Linux server and
use it from a browser or phone: chat with Claude Code, watch every tool call live, and let the agent keep its own
kanban board up to date.

Highlights:

- **Chat UI:** streaming responses, a tool-call timeline, parallel sub-agent cards, per-chat model and effort
  selection, plan mode, message queue, attachments and file cards for files the agent produces, change summaries
  with diffs and per-turn undo, before/after screenshots, branching, saved prompts, Mermaid/KaTeX previews, a
  context and usage meter, and Markdown/PDF export.
- **Board (Pano):** a kanban board the agent maintains itself; decision cards with options, full-screen decisions
  from notifications, test steps, card comments and a daily summary.
- **Memory, profiles, skills:** a memory panel for the agent's Markdown notes (secret-looking lines are masked),
  agent profiles with their own instructions, model and permission level, skills the agent offers to save, and
  side-by-side model comparison.
- **Server tools:** GNU screen sessions in the browser via ttyd, scheduled routines, server status, search with a
  Ctrl K command palette, and per-feature toggles.
- **Security and access:** password + TOTP or passkey login, secret URL path, IP lockout, CSP, PWA install and
  Web Push notifications, and invite-only member accounts isolated as separate Linux users.
- **Desktop apps:** [Mackonsol](https://github.com/KaanHka/mackonsol) (macOS) and
  [Winkonsol](https://github.com/KaanHka/winkonsol) (Windows) pair with Webkonsol as devices, so a chat can run
  Claude Code on that computer. Folders listed under `senk` in `ayar.json` are synced; the device reads the root
  list from the `kokler` / `gizli` fields of `cihaz/api/senk/liste`.

Pure Python standard library plus `cryptography`; Turkish UI. **It gives a root shell through the browser**, so read
the security section before installing. Webkonsol is an independent community project and is not affiliated with or
endorsed by Anthropic. Claude and Claude Code are trademarks of Anthropic.
