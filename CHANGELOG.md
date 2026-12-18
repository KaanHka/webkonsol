# Değişiklikler

## v0.5.0 · 2026-12-18 · Masaüstü eşleştirme, passkey, PWA ve yeni arayüz

Bu sürüm 2026-12-14 ile 2026-12-18 arasındaki değişiklikleri toplar; ayrıntılar aşağıdaki başlıklarda.

- **Masaüstü cihazları:** [Mackonsol](https://github.com/KaanHka/mackonsol) (macOS) ve
  [Winkonsol](https://github.com/KaanHka/winkonsol) (Windows) uygulaması Webkonsol'a cihaz olarak eşleşir. Uygulama kısa
  bir kod gösterir, yönetici Webkonsol'da (2FA'lı oturumla) onaylar; sunucuda yalnız belirtecin SHA-256 özeti durur.
  Yeni sohbette "Nerede çalışsın" alanından bilgisayar seçilince Claude Code o bilgisayarda çalışır, konuşma
  Webkonsol'da görünür. Bağlantıyı hep uygulama açar; cihazda gelen bağlantı portu yoktur.
- **Senkron kökleri ayarda:** cihaza kopyalanacak dosya ve klasörler `ayar.json`'daki `senk` alanından gelir
  (göreli ad → sunucudaki yol, `~` ev dizinine açılır); `senk_gizli` listesindeki köklerin dosyaları 600 yazılır.
  Varsayılan yalnız `~/.claude/CLAUDE.md`. `cihaz/api/senk/liste` yanıtı artık `kokler` ve `gizli` alanlarını da verir.
- **Passkey ile giriş** ve **Güvenlik** sayfası.
- **Ana ekran uygulaması (PWA) ve Web Push bildirimleri.**
- **Telegram botu kaldırıldı, bildirimler PWA Web Push'a taşındı.** Rutin sonuçları, disk uyarısı ve karar/deneme
  bekleyen kartlar artık telefona Web Push bildirimi olarak gelir.
- **Yeni arayüz:** sol kenar çubuğu, karşılama ekranında günlük özet, çalışma paneli, dallandırma, önce/sonra görseli,
  plan modu, turu geri al, bağlam ve kullanım göstergesi.
- **Hafıza paneli, ajan profilleri, öğrenen beceriler, zengin önizleme, model karşılaştırma.**
- **Sade ajan görünümü:** arayüzde ajanın adı "Ajan"; durum metinleri nötr ("Düşünüyor…", "Dosyalar inceleniyor…",
  "Komut çalıştırılıyor…"). Karşılamada ve yanıt beklerken küçük bir ajan simgesi durumu gösterir.
- **Hafıza dizini:** `WEBKONSOL_HAFIZA` verilmezse varsayılan artık `~/hafiza`.

## 2026-12-15 · Ana ekran uygulaması ve telefon bildirimi 📱

- **Ana ekrana ekle:** Webkonsol telefonda kendi simgesiyle, tarayıcı çubuğu olmadan tam ekran açılır.
- **Bildirim (Web Push):** yanıt bitince, kart karar ya da deneme bekleyince ve disk dolunca. Ayarlar → Telefon'dan cihaz cihaz
  açılır; iPhone'da iOS 16.4+ ve ana ekrandaki uygulama gerekir. Bakılan sohbet için gelmez. İçerik uçtan uca şifrelidir.
- **Telegram botu kaldırıldı**; yerini telefon bildirimi aldı.
- **Karşılama ekranı:** yazma kutusu hep altta, görevler kart biçiminde; ajan simgesi sohbet çalışırken "çalışıyor"
  durumunu gösterir. Küçük hâli sohbette yanıt beklerken görünür.
- Sayfalar cihazda önbelleğe alınmaz. Yalnız yönetici hesabında.
- **Bildirimden karar:** karar bildirimi büyük düğmeli tam ekran açar; seçimden sonra 4 saniye vazgeçilebilir.

## 2026-12-15 · Yeni tasarım, günlük özet, çalışma paneli, dallandırma, önce/sonra görseli 🎛️

- **Yeni tasarım:** bütün sayfalar düz koyu gri, ferah ve aynı dilde; bölümler üstte, sohbetler solda. Girişten sonra doğrudan ajana yazılır.
- **Proje rengi ve simgesi:** Ayarlar → Projeler. Yeni ya da adı değişen proje kendiliğinden renk ve simge alır.
- **Günlük özet:** karşılama ekranında son bakışından beri bitenler, karar ve deneme bekleyenler.
- **Nasıl denerim:** Test kartında deneme adımları ve adres; **Çalışıyor** kartı bitirir, **Sorun var** ajana iletir.
- **Çalışma paneli:** ajanın adımları, değişen dosyalar ve test sonuçları sohbetin yanında. Varsayılan kapalı.
- **Dallandır:** bir mesajdan ayrı sohbet açar, asıl sohbet değişmez. Uzun sohbette önce token uyarısı çıkar.
- **Önce/sonra görseli:** arayüz değişikliğinde iki ekran görüntüsü kaydırarak karşılaştırılır; **Olmuş** ya da **Geri al**.
  Görüntüyü `goruntu` komutu alır (playwright-core gerekir).

## 2026-12-15 · Hafıza paneli, ajan profilleri, öğrenen beceriler, zengin önizleme, karşılaştırma 🧠

### Hafıza
Menüde yeni **Hafıza** sayfası: ajanın kalıcı notları (`WEBKONSOL_HAFIZA`) gruplu listede; ara, oku, düzenle,
yeni not aç. Notlardaki iç bağlantılar panelde açılır. Sır gibi görünen satırlar (anahtar, şifre ataması, özel
anahtar) gösterilmez, böyle bir not panelden düzenlenmez ve sır içeren kayıt reddedilir. Ajan sen düzenlerken notu
değiştirdiyse kayıt ezilmez, uyarı çıkar. Her kayıttan önce eski hâl yedeklenir. Yalnız yönetici.

### Mesajı düzenle, yeniden üret
Mesajında **Düzenle**: metni yerinde düzelt, konuşma o noktadan yeniden başlar (sonraki mesajlar silinir).
Son yanıtın altında **Yeniden üret**: aynı mesaj yeniden gönderilir. Dosya değişiklikleri geri alınmaz.

### Ajan profilleri
Ayarlar'da kendi ajanlarını tanımla: ad, talimat, model, efor ve izin düzeyi (tam / dosya düzenlemez / salt
okunur). Yeni sohbet açarken profil seçilir; talimat ajanın kurallarına eklenir, izin düzeyi Claude Code'da araçları
kapatır (`--disallowedTools`).

