# Değişiklikler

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
