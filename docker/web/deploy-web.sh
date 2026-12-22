#!/usr/bin/env bash
# Dipanggil dari GitHub Actions lewat SSH (kunci deploy dengan forced command, lihat README):
#   "<cms|landing> <sha 40 hex> [migrate]"
# Menarik image, migrasi (CMS, bila diminta), ganti kontainer, tunggu sehat, dan kembali ke tag lama bila gagal.
set -euo pipefail
read -r SVC SHA MIG <<<"${SSH_ORIGINAL_COMMAND:-}"
[[ "$SVC" =~ ^(cms|landing)$ && "$SHA" =~ ^[0-9a-f]{40}$ && "${MIG:-}" =~ ^(migrate)?$ ]] || { echo "perintah tidak valid" >&2; exit 2; }

cd /root/hris-web
exec 9>/root/hris-web/.deploy.lock; flock -n 9 || { echo "deploy lain sedang berjalan" >&2; exit 3; }

UP="$(echo "$SVC" | tr a-z A-Z)"
IMAGE_VAR="${UP}_IMAGE"; TAG_VAR="${UP}_TAG"
set -a; . ./.env; set +a
IMAGE="${!IMAGE_VAR}"; PREV="${!TAG_VAR}"
echo "==> $SVC: $PREV -> $SHA"

docker pull "$IMAGE:$SHA"

if [ "$SVC" = cms ] && [ "${MIG:-}" = migrate ]; then
  echo "==> migrasi database"
  docker pull "$IMAGE-builder:$SHA"
  docker run --rm --network hris-web_default -e NODE_ENV=production \
    -e DATABASE_URL="postgres://hris:${DB_PASSWORD}@db:5432/hris" \
    -e PAYLOAD_SECRET -e REVALIDATE_SECRET -e CONTACT_API_KEY -e SERVER_URL -e FRONTEND_URL \
    "$IMAGE-builder:$SHA" npm run migrate
fi

# export juga: variabel shell (dari ". ./.env") mengalahkan isi .env di docker compose
settag() { sed -i "s|^${TAG_VAR}=.*|${TAG_VAR}=$1|" .env; export "${TAG_VAR}=$1"; }
wait_healthy() {
  for _ in $(seq 1 30); do
    st="$(docker inspect -f '{{.State.Health.Status}}' "hris-web-${SVC}-1" 2>/dev/null || echo none)"
    [ "$st" = healthy ] && return 0
    sleep 5
  done
  return 1
}

settag "$SHA"
docker compose up -d "$SVC"
running() { docker inspect -f '{{.Config.Image}}' "hris-web-${SVC}-1"; }
if ! wait_healthy || [ "$(running)" != "$IMAGE:$SHA" ]; then
  echo "!! tidak sehat, kembali ke $PREV" >&2
  settag "$PREV"; docker compose up -d "$SVC"; wait_healthy || true
  exit 1
fi

# Landing menyimpan cache halaman di kontainer; kontainer baru sudah bersih. Hapus image lama (sisakan 3 terbaru).
docker images --format '{{.Repository}}:{{.Tag}} {{.CreatedAt}}' | awk -v r="$IMAGE:" 'index($1,r)==1{print $1}' | tail -n +4 | xargs -r docker rmi 2>/dev/null || true
echo "==> selesai: $SVC $SHA"
