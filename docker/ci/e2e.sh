#!/usr/bin/env bash
# Uji end-to-end terhadap server yang sedang jalan; dipakai CI (stack sementara) dan sesudah rilis (staging).
#   ./e2e.sh http://127.0.0.1:8080
# Alat: curl, python3, uvx (schemathesis), k6, npx (axe + lighthouse). CHROMEDRIVER opsional.
set -uo pipefail
BASE="${1:?Pemakaian: ./e2e.sh <url>}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(mktemp -d)"
fail=0
ok()   { echo "  OK    $*"; }
bad()  { echo "  GAGAL $*"; fail=1; }
is()   { local got; got="$(curl -s -o /dev/null -m 30 -w '%{http_code}' "${@:3}" "$BASE$2")"; [ "$got" = "$1" ] && ok "$2 -> $got" || bad "$2 -> $got (harus $1) ${*:3}"; }

echo "==> Halaman dan endpoint publik"
is 200 /login
is 200 /check-resume
is 200 /api/method/ping
is 200 /api/method/hris_get_app_update
is 200 /api/method/hris_get_langganan
is 403 /api/resource/Employee
is 403 /api/method/sentra_ats.job_form.options
is 403 "/api/resource/HR%20Announcement" -X POST -H 'Content-Type: application/json' -d '{}'
# Parameter kosong harus dijawab wajar, bukan 500.
for m in web.job_opening_title cv_check.status job_form.save exit_questionnaire.submit bgc.consent.submit_candidate_consent; do
  got="$(curl -s -o /dev/null -m 30 -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{}' "$BASE/api/method/sentra_ats.$m")"
  [ "$got" -lt 500 ] && ok "$m kosong -> $got" || bad "$m kosong -> $got"
done

echo "==> Header dan cache"
head="$(curl -sI -m 30 "$BASE/login" | tr -d '\r')"
for h in X-Content-Type-Options X-Frame-Options Referrer-Policy; do
  grep -qi "^$h:" <<<"$head" && ok "header $h" || bad "header $h tidak ada"
done
js="$(curl -s -m 30 "$BASE/login" | grep -oE '/assets/sentra_ats/login/_next/static/[^"]+\.js' | head -1)"
assethead="$(curl -sI -m 30 "$BASE$js" | tr -d '\r')"
grep -qi '^cache-control:.*max-age=31536000' <<<"$assethead" && ok "aset login disimpan setahun" || bad "aset login tanpa cache ($js)"
grep -qi '^x-content-type-options:' <<<"$assethead" && ok "aset tetap berheader keamanan" || bad "aset kehilangan header keamanan"

echo "==> Schemathesis"
uvx -q schemathesis@4.36.5 run "$HERE/public-openapi.json" --url "$BASE" --checks not_a_server_error \
  --max-examples 15 --rate-limit 5/s --phases examples,fuzzing --no-color >"$OUT/st.txt" 2>&1 \
  && ok "tidak ada error 500" || { bad "schemathesis"; tail -30 "$OUT/st.txt"; }

echo "==> k6"
${K6_CMD:-k6} run -q -e BASE="$BASE" - <"$HERE/k6-smoke.js" >"$OUT/k6.txt" 2>&1 && ok "smoke lulus" || { bad "k6"; tail -20 "$OUT/k6.txt"; }

echo "==> axe-core"
for p in /login /check-resume; do
  # Sekali ulang: sesi ChromeDriver kadang putus sendiri; pelanggaran sungguhan tetap gagal dua kali.
  axe() { npx --yes @axe-core/cli@4.14.1 "$BASE$p" --exit --load-delay 3000 ${CHROMEDRIVER:+--chromedriver-path "$CHROMEDRIVER"} >"$OUT/axe.txt" 2>&1; }
  axe || axe && ok "$p tanpa pelanggaran" || { bad "axe $p"; grep -vE '^\s*$' "$OUT/axe.txt" | tail -20; }
done

echo "==> Lighthouse (aksesibilitas >= 0.9; performa hanya dicatat)"
npx --yes lighthouse@13.9.1 "$BASE/login" --quiet --output=json --output-path="$OUT/lh.json" \
  --chrome-flags="--headless=new --no-sandbox" >/dev/null 2>&1
python3 -I - "$OUT/lh.json" <<'PY' || fail=1
import json, sys
d = json.load(open(sys.argv[1]))
s = {k: v["score"] for k, v in d["categories"].items()}
print("  ", s)
sys.exit(0 if s["accessibility"] >= 0.9 else 1)
PY

[ "$fail" = 0 ] && echo "==> SEMUA LULUS" || echo "==> ADA YANG GAGAL"
exit "$fail"
