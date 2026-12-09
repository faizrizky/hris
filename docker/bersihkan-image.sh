#!/usr/bin/env bash
# ===========================================================================
# Membersihkan image rilis lama dan cache build di server supaya disk tidak penuh (11 GB per rilis).
#
#   ./bersihkan-image.sh                # selalu bersihkan
#   ./bersihkan-image.sh --jika-penuh   # hanya bila sisa disk kurang dari MIN_BEBAS_GB (bawaan 30)
#
# Dijaga: image rilis sekarang dan sebelumnya (tujuan ./release.sh --rollback), image yang sedang dipakai kontainer,
# dan image dasar. Hanya image hris-erpnext:*-ats-* yang dihapus; image aplikasi lain di server tidak disentuh.
# Dipanggil otomatis oleh deploy.sh sebelum build (bila disk hampir penuh) dan sesudah rilis berhasil. Tidak pernah gagal keras.
# ===========================================================================
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
IMAGE="${CUSTOM_IMAGE:-hris-erpnext}"
MIN="${MIN_BEBAS_GB:-30}"

bebas() { df -BG --output=avail / | tail -1 | tr -dc '0-9'; }
if [ "${1:-}" = "--jika-penuh" ] && [ "$(bebas)" -ge "$MIN" ]; then
  echo "==> Disk cukup ($(bebas) GB bebas); pembersihan dilewati"
  exit 0
fi

state() { [ -f .release-state ] && sed -n "s/^$1=//p" .release-state | tail -1 || true; }
KEEP=" $(state tag) $(state prev_tag) 16 $(docker ps --format '{{.Image}}' | sed -n "s|^$IMAGE:||p" | tr '\n' ' ') "

echo "==> Membersihkan image lama (bebas sebelum: $(bebas) GB; dijaga:$KEEP)"
removed=0
for t in $(docker images "$IMAGE" --format '{{.Tag}}' | grep -- '-ats-'); do
  case "$KEEP" in *" $t "*) continue;; esac
  docker rmi "$IMAGE:$t" >/dev/null 2>&1 && removed=$((removed + 1))
done
docker builder prune -af --filter until=48h >/dev/null 2>&1
echo "==> Image dihapus: $removed; bebas sesudah: $(bebas) GB"
exit 0
