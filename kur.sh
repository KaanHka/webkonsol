#!/usr/bin/env bash
# Webkonsol kurulum/güncelleme (root). Depodaki dosyaları /opt/webkonsol'a kopyalar, systemd servislerini
# yazar ve yeniden başlatır. --caddy: Caddyfile'ı da yazar, doğrular ve Caddy'yi yeniden başlatır.
# Önce bir kez: python3 ayar.py kurulum-linki   (ayar.json'u ve gizli kök yolu oluşturur)
# Not: ttyd yeniden başlarken açık tarayıcı terminalleri kopar (screen oturumları sürer).
set -euo pipefail
cd "$(dirname "$0")"
AYAR="${WEBKONSOL_AYAR:-/etc/webkonsol/ayar.json}"
[ -f "$AYAR" ] || { echo "$AYAR yok: önce python3 ayar.py kurulum-linki"; exit 1; }
KOK=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["kok"])' "$AYAR")
[[ "$KOK" =~ ^/[a-z0-9-]{8,64}$ ]] || { echo "ayar.json'daki kök yol geçersiz"; exit 1; }

install -d -m 755 /opt/webkonsol
install -m 644 guvenlik.py arayuz.py oturum.py hesap.py sohbet.py dosya.py telegram_bot.py ozellik.py rutin.py sunucu_durum.py pano_arayuz.html sohbet_arayuz.html /opt/webkonsol/
install -m 755 sohbet_screen.py giris.py ayar.py pano.py screen-baglan ttyd-baslat /opt/webkonsol/
install -m 755 deploy/pano-komutu /usr/local/bin/pano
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
