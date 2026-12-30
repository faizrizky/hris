// Check your Resume: calls to the guest API in sentra_ats/cv_check.py, plus the page's texts.
import type { Lang } from "@/lib/i18n";

export const EDUCATION = ["SMA/SMK", "D3", "D4/S1", "S2", "S3"];

export type Metric = { metric: string; score: number; status: "ok" | "mid" | "bad"; note: string };
export type Result = { total: number; passed: boolean; pass_score: number | null; metrics: Metric[]; missing_skills: string[]; title?: string };
export type Status =
  | { state: "waiting"; ahead?: number }
  | { state: "done"; result: Result }
  | { state: "review" | "expired"; message: string; reason?: string };
export type JobInfo = { name: string; title: string; department?: string; description: string; criteria: [string, string[]][]; pass_score: number; max_mb: number };
export type Config = { job: JobInfo | null; unavailable?: boolean; guidance?: string[]; jobs: { name: string; job_title: string }[]; max_mb: number };

export class LimitError extends Error {}

export async function post<T>(method: string, body: FormData, headers: Record<string, string> = {}): Promise<T> {
  const res = await fetch(`/api/method/sentra_ats.${method}`, { method: "POST", body, headers: { Accept: "application/json", ...headers }, credentials: "same-origin" });
  if (res.status === 429) throw new LimitError();
  const json = await res.json().catch(() => ({}));
  if (json.message !== undefined) return json.message as T;
  let message = "";
  try {
    message = JSON.parse(JSON.parse(json._server_messages || "[]")[0]).message;
  } catch {}
  throw new Error(message);
}

export const getConfig = (job: string, lang: Lang) => {
  const f = new FormData();
  f.set("job", job);
  f.set("lang", lang);
  return post<Config>("cv_check.config", f);
};
export const submit = (f: FormData) => post<{ ok: boolean; token?: string; message?: string }>("cv_check.submit", f);
export const status = (token: string, lang: Lang) => {
  const f = new FormData();
  f.set("token", token);
  f.set("lang", lang);
  return post<Status>("cv_check.status", f);
};

