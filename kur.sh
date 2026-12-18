#!/usr/bin/env bash
# Webkonsol kurulum/güncelleme (root). Depodaki dosyaları /opt/webkonsol'a kopyalar, systemd servislerini
# kaydeder ve yeniden başlatır. --caddy: Caddyfile'ı da kaydeder, doğrular ve Caddy'yi yeniden başlatır.
# Önce bir kez: python3 ayar.py kurulum-linki   (ayar.json'u ve gizli kök yolu oluşturur)
# Not: ttyd yeniden başlarken açık tarayıcı terminalleri kopar (screen oturumları sürer).
set -euo pipefail
cd "$(dirname "$0")"
AYAR="${WEBKONSOL_AYAR:-/etc/webkonsol/ayar.json}"
[ -f "$AYAR" ] || { echo "$AYAR yok: önce python3 ayar.py kurulum-linki"; exit 1; }
KOK=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["kok"])' "$AYAR")
[[ "$KOK" =~ ^/[a-z0-9-]{8,64}$ ]] || { echo "ayar.json'daki kök yol geçersiz"; exit 1; }

install -d -m 755 /opt/webkonsol
install -m 644 guvenlik.py cihaz.py passkey.py tur_yedek.py arayuz.py oturum.py hesap.py sohbet.py dosya.py ozellik.py rutin.py sunucu_durum.py hafiza.py bildirim.py ajan.py pano_arayuz.html sohbet_arayuz.html /opt/webkonsol/
install -d -m 755 /opt/webkonsol/vendor /opt/webkonsol/vendor/katex /opt/webkonsol/vendor/katex/fonts
install -m 644 vendor/mermaid.min.js vendor/mermaid.LICENSE vendor/README.md /opt/webkonsol/vendor/
install -m 644 vendor/katex/katex.min.js vendor/katex/katex.min.css vendor/katex/auto-render.min.js vendor/katex/LICENSE /opt/webkonsol/vendor/katex/
install -m 644 vendor/katex/fonts/*.woff2 /opt/webkonsol/vendor/katex/fonts/
install -d -m 755 /opt/webkonsol/vendor/uygulama
install -m 644 vendor/uygulama/*.png /opt/webkonsol/vendor/uygulama/
install -m 755 sohbet_screen.py giris.py ayar.py pano.py screen-baglan ttyd-baslat /opt/webkonsol/
install -m 755 deploy/pano-komutu /usr/local/bin/pano
install -m 755 deploy/goruntu /usr/local/bin/goruntu
sed "s#__KOK__#$KOK#g" deploy/webkonsol-ttyd.service > /etc/systemd/system/webkonsol-ttyd.service
install -m 644 deploy/webkonsol-giris.service /etc/systemd/system/webkonsol-giris.service
systemctl daemon-reload
systemctl enable webkonsol-ttyd webkonsol-giris >/dev/null 2>&1
systemctl restart webkonsol-ttyd
systemctl restart webkonsol-giris

if [ "${1:-}" = "--caddy" ]; then
  ALAN=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1])).get("alan", ""))' "$AYAR")
  [[ "$ALAN" =~ ^[a-z0-9.-]+$ ]] || { echo "ayar.json'da geçerli 'alan' yok (ayar.py kurulum-linki --alan ...)"; exit 1; }
  sed -e "s#__KOK__#$KOK#g" -e "s#__ALAN__#$ALAN#g" deploy/Caddyfile > /etc/caddy/Caddyfile.yeni
  caddy validate --config /etc/caddy/Caddyfile.yeni --adapter caddyfile >/dev/null
  mv /etc/caddy/Caddyfile.yeni /etc/caddy/Caddyfile
  systemctl enable caddy >/dev/null 2>&1
  systemctl restart caddy
fi
sleep 1
systemctl is-active webkonsol-ttyd webkonsol-giris
