#!/usr/bin/env bash
# Passkey uçtan uca tarayıcı testi (localhost, sanal authenticator). Kullanım: tests/e2e_passkey.sh [çıktı-dizini]
set -euo pipefail
DEPO="$(cd "$(dirname "$0")/.." && pwd)"
D="${1:-$(mktemp -d)}"
mkdir -p "$D/veri" "$D/ekran"
KOK=/deneme-kok-1234
PORT="${E2E_PORT:-17683}"
SIFRE="e2e-sifre-uzun-123"
ANAHTAR=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import guvenlik as g; print(g.totp_yeni_anahtar())' "$DEPO")
python3 - "$DEPO" "$D" "$KOK" "$SIFRE" "$ANAHTAR" "$PORT" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import guvenlik as g
depo, d, kok, sifre, anahtar, port = sys.argv[1:]
g.json_yaz(f"{d}/ayar.json", {"kok": kok, "alan": "localhost", "koken": f"http://localhost:{port}", "kullanici": "yonetici",
                              **g.sifre_ozeti(sifre, tur=1000), "totp": {"anahtar": anahtar, "son_adim": -1}})
PY
WEBKONSOL_AYAR="$D/ayar.json" WEBKONSOL_VERI="$D/veri" WEBKONSOL_TTYD="$D/yok.sock" WEBKONSOL_PORT="$PORT" \
  PANO_DOSYA="$D/veri/pano.json" PANO_OLAY_DOSYA="$D/veri/pano-olaylar.jsonl" PANO_HAFIZA_DOSYA="$D/hafiza.md" \
  python3 "$DEPO/giris.py" >"$D/giris.log" 2>&1 &
GIRIS_PID=$!
trap 'kill $GIRIS_PID 2>/dev/null || true' EXIT
sleep 1
export TABAN="http://localhost:$PORT$KOK" ANAHTAR SIFRE AYAR="$D/ayar.json" CIKTI="$D/ekran"
"${NODE:-/opt/node22/bin/node}" "$DEPO/tests/e2e_passkey.mjs"