export const T = {
  id: {
    title: "Check your Resume",
    egPosition: "Contoh: Staf Administrasi",
    egDescription: "Contoh: mengelola dokumen, menyusun laporan, dan berkoordinasi dengan tim terkait.",
    egRequired: "Contoh: Microsoft Excel, Komunikasi",
    egPreferred: "Contoh: Bahasa Inggris, Google Workspace",
    egMajors: "Contoh: Manajemen, Akuntansi",
    egTitles: "Contoh: Staf Administrasi, Admin Kantor",
    egCerts: "Contoh: TOEFL, Sertifikat Kompetensi",
    egYears: "Contoh: 2",
    egPhone: "Contoh: 081234567890",
    subtitle: "Lihat skor CV Anda terhadap lowongan, langsung di halaman ini.",
    intro: "Masukkan lowongan yang Anda tuju, lalu CV Anda. Hasilnya tampil di sini; lowongan dan CV tersimpan di daftar kami.",
    introJob: "Kirim CV dan data di bawah. CV dinilai dengan kriteria yang sama dengan tim HR, dan Anda juga masuk ke daftar pelamar lowongan ini.",
    job: "Lowongan",
    position: "Posisi yang dituju",
    description: "Deskripsi pekerjaan",
    descriptionHint: "Tugas dan tanggung jawab pekerjaan, beberapa kalimat.",
    criteria: "Yang kami nilai",
    criteriaHint: "CV dinilai dari kriteria ini. Pisahkan dengan koma. Kriteria yang kosong tidak dinilai.",
    required: "Keahlian wajib",
    preferred: "Keahlian pilihan",
    education: "Pendidikan minimal",
    years: "Pengalaman minimal (tahun)",
    majors: "Jurusan",
    titles: "Jabatan yang relevan",
    certs: "Sertifikasi",
    you: "Data dan CV Anda",
    name: "Nama lengkap",
    email: "Alamat email",
    phone: "Nomor HP",
    city: "Kota domisili",
    cv: "CV (PDF, maks. {0} MB)",
    consent: "Saya setuju nama, kontak, dan CV saya diproses perusahaan untuk menilai lamaran ini dan disimpan di daftar pelamar selama proses seleksi dan kebijakan retensi perusahaan. Saya dapat meminta HR menghapusnya.",
    agree: "Saya setuju (UU No. 27/2022 tentang Pelindungan Data Pribadi).",
    send: "Kirim dan cek CV saya",
    openJobs: "Atau pakai lowongan yang kami buka:",
    sending: "Mengirim CV Anda...",
    waiting: "Menunggu giliran dibaca. CV sebelum Anda: {0}",
    reading: "Membaca CV Anda...",
    error: "Terjadi kesalahan. Silakan coba lagi.",
    limit: "Terlalu banyak percobaan dari koneksi Anda. Coba lagi nanti.",
    pdfOnly: "Lampirkan CV dalam format PDF.",
    retry: "Coba CV lain",
    total: "Skor total",
    of: "dari 100",
    passmark: "Batas lolos {0}",
    ok: "Lolos",
    todo: "Perlu dilengkapi",
    details: "Skor per kriteria",
    sub: "Bandingkan CV Anda dengan lowongan ini.",
    missing: "Keahlian yang belum ditemukan di CV Anda",
    skillsTab: "Keahlian yang kurang",
    pass: "Skor Anda di atas batas lolos.",
    fail: "Skor Anda belum mencapai batas lolos. Lengkapi bagian yang ditandai.",
    forJob: "Tentang lowongan",
    whatWeScore: "Yang kami nilai",
    tips: "Agar hasil terbaik",
    unavailable: "Lowongan ini tidak tersedia untuk cek CV.",
    seeJobs: "Isi lowongan sendiri",
  },
  en: {
    title: "Check your Resume",
    egPosition: "Example: Administrative Staff",
    egDescription: "Example: manage documents, prepare reports and coordinate with related teams.",
    egRequired: "Example: Microsoft Excel, Communication",
    egPreferred: "Example: English, Google Workspace",
    egMajors: "Example: Management, Accounting",
    egTitles: "Example: Administrative Staff, Office Admin",
    egCerts: "Example: TOEFL, Competency Certificate",
    egYears: "Example: 2",
    egPhone: "Example: 081234567890",
    subtitle: "See how your resume scores against the job, right on this page.",
    intro: "Enter the job you are aiming for, then your resume. You see the score here, and the job and your resume are saved in our list.",
    introJob: "Send your resume and the details below. It is scored with the same criteria as the HR team, and you are added to the applicant list of this job.",
    job: "The job",
    position: "Job position",
    description: "Job description",
    descriptionHint: "Tasks and responsibilities of the job, in a few sentences.",
    criteria: "What we score",
    criteriaHint: "The resume is scored on these criteria. Separate items with commas. A criterion left empty is not scored.",
    required: "Required skills",
    preferred: "Preferred skills",
    education: "Minimum education",
    years: "Minimum years of experience",
    majors: "Education majors",
    titles: "Relevant job titles",
    certs: "Certifications",
    you: "Your details and resume",
    name: "Full name",
    email: "Email address",
    phone: "Phone number",
    city: "City or domicile",
    cv: "Resume (PDF, up to {0} MB)",
    consent: "I agree that my name, contact details and resume are processed by the company to assess my application for this job, and kept in its applicant list for as long as the selection process and the company's retention policy require. I can ask HR to delete them.",
    agree: "I agree (Law No. 27/2022 on Personal Data Protection).",
    send: "Send and check my resume",
    openJobs: "Or use a job we have open:",
    sending: "Sending your resume...",
    waiting: "Waiting in line to be read. Resumes before yours: {0}",
    reading: "Reading your resume...",
    error: "Something went wrong. Please try again.",
    limit: "Too many attempts from your connection. Please try again later.",
    pdfOnly: "Attach your resume as a PDF file.",
    retry: "Try another resume",
    total: "Total score",
    of: "of 100",
    passmark: "Pass mark {0}",
    ok: "Passed",
    todo: "Needs work",
    details: "Score per criterion",
    sub: "Compare your resume with this job.",
    missing: "Skills not found in your resume",
    skillsTab: "Missing skills",
    pass: "Your score is above the pass mark.",
    fail: "Your score is below the pass mark. Complete the items marked.",
    forJob: "About the job",
    whatWeScore: "What we score",
    tips: "For the best result",
    unavailable: "This job opening is not available for resume checks.",
    seeJobs: "Enter your own job",
  },
} as const;
