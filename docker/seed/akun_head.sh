#!/usr/bin/env bash
# Akun uji kepala Facility Management dan Procurement di satu site. Pakai (dari folder docker/): ./seed/akun_head.sh falah.localhost
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
SITE="${1:?site}"
CRED=.credentials.local
touch "$CRED"; chmod 600 "$CRED"
for kv in FM_USER_EMAIL=fm.test@example.com FM_USER_PASSWORD=dev PROC_USER_EMAIL=procurement.test@example.com PROC_USER_PASSWORD=dev; do
  grep -q "^${kv%%=*}=" "$CRED" || echo "$kv" >> "$CRED"
done
set -a; . "./$CRED"; set +a
docker compose cp seed/akun_head.py backend:/tmp/akun_head.py
docker compose exec -T -e FM_USER_EMAIL -e FM_USER_PASSWORD -e PROC_USER_EMAIL -e PROC_USER_PASSWORD backend \
  bash -c "cd /home/frappe/frappe-bench/sites && ../env/bin/python -c \"import frappe; frappe.init(site='$SITE', sites_path='.'); frappe.connect(); exec(open('/tmp/akun_head.py').read())\""
