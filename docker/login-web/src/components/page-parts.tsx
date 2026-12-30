"use client";

// The parts the Check your Resume page and the job form share.
import { Award, BookOpen, Briefcase, ChevronDown, Clock, Globe, GraduationCap, Sparkles, Users } from "lucide-react";

import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { Lang } from "@/lib/i18n";
import { EDUCATION, type T } from "@/lib/resume";

const MARK = "/assets/sentra_ats/images/sigi-mark.png";
export const field = "h-12 rounded-[0.625rem] border-[1.5px] border-[#d8dde5] bg-white pl-[3.25rem] text-base placeholder:text-[#6b778c] md:text-base";

function switchLang(next: Lang) {
  const q = new URLSearchParams(location.search);
  q.set("lang", next);
  location.search = q.toString();
}

export function Shell({ lang, children }: { lang: Lang; children: React.ReactNode }) {
  return (
    <main className="relative isolate min-h-svh overflow-hidden bg-gradient-to-b from-[#f2f7fe] to-[#edf5ff] text-foreground">
      <div aria-hidden className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute -top-72 -left-40 size-[46rem] rounded-full bg-gradient-to-r from-transparent via-[#d6eafe] to-[#b3d9fc] opacity-70" />
        <div className="absolute -right-80 top-40 size-[48rem] rounded-full bg-gradient-to-b from-transparent to-[#cfe6fe] opacity-80" />
      </div>
      <header className="flex items-center justify-between px-5 pt-5 sm:px-10 sm:pt-8">
        <div className="flex items-center gap-2.5">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={MARK} alt="" className="h-10 w-auto sm:h-12" />
          <span className="font-brand text-[1.75rem] leading-none font-extrabold tracking-[-0.005em] text-[#13234a] sm:text-[2.1rem]">Sigi ATS</span>
        </div>
        <button type="button" onClick={() => switchLang(lang === "id" ? "en" : "id")} aria-label={lang === "id" ? "ID, switch to English" : "EN, ganti ke Bahasa Indonesia"} className="flex items-center gap-1.5 rounded-lg px-2 py-1 text-sm font-semibold text-[#13234a] hover:bg-white/60 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none">
          <Globe className="size-5" />
          {lang.toUpperCase()}
          <ChevronDown className="size-4" />
        </button>
      </header>
      {children}
    </main>
  );
}

export function JobFields({ t, edu, setEdu, titles }: { t: Record<keyof (typeof T)["id"], string>; edu: string; setEdu: (v: string) => void; titles?: string[] }) {
  return (
    <>
      <Section n={1} title={t.job} />
      <Field label={`${t.position} *`} id="job_title" icon={<Briefcase />}><Input id="job_title" name="job_title" className={field} maxLength={80} placeholder="QA Engineer" list={titles && "titles"} required />
        {titles && <datalist id="titles">{titles.map((x) => <option key={x} value={x} />)}</datalist>}
      </Field>
      <Field label={`${t.description} *`} id="job_description" hint={t.descriptionHint}><Textarea id="job_description" name="job_description" rows={5} maxLength={3000} className="rounded-[0.625rem] border-[1.5px] border-[#d8dde5] bg-white px-3 py-2.5 text-base placeholder:text-[#6b778c] md:text-base" required /></Field>
      <Section n={2} title={t.criteria} hint={t.criteriaHint} />
      <Field label={`${t.required} *`} id="required_skills" icon={<Sparkles />}><Input id="required_skills" name="required_skills" className={field} maxLength={600} placeholder="Manual Testing, SQL" required /></Field>
      <Field label={t.preferred} id="preferred_skills" icon={<Sparkles />}><Input id="preferred_skills" name="preferred_skills" className={field} maxLength={600} placeholder="Selenium, Postman" /></Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={`${t.education} *`} id="min_education" icon={<GraduationCap />}>
          <Select value={edu} onValueChange={setEdu}>
            <SelectTrigger id="min_education" className={`${field} justify-between`}><SelectValue /></SelectTrigger>
            <SelectContent>{EDUCATION.map((e) => <SelectItem key={e} value={e}>{e}</SelectItem>)}</SelectContent>
          </Select>
        </Field>
        <Field label={`${t.years} *`} id="min_years_experience" icon={<Clock />}><Input id="min_years_experience" name="min_years_experience" type="number" min={0} max={40} step={0.5} defaultValue={2} className={field} required /></Field>
      </div>
      <Field label={t.majors} id="education_majors" icon={<BookOpen />}><Input id="education_majors" name="education_majors" className={field} maxLength={600} placeholder="Teknik Informatika, Sistem Informasi" /></Field>
      <Field label={t.titles} id="relevant_titles" icon={<Users />}><Input id="relevant_titles" name="relevant_titles" className={field} maxLength={600} placeholder="QA Engineer, Software Tester" /></Field>
      <Field label={t.certs} id="certification_keywords" icon={<Award />}><Input id="certification_keywords" name="certification_keywords" className={field} maxLength={600} placeholder="ISTQB" /></Field>
    </>
  );
}

export const Card = ({ className = "", children }: { className?: string; children: React.ReactNode }) => (
  <div className={`rounded-[1.375rem] bg-white px-6 py-8 shadow-[0_24px_60px_-28px_rgb(20_70_150/0.35)] sm:px-10 ${className}`}>{children}</div>
);
export const Section = ({ n, title, hint }: { n: number; title: string; hint?: string }) => (
  <div className="pt-2">
    <h2 className="flex items-center gap-2 text-sm font-semibold tracking-wide text-[#0d1b3e] uppercase">
      <span className="flex size-5 items-center justify-center rounded-full bg-[#0a80f3] text-[11px] text-white">{n}</span>{title}
    </h2>
    {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
  </div>
);
export const Field = ({ label, id, icon, hint, children }: { label: string; id: string; icon?: React.ReactNode; hint?: string; children: React.ReactNode }) => (
  <div className="flex flex-col gap-2">
    <Label htmlFor={id} className="text-base font-semibold text-[#0d1b3e]">{label}</Label>
    <div className="relative">
      {icon && <span aria-hidden className="pointer-events-none absolute inset-y-0 left-0 z-10 flex w-12 items-center justify-center text-[#8a94a6] [&_svg]:size-5">{icon}</span>}
      {children}
    </div>
    {hint && <span className="text-sm text-[#5b6b84]">{hint}</span>}
  </div>
);
