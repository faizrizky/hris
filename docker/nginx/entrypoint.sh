#!/bin/bash
# Entrypoint frontend: tulis site-map, jalankan entrypoint resmi (tanpa nginx), lalu koreksi /socket.io.
# Template resmi mengisi Origin dengan <proto>://<site> (mis. https://demo.localhost) sehingga socket menolak
# ("Invalid origin") karena tidak sama dengan Host. Origin asli browser dipakai: pemeriksaan origin=host tetap jalan,
# dan server socket memanggil balik Frappe lewat alamat publik yang memang bisa dijangkau.
set -e
envsubst '${DEFAULT_SITE}' < /templates/hris/site-map.conf.template > /etc/nginx/conf.d/00-site-map.conf
sed '/^nginx -g/d' /usr/local/bin/nginx-entrypoint.sh | bash
sed -i 's|proxy_set_header Origin .*;|proxy_set_header Origin $hris_socket_origin;|' /etc/nginx/conf.d/frappe.conf
grep -q 'proxy_set_header Origin $hris_socket_origin;' /etc/nginx/conf.d/frappe.conf
# Berkas halaman login bernama sesuai isinya, jadi boleh disimpan browser setahun. Dipakai `expires`, bukan
# add_header: add_header di dalam location membuang header keamanan yang diwarisi.
sed -i '0,/location \/assets {/s||location /assets/sentra_ats/login/_next/static/ { expires 1y; try_files $uri =404; }\n\tlocation /assets {|' /etc/nginx/conf.d/frappe.conf
grep -q 'login/_next/static/ { expires 1y;' /etc/nginx/conf.d/frappe.conf
exec nginx -g 'daemon off;'