### Öğrenen beceriler
Ajan zor bir işi çözüp tekrar kullanılabilir bir yöntem çıkarınca "beceri olarak kaydedilsin mi?" diye sorar.
**Kaydet** dersen yöntemi Claude Code becerisi (`~/.claude/skills/<ad>/SKILL.md`) olarak kaydeder, sonraki işlerde
kullanır. Beceriler Hafıza sayfasında listelenir; silinen beceri yedeğe taşınır.

### Zengin önizleme
Yanıttaki ` ```mermaid ` blokları diyagram olarak, `$$…$$` ve `\(…\)` formülleri KaTeX ile çizilir. HTML ve SVG kod
bloklarında **Önizle**: içerik betiksiz, yalıtılmış bir çerçevede görünür. Kütüphaneler (`vendor/`, MIT) kendi
sunucundan ve yalnız gerektiğinde yüklenir; dış CDN yok.

### Karşılaştır
Sohbet listesinde **Karşılaştır**: aynı soruyu iki modele sor, yanıtları, süreyi ve maliyeti yan yana gör; devam
sorusu ikisine birden gider. Her taraf ayrı bir sohbettir, varsayılan izin "dosya düzenlemez".

Hepsi Ayarlar'dan kapatılabilir.

## 2026-12-15 · Plan modu, turu geri al, bağlam göstergesi 🧭

### Plan modu
Yazma kutusunda **Mod: Uygula / Plan**. Plan'da ajan yalnız okur ve plan çıkarır; dosya değiştirmez, komut
çalıştırmaz (Claude Code `--permission-mode plan`). Yanıt bitince şeritteki **Planı uygula** moddan çıkar ve ajana
"uygula" der. Mod ajan çalışırken de değiştirilebilir, hemen geçerli olur.

### Turu geri al
Değişiklik kartında **Bu turu geri al**: ajanın o turda düzenlediği dosyalar eski hâline döner, turda açtığı dosyalar
silinir. Ajan bir sonraki mesajda bunu öğrenir. Yedek, dosya düzenlenmeden hemen önce kancayla alınır.
- Komutla (Bash) yapılan değişiklikler geri alınmaz; 5 MB'tan büyük dosyalar yedeklenmez.
- Turdan sonra başka bir yolla değişmiş dosyaya dokunulmaz, notta "dokunulmayanlar" olarak yazılır.
- Sohbet başına son 30 tur saklanır. Yalnız yönetici sohbetlerinde.

### Bağlam ve kullanım göstergesi
Yazma kutusunda küçük halka: sohbetin bağlamının ne kadar dolu olduğu (%). Dokununca token sayısı, hesabın kullanım
limiti (yüzde ve sıfırlanma zamanı) ve sohbetin API fiyatıyla maliyeti. %70'te sarı, %90'da kırmızı.

Üçü de Ayarlar'dan kapatılabilir.

## 2026-12-14 · Passkey ile giriş 🔑

Giriş sayfasında **Passkey ile giriş**: kullanıcı adı, şifre ya da kod yazmadan parmak izi, yüz tanıma ya da cihaz
kilidiyle girilir. Şifre + Google Authenticator yedek olarak çalışmaya devam eder.

- Menüde yeni **Güvenlik** sayfası: passkey ekle (o anki 2FA koduyla), ad ver, sil. Birden çok cihaz eklenebilir.
- Her hesap (üyeler dahil) yalnız kendi passkey'lerini görür ve yönetir.
- Kullanıcı doğrulaması (parmak izi / PIN) zorunlu; köken ve alan adı denetlenir, imza sayacı geriye giderse reddedilir.
- Hatalı passkey denemeleri IP kilidine sayılır. `ayar.py kurulum-linki` ile sıfırlamada passkey'ler de silinir.

## 2026-12-10 · Arka plan işleri yarıda kalmıyor 🛠️

Claude bir işi arka plana verip (alt ajan, uzun komut) yanıtı bitirdiğinde Claude süreci artık kapanmıyor.
Sohbete "Arka planda N iş sürüyor" notu düşer; iş bitince Claude kendiliğinden devam eder ve sonucu bildirir.
Bu sırada yazdığın mesajlar aynı oturuma gider. Bekleme en çok 4 saat sürer (`WEBKONSOL_ARKA_PLAN_SN`).

## 2026-12-10 · Model ve efor seçimi, hazır istemler, kod kopyalama ⚡

Sohbet artık bir terminal penceresinden çok, tam bir sohbet uygulaması gibi. Model değiştirmek, sık yazdığın
komutu çağırmak, kodu kopyalamak ya da bir mesajı işe çevirmek tek dokunuş.

### Sohbette model ve efor

![Model ve efor seçimi, hazır istemler](docs/istem-model.png)

- Yazma kutusunun altında iki küçük seçim: **Model** (Fable, Opus, Sonnet, Haiku) ve **Efor** (Düşük, Orta, Yüksek,
  Çok yüksek, En yüksek).
- Seçim o sohbete kaydedilir, bir sonraki yanıttan geçerli olur. Her sohbet kendi modeliyle çalışabilir.
- **Oto** seçiliyse sunucudaki Claude Code ayarı kullanılır; hangi model olduğu yanında görünür: **Oto (Opus)** gibi.

### Hazır istemler

- Sık yazdıklarını Ayarlar'da `/log`, `/deploy-kontrol`, `/test` gibi adlarla kaydet (en çok 40 istem).
- Sohbette `/` yazınca liste açılır; yazdıkça süzülür, okla seçip Enter ya da Tab ile metni kutuya alırsın.
- Ayarlar'dan açılıp kapatılabilen bir özellik; yalnız yönetici düzenler.

### Kod blokları

![Renkli kod bloğu ve Kopyala](docs/kod-blogu.png)

- Her kod bloğunun üstünde dil etiketi ve **Kopyala** düğmesi; kopyalanınca "Kopyalandı ✓".
- Anahtar kelime, metin, sayı, fonksiyon ve yorumlar renkli; açık ve koyu temaya uyumlu. Dış kütüphane yok.

### Mesajdan Pano kartı

![Mesajdan kart açma](docs/kart-yap.png)

- Bir mesajın altındaki **Kart yap** ile o mesajdan doğrudan Pano kartı aç.
- Başlık mesajdan önerilir, projeyi seçersin; kart "Sırada" sütununa düşer ve o sohbete bağlanır.

### Rutinde "yalnız sorun varsa haber ver"

![Rutin bildirim seçimi](docs/rutin-bildirim.png)

- Her rutinde **Her zaman haber ver** ya da **Yalnız sorun varsa haber ver** seçilir.
- İkincisinde ajan sorun bulmazsa Telegram sessiz kalır; sonuç yine sohbette durur. Rutin kartında
  "yalnız sorun varsa" etiketi görünür.

### Dışa aktar

- Düzenle panelinden sohbeti **Markdown** olarak indir ya da **Yazdır / PDF** ile temiz, açık renkli bir çıktı al.
  Komutlar ve değişen dosyalar da çıktıda yer alır.

### Telefonda ☰ menü

<p align="center"><img src="docs/mobil-menu.png" alt="Telefonda menü" width="320"></p>

- Üst menü tek ☰ düğmesine toplandı; dışarı dokununca kapanır.
- Sohbet başlığındaki Screen ve Sil düğmeleri Düzenle paneline taşındı, başlık ferahladı.
- Telefonda "Kart yap" yalnız senin mesajlarında çıkar, ekran kalabalıklaşmaz.

### Uzun sohbetler hızlı

- Yüzlerce mesajlık sohbetlerde yalnız son 80 mesaj çizilir; yukarı kaydırdıkça öncekiler yüklenir, kaydırma
  yerinden oynamaz.

### Pano

![Pano](docs/pano.png)

- README'deki Pano görseli güncel tasarımla yenilendi.

> **English.** Per-chat model and effort pickers ("Auto" shows the server default, e.g. *Oto (Opus)*), saved slash
> prompts (`/name`), code blocks with a copy button and syntax colors, "make a board card from this message",
> routines that notify only when something is wrong, Markdown export and print-to-PDF, a hamburger menu on phones,
> and windowed rendering for long chats.

## 2026-12-10 · Ajan, alt ajanlar, rutinler ve yeni sohbet ekranı 🚀

Şimdiye kadarki en büyük güncelleme. Sohbet ekranı baştan tasarlandı; ajan artık ne yaptığını açıkça söylüyor,
işi alt ajanlara bölebiliyor, sen yokken zamanı gelince kendiliğinden çalışıyor. Her bölümü de Ayarlar'dan açıp
kapatabiliyorsun.

### Yeni sohbet ekranı

![Yeni sohbet ekranı](docs/sohbet.png)

- Her yanıt küçük bir "A" simgesi ve **Ajan** başlığıyla başlıyor; yanıtın tamamı simgenin hizasında, kendi
  sütununda duruyor. Ajan çalışırken simgenin çevresi hafifçe parlıyor.
- Komutlar alt alta bir **zaman çizgisi** gibi diziliyor: çalışan komutun işareti sarı ve yanıp sönüyor, biten gri,
  hata veren kırmızı. Satıra dokununca çıktısı açılıyor.
- Senin mesajların hafif mavi tonda; yazma kutusu daha geniş ve yuvarlak, odaklanınca belirginleşiyor.
- Hiçbir sohbet seçili değilken "Ajan hazır" ekranı; açık ve koyu temada aynı özen.
- Arayüzün her yerinde artık "Claude" değil **Ajan** yazıyor: "Ajana yaz", "Ajana gönder", "✓ Ajan okudu".

### Ajan ne yapıyor, görüyorsun

![Ajan düşünüyor](docs/ajan-dusunuyor.png)

Çalışırken yanıtın altında canlı bir gösterge var: **Ajan düşünüyor**, **Ajan yazıyor**, **Ajan çalışıyor** ya da
**Alt ajan çalışıyor**, yanında geçen süre. Her durumun kendi rengi var. Yanıt akarken metnin sonunda yanıp sönen
bir imleç duruyor. Aynı durum üst çubukta da görünüyor.

### Alt ajanlar

![İki alt ajan aynı anda](docs/alt-ajanlar.png)

Ajan uzun ya da birbirinden bağımsız işleri **alt ajanlara** dağıtabiliyor; gerekirse birkaçını aynı anda
çalıştırıyor. Alt ajanların adımları ana sohbete karışmıyor:

- Her alt ajan **kendi kartında**: ne iş yaptığı ("Logları incele"), kaç adım attığı, ne kadar sürdüğü ve şu an
  hangi adımda olduğu canlı yazıyor. Çalışırken dönen bir işaret, bitince yeşil ✓, hata verirse kırmızı.
- Birden çok alt ajan yan yana çalışınca kartların üstünde **"3 alt ajan · 2 çalışıyor"** özeti, alttaki
  göstergede **"2 alt ajan çalışıyor"** yazıyor; hepsi bitince "hepsi bitti".
- Karta dokununca alt ajanın bütün adımları ve sonucu açılıyor.

<p align="center"><img src="docs/mobil-alt-ajan.png" alt="Telefonda alt ajanlar" width="320"></p>

### Değişiklik özeti

![Değişiklik özeti](docs/degisiklik-ozeti.png)

Ajan dosya değiştirdiğinde turun sonunda **"N dosya değişti +ekle −sil"** kartı çıkıyor; dosyaya dokununca renkli
fark açılıyor. Başarısız düzenleme sayılmıyor, yeni dosyalar "yeni" etiketiyle görünüyor. Telegram özetinde de
değişen dosyaların adları yazıyor.

### Sohbetlerde arama

![Sohbetlerde arama](docs/arama.png)

Bütün sohbetlerin başlığında ve mesajlarında ara. Türkçe harf ve büyük/küçük harf fark etmiyor ("isik" yazınca
"Işık" da bulunuyor). Eşleşen yer vurgulu; sonuca dokununca o mesaja gidiliyor ve mesaj kısa bir süre parlıyor.

### Rutinler (zamanlanmış işler)

![Rutinler](docs/rutinler.png)

Gün ve saat seç, görevi yaz: "her hafta içi 09:00'da diski ve son hata loglarını kontrol et". Ajan o saatte işi
yapıyor; her çalıştırma kendi sohbetini açıyor, sonuç Telegram'a da geliyor. Rutini durdurabilir, düzenleyebilir ya
da "Şimdi çalıştır" ile hemen deneyebilirsin. Sunucu kapalıyken kaçan çalıştırma sonradan birikip başlamıyor.

### Kart yorumları

![Kart yorumları](docs/kart-yorumu.png)

Pano kartına ajan için yorum bırak: "hata mesajı alanın altında görünsün". Ajan o kartın işine döndüğünde okunmamış
yorumları alıyor; kartta "Ajan henüz okumadı" yerine **"✓ Ajan okudu"** yazıyor. Kart listesinde yeni yorum sayısı
görünüyor.

### Ayarlar

![Ayarlar](docs/ayarlar.png)

Oturumlar, Pano, Notlar ve yukarıdaki her özellik tek dokunuşla açılıp kapanıyor. Kapanan bölüm menüden kalkıyor,
API'si de kapanıyor; veriler silinmiyor, yeniden açınca kaldığı yerden geliyor. Pano kapalıyken ajan kart açmaya
çalışmıyor.

### Ve ayrıca

- **Sunucu durumu:** üst çubukta CPU, bellek ve disk; disk %90'ı geçince Telegram'a tek seferlik uyarı.
- **Hesap sekmeleri:** ek hesapların sohbetleri listede ayrı sekmede; çalışan sohbeti olan hesabın simgesi
  yanıp sönüyor.
- Telefonda üst menü sığmazsa yana kayıyor.

> **English.** The biggest update so far. **Redesigned chat:** each reply starts with an "Agent" avatar and sits in
> its own column, tool calls form a timeline with running/done/failed markers, and the UI now says "Agent"
> everywhere. A **live status indicator** shows whether the agent is thinking, writing or running tools, with a
> timer and a typing cursor. **Sub-agents:** the agent can split work across parallel sub-agents; each one gets its
> own card with its task, step count, duration and current step, plus a "3 sub-agents · 2 running" summary.
> Also new: a per-turn **change summary** with colored diffs, accent-insensitive **chat search**, **scheduled
> routines** (each run opens its own chat and reports to Telegram), **comments on board cards** that the agent
> picks up, a **Settings** page to toggle every section and feature, a CPU/RAM/disk indicator with a disk-full
> alert, and per-account tabs in the chat list.

## 2026-12-10 · Claude'dan dosya al 📎

Artık Claude yalnız yazmıyor, dosya da veriyor. "Satış raporunu sunum yap", "şu grafiği çiz", "tabloyu Excel'e
dök" dediğinde hazırladığı dosya sohbete düşüyor; telefondan açıp indirebiliyorsun.

![Dosya kartları](docs/dosya-kartlari.png)

- Claude'un hazırladığı her dosya mesajın içinde küçük bir kart olarak çıkıyor.
- Kartın üstünde önizleme var: görselin küçük resmi, PDF ve metin dosyasının ilk sayfası. Sunum ve tablo gibi
  Office dosyaları tür etiketiyle görünüyor.
- Karta dokununca dosya yeni sekmede açılıyor, yanındaki ⤓ ile doğrudan iniyor.
- Senin sohbete eklediğin görsel ve belgeler de aynı kartlarla görünüyor.
- İş Telegram'dan başladıysa dosya bota da geliyor: görseller fotoğraf, diğerleri belge olarak.
- Claude yanıtına kendi satırında `[[dosya: /mutlak/yol]]` yazıyor, gerisini sunucu hallediyor. Bir mesajda en
  çok 10 dosya.

Güvenlik tarafı:

- Dosya, kullanıcının yüklediği dosyalarla aynı denetimden geçiyor: 20 MB sınırı, tür içerikten kontrol, makrolu
  Office reddi.
- Ek hesaplarda dosya o hesabın Linux kullanıcısı olarak okunuyor; kimse başkasının dosyasını sohbete çekemiyor.
- Klasör gibi düz dosya olmayan yollar reddediliyor; eklenemeyen dosya için mesaja kısa uyarı düşüyor.
- Metin önizlemesi `sandbox` CSP ile düz metin olarak açılıyor, PDF tarayıcının kendi görüntüleyicisinde.

> **English.** Claude can now hand you files. When it creates a PDF, slide deck, spreadsheet, image or text file,
> it appears inside the chat message as a preview card: tap to open in a new tab, ⤓ to download. Your own uploads
> use the same cards, and Telegram-started tasks get the files as photos or documents. Files go through the same
> checks as uploads (20 MB, content-based type detection, no macro Office files), and extra accounts can only
> share files their own Linux user can read.

## 2026-12-10 · İlk sürüm

Sohbet, Pano, terminal, Telegram botu, ek hesaplar ve kalıcı hafıza.
