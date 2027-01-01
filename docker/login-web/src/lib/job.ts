// Job form: calls to sentra_ats/job_form.py (signed-in users only), plus the page's texts.
import type { Lang } from "@/lib/i18n";
import { post } from "@/lib/resume";

export type Options = { templates: string[]; companies: string[]; company: string; designations: string[]; csrf_token: string };

export async function getOptions(lang: Lang): Promise<Options> {
  const res = await fetch(`/api/method/sentra_ats.job_form.options?lang=${lang}`, { headers: { Accept: "application/json" }, credentials: "same-origin" });
  if (!res.ok) throw new Error(String(res.status));
  return (await res.json()).message;
}

export const save = (f: FormData, csrf: string) =>
  post<{ ok: boolean; name?: string; title?: string; message?: string }>("job_form.save", f, { "X-Frappe-CSRF-Token": csrf });

export const JOB = {
  id: {
    title: "Buat Lowongan",
    subtitle: "Isi kebutuhan posisi. Lowongan langsung tersimpan dan siap menerima CV.",
    position: "Nama posisi",
    criteria: "Kriteria penilaian CV",
    criteriaHint: "CV pelamar dinilai dari kriteria ini. Pisahkan dengan koma. Kriteria yang kosong tidak dinilai.",
    screening: "Penilaian",
    template: "Template skrining",
    company: "Perusahaan",
    save: "Simpan lowongan",
    saving: "Menyimpan...",
    saved: "Lowongan tersimpan",
    savedHint: "{0} sudah masuk ke daftar lowongan. Unggah CV pelamar dari halaman lowongan.",
    open: "Buka lowongan",
    another: "Buat lowongan lain",
    denied: "Akun Anda tidak memiliki izin untuk membuat lowongan. Hubungi admin perusahaan Anda.",
    failed: "Halaman tidak dapat dimuat. Silakan coba lagi.",
    noTemplate: "Belum ada template skrining yang aktif. Buat template terlebih dahulu di Sigi ATS.",
    error: "Terjadi kesalahan. Silakan coba lagi.",
  },
  en: {
    title: "Create a Job Opening",
    subtitle: "Describe the position. The job opening is saved right away, ready to receive resumes.",
    position: "Position name",
    criteria: "Resume scoring criteria",
    criteriaHint: "Resumes are scored on these criteria. Separate items with commas. A criterion left empty is not scored.",
    screening: "Scoring",
    template: "Screening template",
    company: "Company",
    save: "Save job opening",
    saving: "Saving...",
    saved: "Job opening saved",
    savedHint: "{0} is now in your job openings. Upload resumes from the job opening page.",
    open: "Open job opening",
    another: "Create another",
    denied: "Your account is not allowed to create job openings. Contact your company's administrator.",
    failed: "The page could not be loaded. Please try again.",
    noTemplate: "There is no active screening template yet. Create one in Sigi ATS first.",
    error: "Something went wrong. Please try again.",
  },
} as const;
