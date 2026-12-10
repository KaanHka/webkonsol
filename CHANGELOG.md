# Değişiklikler

## 2026-12-10 · Model ve efor seçimi, hazır istemler, kod kopyalama ⚡

Sohbet artık bir terminal penceresinden çok, tam bir sohbet uygulaması gibi. Model değiştirmek, sık yazdığın
komutu çağırmak, kodu kopyalamak ya da bir mesajı işe çevirmek tek dokunuş.

### Sohbette model ve efor

![Model ve efor seçimi, hazır istemler](docs/istem-model.png)

- Yazma kutusunun altında iki küçük seçim: **Model** (Fable, Opus, Sonnet, Haiku) ve **Efor** (Düşük, Orta, Yüksek,
  Çok yüksek, En yüksek).
- Seçim o sohbete kaydedilir, bir sonraki yanıttan geçerli olur. Her sohbet kendi modeliyle çalışabilir.
- **Oto** seçiliyse sunucudaki Claude Code ayarı kullanılır; hangi model olduğu yanında yazar: **Oto (Opus)** gibi.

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
**Alt ajan çalışıyor**, yanında geçen süre. Her durumun kendi rengi var. Ajan yazarken metnin sonunda yanıp sönen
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
