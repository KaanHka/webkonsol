#!/usr/bin/env bash
# Gerçek ttyd + giris.py + headless Chrome ile uçtan uca test (127.0.0.1, dışarı açılmaz).
# Kendi test screen oturumunu açar ve sonunda kapatır; başka screen oturumlarına dokunmaz.
# Kullanım: tests/e2e.sh [çıktı-dizini]
set -euo pipefail
DEPO="$(cd "$(dirname "$0")/.." && pwd)"
D="${1:-$(mktemp -d)}"
mkdir -p "$D/veri" "$D/ekran" "$D/hafiza" "$D/beceri/sunucu-dagitimi"
printf -- '---\nname: sunucu-dagitimi\ndescription: Yerelde test edilen değişikliği yedekle, yükle, sağlık denetimi yap\n---\n# Sunucu dağıtımı\n\n1. Yedek al\n2. Yükle\n3. Sağlık denetimi\n' > "$D/beceri/sunucu-dagitimi/SKILL.md"
# Hafıza paneli için sahte notlar (gerçek hafıza dizinine dokunulmaz)
printf '# Kurallar\n\nÖrnek kural notu.\n' > "$D/hafiza/kurallar.md"
printf '# Pano özeti\n\nOtomatik.\n' > "$D/hafiza/proje-durum-panosu.md"
printf '# Sunucu: örnek\n\n- disk: 40 GB\n' > "$D/hafiza/sunucu-ornek.md"
printf '# Örnek proje\n\nİstek ve kararlar burada. Kurallar için [kurallar](kurallar.md).\n\n## Durum\n\n- **Canlı**: `v1.2`\n- Kalan: arama\n\n| Ne | Durum |\n|---|---|\n| API | bitti |\n| Panel | sürüyor |\n\nparola = Gizli123456\n' > "$D/hafiza/proje-ornek.md"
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
  PANO_HAFIZA_DOSYA="$D/hafiza.md" WEBKONSOL_HAFIZA="$D/hafiza" WEBKONSOL_BECERI="$D/beceri" WEBKONSOL_CLAUDE="$DEPO/tests/sahte_claude.py" python3 "$DEPO/giris.py" >"$D/giris.log" 2>&1 &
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
  CIKTI="$D/ekran" OTURUM HAFIZA="$D/hafiza"
if [ -n "${E2E_BETIK:-}" ]; then "$NODE" "$E2E_BETIK"; exit; fi     # yalnız verilen betik (ör. tests/goruntu.mjs)
"$NODE" "$DEPO/tests/e2e.mjs"
"$NODE" "$DEPO/tests/e2e_pano.mjs"
"$NODE" "$DEPO/tests/e2e_sohbet.mjs"
"$NODE" "$DEPO/tests/e2e_hafiza.mjs"
"$NODE" "$DEPO/tests/e2e_telefon.mjs"
