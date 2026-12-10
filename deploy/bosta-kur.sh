#!/usr/bin/env bash
# Çalışan Claude yanıtı kalmayınca kur.sh'ı bir kez çalıştırır; sağlık denetimi geçmezse önceki sürüme döner.
# Sohbetin içinden güncelleme için (giris yeniden başlayınca süren yanıt kesilir), kendi biriminde başlat:
#   systemd-run --collect --unit=webkonsol-bosta-kur <depo>/deploy/bosta-kur.sh [pano kart no ...] [bitti]
# "bitti" verilirse kurulum başarılı olunca kartlar Bitti'ye, başarısız olursa Sırada'ya çekilir.
set -uo pipefail
DEPO="$(cd "$(dirname "$0")/.." && pwd)"
KARTLAR=() SONRA=""
for a in "$@"; do if [ "$a" = bitti ]; then SONRA=bitti; else KARTLAR+=("$a"); fi; done
YEDEK="/var/lib/webkonsol/yedek-kur-$(date +%Y%m%d-%H%M%S)"
bildir() { echo "$1"; for k in "${KARTLAR[@]}"; do pano --yazan Claude-gorev not "$k" "$1" >/dev/null || true; done; }
tasi() { [ -z "$SONRA" ] || for k in "${KARTLAR[@]}"; do pano --yazan Claude-gorev guncelle "$k" --durum "$1" || true; done; }
calisan() { pgrep -P "$(systemctl show -p MainPID --value webkonsol-giris)" >/dev/null; }
saglikli() {
  local kok; kok=$(python3 -c 'import json; print(json.load(open("/etc/webkonsol/ayar.json"))["kok"])')
  for _ in $(seq 15); do
    sleep 1
    systemctl is-active --quiet webkonsol-giris webkonsol-ttyd &&
      [ "$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:7682$kok/giris")" = 200 ] &&
      [ "$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:7682$kok/sohbet/liste")" = 401 ] && return 0
  done
  return 1
}
bos=0
for _ in $(seq 14400); do                      # en çok 12 saat bekle
  if calisan; then bos=0; else bos=$((bos + 1)); fi
  [ "$bos" -ge 4 ] && break                    # ~12 sn kesintisiz boş
  sleep 3
done
[ "$bos" -ge 4 ] || { bildir "Canlıya alınamadı: 12 saat boyunca çalışan sohbet vardı. Yeniden başlatılmadı."; tasi sirada; exit 1; }
install -d -m 700 "$YEDEK"
cp -a /opt/webkonsol "$YEDEK/opt" && cp -a /var/lib/webkonsol/sohbetler /var/lib/webkonsol/pano.json "$YEDEK/" ||
  { bildir "Canlıya alınamadı: yedek alınamadı."; tasi sirada; exit 1; }
if "$DEPO/kur.sh" && saglikli; then
  bildir "Canlıya alındı ($(git -C "$DEPO" rev-parse --short HEAD)). Açık Sohbet sekmesini bir kez yenile."
  tasi bitti
else
  cp -a "$YEDEK/opt/." /opt/webkonsol/
  systemctl restart webkonsol-ttyd webkonsol-giris
  if saglikli; then bildir "Yeni sürüm açılmadı, önceki sürüme dönüldü. Yedek: $YEDEK"
  else bildir "Yeni sürüm açılmadı, geri dönüş de sağlıksız. Yedek: $YEDEK"; fi
  tasi sirada
  exit 1
fi
