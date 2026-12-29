#!/usr/bin/env bash
# Rilis ke prod Sigi berdasarkan versi (semantic versioning). Dijalankan oleh pemilik produk, bukan agen.
#
#   ./scripts/rilis-prod.sh web 1.2.0       backend + web -> https://hrms.sigihr.tech   (tag web-v1.2.0)
#   ./scripts/rilis-prod.sh mobile 1.2.0    EAS Update ke HP                            (tag mobile-v1.2.0)
#
# Versi baru = isi main-web / main-mobile di GitHub saat ini, dan cek otomatisnya harus sudah hijau:
#   patch (1.2.0 -> 1.2.1) perbaikan, minor (-> 1.3.0) fitur baru, major (-> 2.0.0) perubahan yang memutus versi lama.
# Versi yang sudah pernah dirilis = pasang ulang versi itu (kembali ke versi lama; database tidak ikut mundur).
set -euo pipefail
cd "$(dirname "$0")/.."
gagal() { echo "BATAL: $*" >&2; exit 1; }

BAGIAN="${1:-}"; VERSI="${2:-}"
[[ "$BAGIAN" =~ ^(web|mobile)$ ]] || gagal "pakai: $0 <web|mobile> <versi>, contoh: $0 web 1.2.0"
N='(0|[1-9][0-9]*)'
[[ "$VERSI" =~ ^$N\.$N\.$N$ ]] || gagal "versi harus berbentuk MAJOR.MINOR.PATCH, contoh 1.2.0"
TAG="$BAGIAN-v$VERSI"

git fetch -q origin "+refs/heads/main-$BAGIAN:refs/remotes/origin/main-$BAGIAN" --tags
BARU=""
if SHA="$(git rev-parse -q --verify "refs/tags/$TAG^{commit}")"; then
  echo "$TAG sudah pernah dirilis: memasang ulang versi itu."
else
  BARU=1
  SHA="$(git rev-parse "origin/main-$BAGIAN")"
  # Sebelum dipisah, repo ini memakai satu tag bersama (terakhir v0.2.0); penomoran melanjutkan dari sana.
  AKHIR="$(git tag -l "$BAGIAN-v*" | sed "s/^$BAGIAN-v//" | sort -V | tail -1)"; AKHIR="${AKHIR:-0.2.0}"
  IFS=. read -r a b c <<<"$AKHIR"
  case "$VERSI" in
    "$a.$b.$((c + 1))" | "$a.$((b + 1)).0" | "$((a + 1)).0.0") ;;
    *) gagal "versi terakhir $AKHIR; berikutnya harus $a.$b.$((c + 1)) (patch), $a.$((b + 1)).0 (minor), atau $((a + 1)).0.0 (major)" ;;
  esac
  CEK="$(curl -fsS "https://api.github.com/repos/faizrizky/hris/actions/runs?branch=main-$BAGIAN&head_sha=$SHA" \
    | jq -r '.workflow_runs[0] | "\(.status) \(.conclusion)"')" || gagal "tidak bisa membaca hasil cek di GitHub"
  [ "$CEK" = "completed success" ] || gagal "cek otomatis main-$BAGIAN (${SHA:0:7}) belum hijau: $CEK"
fi

echo; echo "Rilis $TAG ke PROD, commit $(git log -1 --format='%h %s' "$SHA")"
[ -t 0 ] || gagal "harus dijalankan langsung oleh pemilik produk di terminal"
read -r -p "Ketik $VERSI untuk melanjutkan: " JAWAB
[ "$JAWAB" = "$VERSI" ] || gagal "tidak jadi"

# Folder kerja terpisah: yang dirilis persis isi commit itu, bukan perubahan yang sedang dikerjakan di sini.
TMP="$(mktemp -d)"; trap 'git worktree remove --force "$TMP/rilis" 2>/dev/null || true; rm -rf "$TMP"' EXIT
git worktree add -q --detach "$TMP/rilis" "$SHA"
if [ "$BAGIAN" = web ]; then
  export DEPLOY_HOST=root@189.31.42.219 DEPLOY_KEY="$HOME/.ssh/hostinger_demo" DEPLOY_DIR=hris-docker
  "$TMP/rilis/docker/deploy.sh"
else
  cd "$TMP/rilis"
  npm ci --silent
  # Update hanya sampai ke HP bila bagian native-nya sama persis dengan APK yang terpasang.
  ID="$(npx --yes eas-cli build:list --platform android --channel preview --status finished --limit 1 --json --non-interactive | jq -r '.[0].id')"
  npx --yes eas-cli fingerprint:compare --build-id "$ID" --environment preview --non-interactive | tee "$TMP/fp.txt"
  grep -q '✅ .* matches ' "$TMP/fp.txt" || gagal "ada perubahan native sejak APK terakhir, jadi update tidak akan sampai ke HP. Buat APK baru dulu."
  ./scripts/kirim-update.sh "v$VERSI"
  cd - >/dev/null
fi

if [ -n "$BARU" ]; then
  # Catatan rilis = judul commit sejak versi sebelumnya; disimpan di tag, ditampilkan di GitHub Releases.
  DARI="$(git rev-parse -q --verify "refs/tags/$BAGIAN-v$AKHIR^{commit}" || true)"
  if [ "$BAGIAN" = web ]; then BERKAS=(docker scripts); else BERKAS=(. ':(exclude)docker'); fi
  if [ -n "$DARI" ]; then RENTANG=("$DARI..$SHA"); else RENTANG=(-20 "$SHA"); fi
  CATATAN="$(git log --no-merges --format='- %s' "${RENTANG[@]}" -- "${BERKAS[@]}")"
  git tag -a "$TAG" -m "$TAG" -m "${CATATAN:-Tanpa perubahan kode.}" "$SHA"; git push -q origin "refs/tags/$TAG"
fi
if [ "$BAGIAN" = web ]; then
  echo "==> Server Script, menu, dan field di semua site"
  ssh -i "$DEPLOY_KEY" "$DEPLOY_HOST" "cd $DEPLOY_DIR && ./seed/seed.sh --skrip --semua"
fi
echo "==> $TAG terpasang di prod"
