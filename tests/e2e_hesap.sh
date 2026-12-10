#!/usr/bin/env bash
# Üye hesabı uçtan uca testi: gerçek ttyd + giris.py + headless Chrome, GERÇEK Linux kullanıcısı (wk-e2e).
# root ister; kullanıcıyı, birimlerini ve ev klasörünü sonunda siler. Kullanım: tests/e2e_hesap.sh [çıktı-dizini]
set -euo pipefail
DEPO="$(cd "$(dirname "$0")/.." && pwd)"
D="${1:-$(mktemp -d)}"
mkdir -p "$D/veri" "$D/ekran"
chmod 711 "$D"
KOK=/deneme-kok-1234
PORT="${E2E_PORT:-17683}"
SIFRE="e2e-sifre-uzun-123"
UYE=wk-e2e
if id -u "$UYE" >/dev/null 2>&1; then echo "$UYE zaten var, önce sil" >&2; exit 1; fi
ANAHTAR=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import guvenlik as g; print(g.totp_yeni_anahtar())' "$DEPO")
python3 - "$DEPO" "$D" "$KOK" "$SIFRE" "$ANAHTAR" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import guvenlik as g
depo, d, kok, sifre, anahtar = sys.argv[1:]
g.json_yaz(f"{d}/ayar.json", {"kok": kok, "alan": "127.0.0.1", "kullanici": "yonetici",
                              **g.sifre_ozeti(sifre, tur=1000), "totp": {"anahtar": anahtar, "son_adim": -1}})
PY
DAVET=$(WEBKONSOL_AYAR="$D/ayar.json" python3 "$DEPO/ayar.py" hesap-linki | tail -1 | sed "s|https://127.0.0.1|http://127.0.0.1:$PORT|")
"$DEPO/ttyd-baslat" "$D/ttyd.sock" "$KOK" >"$D/ttyd.log" 2>&1 &
TTYD_PID=$!
WEBKONSOL_AYAR="$D/ayar.json" WEBKONSOL_VERI="$D/veri" WEBKONSOL_TTYD="$D/ttyd.sock" WEBKONSOL_PORT="$PORT" \
  PANO_DOSYA="$D/veri/pano.json" PANO_OLAY_DOSYA="$D/veri/pano-olaylar.jsonl" PANO_HAFIZA_DOSYA="$D/hafiza.md" \
  python3 "$DEPO/giris.py" >"$D/giris.log" 2>&1 &
GIRIS_PID=$!
temizle() {
  kill "$GIRIS_PID" "$TTYD_PID" 2>/dev/null || true
  for b in $(systemctl list-units --plain --no-legend 'wk-*-e2e-*' 'wk-sohbet-*' 2>/dev/null | awk '{print $1}'); do
    systemctl show -p User --value "$b" 2>/dev/null | grep -qx "$UYE" && systemctl stop "$b" || true
  done
  pkill -u "$UYE" 2>/dev/null || true; sleep 0.5
  id -u "$UYE" >/dev/null 2>&1 && userdel -r "$UYE" 2>/dev/null || true
  rm -rf "/run/screen/S-$UYE"
}
trap temizle EXIT
for _ in $(seq 50); do [ -S "$D/ttyd.sock" ] && break; sleep 0.1; done
sleep 0.5
NODE="${NODE:-/opt/node22/bin/node}"
export TABAN="http://127.0.0.1:$PORT$KOK" ANAHTAR SIFRE AYAR="$D/ayar.json" CIKTI="$D/ekran" DAVET UYE
"$NODE" "$DEPO/tests/e2e_hesap.mjs"
echo "--- geçmiş:"; cat "/home/$UYE/hafiza/sohbet-gecmisi.md" 2>/dev/null | tail -8
