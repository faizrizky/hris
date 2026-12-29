# Sigi HRIS

HRIS multi-perusahaan: aplikasi karyawan di Android dan iOS, serta web HR di atas
ERPNext / Frappe HR v16.

Web: [hrms.sigihr.tech](https://hrms.sigihr.tech) · [sigihr.tech](https://sigihr.tech)

## Fitur

| Aplikasi HP | Web HR |
| --- | --- |
| Absensi dengan GPS dan verifikasi wajah | Data karyawan, cabang, departemen, jabatan |
| Cuti, lembur, dan persetujuannya | Shift, roster, dan kehadiran |
| Slip gaji dan dokumen karyawan | Rekrutmen: screening CV dan background check |
| Pengumuman, notifikasi, penilaian kinerja | Onboarding, mutasi, dan offboarding |

## Teknologi

- **Aplikasi:** React Native 0.86, Expo 57, TypeScript
- **Backend:** ERPNext, Frappe HR, dan app sendiri [`sentra_ats`](docker/apps/sentra_ats)
- **Halaman login:** Next.js ([`docker/login-web`](docker/login-web))
- **Operasional:** Docker Compose, satu site per perusahaan

## Menjalankan

Aplikasi HP, dengan data contoh (tanpa backend):

```bash
npm install
npx expo start
```

Pindai QR dengan Expo Go. Push notification butuh APK sendiri
(`eas build -p android --profile preview`).

Untuk memakai backend ERPNext, isi `.env`:

```bash
EXPO_PUBLIC_USE_ERPNEXT=1
EXPO_PUBLIC_API_BASE_URL=http://<alamat-server>:8080
```

Backend lokal: ikuti [`docker/README.md`](docker/README.md).

## Struktur

```
src/          aplikasi HP (screens, components, services)
docker/       backend: app Frappe, seed, server script, skrip rilis
scripts/      rilis ke prod dan pembaruan aplikasi
```

## Branch dan rilis

| Branch | Tujuan |
| --- | --- |
| `staging-web`, `staging-mobile` | Uji di staging |
| `main-web`, `main-mobile` | Sumber rilis prod; hanya menerima merge dari staging |

Rilis prod memakai [semantic versioning](https://semver.org) dan dijalankan
pemilik produk:

```bash
./scripts/rilis-prod.sh web 1.2.3
./scripts/rilis-prod.sh mobile 1.2.3
```

Catatan tiap rilis ada di [Releases](https://github.com/faizrizky/hris/releases).
