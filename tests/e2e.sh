#!/usr/bin/env bash
# Gerçek ttyd + giris.py + headless Chrome ile uçtan uca test (127.0.0.1, dışarı açılmaz).
# Kendi test screen oturumunu açar ve sonunda kapatır; başka screen oturumlarına dokunmaz.
# Kullanım: tests/e2e.sh [çıktı-dizini]
set -euo pipefail
DEPO="$(cd "$(dirname "$0")/.." && pwd)"
D="${1:-$(mktemp -d)}"
mkdir -p "$D/veri" "$D/ekran"
KOK=/deneme-kok-1234
PORT="${E2E_PORT:-17682}"
SIFRE="e2e-sifre-uzun-123"
ANAHTAR=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import guvenlik as g; print(g.totp_yeni_anahtar())' "$DEPO")
python3 - "$DEPO" "$D" "$KOK" "$SIFRE" "$ANAHTAR" <<'EOF'
import sys
sys.path.insert(0, sys.argv[1])
import guvenlik as g
depo, d, kok, sifre, anahtar = sys.argv[1:]
g.json_yaz(f"{d}/ayar.json", {"kok": kok, "alan": "127.0.0.1", "kullanici": "yonetici",
                              **g.sifre_ozeti(sifre, tur=1000), "totp": {"anahtar": anahtar, "son_adim": -1}})
EOF
OTURUM="konsol-test-$$"
: > "$D/fare.log"
screen -dmS "$OTURUM" python3 "$DEPO/tests/fare_uygulama.py" "$D/fare.log"
"$DEPO/ttyd-baslat" "$D/ttyd.sock" "$KOK" >"$D/ttyd.log" 2>&1 &
TTYD_PID=$!
PANO_PROJELER="genel:Genel,web:Web,api:API,analiz:Analiz,altyapi:Altyapı" WEBKONSOL_AYAR="$D/ayar.json" WEBKONSOL_VERI="$D/veri" WEBKONSOL_TTYD="$D/ttyd.sock" WEBKONSOL_PORT="$PORT" \
  WEBKONSOL_CLAUDE_KAYITLARI="$D/konusma" SAHTE_CLAUDE_KONUSMA="$D/konusma" \
  PANO_HAFIZA_DOSYA="$D/hafiza.md" WEBKONSOL_CLAUDE="$DEPO/tests/sahte_claude.py" python3 "$DEPO/giris.py" >"$D/giris.log" 2>&1 &
GIRIS_PID=$!
temizle() {
  kill "$GIRIS_PID" "$TTYD_PID" 2>/dev/null || true
  screen -S "$OTURUM" -X quit >/dev/null 2>&1 || true
}
trap temizle EXIT
for _ in $(seq 50); do [ -S "$D/ttyd.sock" ] && break; sleep 0.1; done
sleep 0.5
NODE="${NODE:-/opt/node22/bin/node}"
export TABAN="http://127.0.0.1:$PORT$KOK" ANAHTAR SIFRE FARE_LOG="$D/fare.log" AYAR="$D/ayar.json" \
  CIKTI="$D/ekran" OTURUM
"$NODE" "$DEPO/tests/e2e.mjs"
"$NODE" "$DEPO/tests/e2e_pano.mjs"
"$NODE" "$DEPO/tests/e2e_sohbet.mjs"
