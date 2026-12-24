#!/usr/bin/env bash
# Rilis HRMS dari GitHub Actions lewat SSH. Kunci deploy-nya dipasang di authorized_keys server dengan forced command:
#   command="/root/hris-deploy/deploy-hrms.sh",restrict ssh-ed25519 …
# Perintah yang diterima hanya "hrms <sha 40 hex>", dan sha itu harus ada di cabang main-web.
# Dipasang dengan tangan di luar ~/hris-docker, supaya isi commit tidak bisa mengganti penjaganya sendiri.
set -euo pipefail
read -r SVC SHA EXTRA <<<"${SSH_ORIGINAL_COMMAND:-}"
[[ "$SVC" = hrms && "$SHA" =~ ^[0-9a-f]{40}$ && -z "${EXTRA:-}" ]] || { echo "perintah tidak valid" >&2; exit 2; }

BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$BASE/hris.git"; DIR="${HRMS_DIR:-/root/hris-docker}"; LOG="$BASE/deploy-${SHA:0:7}.log"
exec 9>"$BASE/.lock"; flock -n 9 || { echo "rilis lain sedang berjalan" >&2; exit 3; }

[ -d "$SRC" ] || git clone -q --bare --single-branch --branch main-web https://github.com/faizrizky/hris.git "$SRC"
git -C "$SRC" fetch -q origin +main-web:main-web
git -C "$SRC" merge-base --is-ancestor "$SHA" main-web 2>/dev/null || { echo "commit $SHA tidak ada di main-web" >&2; exit 4; }

echo "==> HRMS: merilis ${SHA:0:7}"
git -C "$SRC" archive "$SHA:docker" | tar -x -C "$DIR"
cd "$DIR"
# Lepas dari koneksi ssh (setsid): putus di tengah migrasi tidak boleh menghentikan rilis. Kuncinya ikut terbawa.
setsid bash -c '
  set -eo pipefail
  ./bersihkan-image.sh --jika-penuh
  tag="$(./build-ats-image.sh "$0" | tail -1)"
  ./release.sh "${tag##*:}"
  ./seed/seed.sh --skrip --semua
  ./bersihkan-image.sh || true
' "${SHA:0:7}" >"$LOG" 2>&1 </dev/null &
pid=$!
# Log Actions terbuka untuk umum: hanya judul langkah yang diteruskan, nama site klien tidak.
tail -n +1 --pid="$pid" -f "$LOG" | grep --line-buffered -E '^(==> |!! )' || true
wait "$pid" || { echo "GAGAL; log lengkap di server: $LOG" >&2; exit 1; }
echo "==> selesai: hrms ${SHA:0:7}"
