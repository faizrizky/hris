"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowRight, Award, Briefcase, Check, ChevronDown, Clock, GraduationCap, Globe, Loader2, Mail, MapPin, Phone, Sparkles, Upload, User, Users, X, BookOpen } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { browserLang, type Lang } from "@/lib/i18n";
import { EDUCATION, LimitError, getConfig, status, submit, T, type Config, type Result } from "@/lib/resume";

const MARK = "/assets/sentra_ats/images/sigi-mark.png";
const COLOR = { ok: "#3bb273", mid: "#f0a030", bad: "#e5484d" } as const;
const PILL = { ok: "bg-emerald-50 text-emerald-700", mid: "bg-amber-50 text-amber-700", bad: "bg-red-50 text-red-600" } as const;
const field = "h-12 rounded-[0.625rem] border-[1.5px] border-[#d8dde5] bg-white pl-[3.25rem] text-base placeholder:text-[#6b778c] md:text-base";
type View = { name: "form" } | { name: "wait"; text: string } | { name: "result"; result: Result } | { name: "message"; text: string; reason?: string };

// Dev only (`npm run dev`, ?demo=1): shows the result without the backend. Stripped from the production build.
const DEMO: Result = {
  total: 77, passed: false, pass_score: 80, title: "QA Engineer",
  metrics: [
    { metric: "Pendidikan", score: 100, status: "ok", note: "Jenjang pendidikan D4/S1 memenuhi syarat minimal D4/S1" },
    { metric: "Keahlian", score: 67, status: "ok", note: "Cocok 3 dari 4 keahlian wajib" },
    { metric: "Pengalaman", score: 100, status: "ok", note: "Pengalaman 3.2 tahun memenuhi syarat minimal 2.0 tahun" },
    { metric: "Sertifikasi", score: 0, status: "bad", note: "Kurang: ISTQB" },
  ],
  missing_skills: ["SQL", "Selenium", "API Testing"],
};

export default function CheckResume() {
  const [lang, setLang] = useState<Lang>("id");
  const [cfg, setCfg] = useState<Config | null>(null);
  const [jobParam, setJobParam] = useState("");
  const [view, setView] = useState<View>({ name: "form" });
  const [agree, setAgree] = useState(false);
  const [edu, setEdu] = useState("D4/S1");
  const [error, setError] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const t = T[lang];
  const demo = process.env.NODE_ENV === "development" && typeof location !== "undefined" && location.search.includes("demo=1");

  useEffect(() => {
    const q = new URLSearchParams(location.search);
    const l = q.get("lang");
    const job = q.get("job") || "";
    const initial: Lang = l === "id" || l === "en" ? l : browserLang();
    setLang(initial);
    setJobParam(job);
    document.title = `${T[initial].title} | Sigi`;
    if (process.env.NODE_ENV === "development" && q.get("demo")) {
      setCfg({ job: null, jobs: [], max_mb: 5 });
      if (q.get("demo") === "2") setView({ name: "result", result: DEMO });
      return;
    }
    getConfig(job, initial).then(setCfg).catch(() => setCfg({ job: null, jobs: [], max_mb: 5 }));
    return () => clearTimeout(timer.current);
  }, []);

  function switchLang(next: Lang) {
    const q = new URLSearchParams(location.search);
    q.set("lang", next);
    location.search = q.toString();
  }

  const key = `cvcheck:${jobParam || "custom"}`;

  function poll(token: string) {
    status(token, lang)
      .then((s) => {
        if (s.state === "waiting") {
          setView({ name: "wait", text: s.ahead ? t.waiting.replace("{0}", String(s.ahead)) : t.reading });
          timer.current = setTimeout(() => poll(token), 2500);
        } else if (s.state === "done") setView({ name: "result", result: s.result });
        else setView({ name: "message", text: s.message, reason: s.reason });
      })
      .catch(() => (timer.current = setTimeout(() => poll(token), 4000)));
  }

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    data.set("consent", "1");
    data.set("min_education", edu);
    data.set("lang", lang);
    data.set("job", jobParam);
    data.set("retry_token", localStorage.getItem(key) || "");
    const file = data.get("cv");
    if (!(file instanceof File) || !file.name.toLowerCase().endsWith(".pdf")) return setError(t.pdfOnly);
    setError("");
    setView({ name: "wait", text: t.sending });
    if (demo) return void setTimeout(() => setView({ name: "result", result: DEMO }), 600);
    submit(data)
      .then((out) => {
        if (!out.ok || !out.token) throw new Error(out.message);
        localStorage.setItem(key, out.token);
        poll(out.token);
      })
      .catch((err: Error) => {
        setError(err instanceof LimitError ? t.limit : err.message || t.error);
        setView({ name: "form" });
      });
  }

  const job = cfg?.job;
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
      <div className="mx-auto max-w-5xl px-4 py-8 sm:px-10">
        <div>
          {view.name !== "result" && (
            <div className="mb-7 text-center">
              <h1 className="text-[1.75rem] leading-tight font-bold tracking-tight text-[#051c3b] sm:text-[2rem]">{t.title}</h1>
              <p className="mt-2 text-base text-balance text-[#5b6b84]">{t.subtitle}</p>
            </div>
          )}

        {view.name === "wait" && (
          <Card className="flex flex-col items-center gap-3 py-16">
            <Loader2 className="size-8 animate-spin text-[#0a80f3]" />
            <p className="text-muted-foreground">{view.text}</p>
          </Card>
        )}

        {view.name === "message" && (
          <Card className="py-12 text-center">
            <p>{view.text}</p>
            {view.reason && <p className="mt-2 text-sm text-muted-foreground">{view.reason}</p>}
            <Button variant="outline" className="mt-5" onClick={() => setView({ name: "form" })}>{t.retry}</Button>
          </Card>
        )}

        {view.name === "result" && <ResultView r={view.result} t={t} onAgain={() => { setView({ name: "form" }); scrollTo(0, 0); }} />}

        {view.name === "form" && cfg?.unavailable && (
          <Card className="mx-auto max-w-3xl py-12 text-center">
            <p>{t.unavailable}</p>
            <Button variant="outline" className="mt-5" asChild><a href={`?lang=${lang}`}>{t.seeJobs}</a></Button>
          </Card>
        )}

        {view.name === "form" && cfg && !cfg.unavailable && (
          <Card className="mx-auto max-w-3xl">
            <p className="mb-6 rounded-lg bg-primary/10 px-3 py-2 text-sm text-primary">{job ? t.introJob : t.intro}</p>
            {job && (
              <div className="mb-6 space-y-4">
                <h2 className="font-semibold">{job.title}{job.department ? ` · ${job.department}` : ""}</h2>
                {job.description && <p className="text-sm whitespace-pre-line text-muted-foreground">{job.description}</p>}
                <dl className="grid gap-2 text-sm sm:grid-cols-[200px_1fr]">
                  {job.criteria.map(([label, items]) => (
                    <div key={label} className="contents">
                      <dt className="text-muted-foreground">{label}</dt>
                      <dd className="flex flex-wrap gap-1.5">{items.map((i) => <Chip key={i}>{i}</Chip>)}</dd>
                    </div>
                  ))}
                </dl>
                {cfg.guidance && cfg.guidance.length > 0 && (
                  <div className="rounded-lg border bg-muted/40 p-3 text-sm text-[#5b6b84]">
                    <b className="text-[#0d1b3e]">{t.tips}</b>
                    <ul className="mt-1 list-disc pl-5">{cfg.guidance.map((g) => <li key={g}>{g}</li>)}</ul>
                  </div>
                )}
              </div>
            )}
            <form onSubmit={onSubmit} className="flex flex-col gap-5">
              {!job && (
                <>
                  <Section n={1} title={t.job} />
                  <Field label={`${t.position} *`} id="job_title" icon={<Briefcase />}><Input id="job_title" name="job_title" className={field} maxLength={80} placeholder="QA Engineer" required /></Field>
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
              )}
              <Section n={job ? 1 : 3} title={t.you} />
              <input type="text" name="website" tabIndex={-1} autoComplete="off" aria-hidden className="absolute -left-[9999px] h-0 w-0 opacity-0" />
              <Field label={`${t.name} *`} id="full_name" icon={<User />}><Input id="full_name" name="full_name" className={field} maxLength={60} autoComplete="name" required /></Field>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label={`${t.email} *`} id="email" icon={<Mail />}><Input id="email" name="email" type="email" className={field} maxLength={120} autoComplete="email" required /></Field>
                <Field label={`${t.phone} *`} id="phone" icon={<Phone />}><Input id="phone" name="phone" type="tel" className={field} maxLength={20} placeholder="081234567890" autoComplete="tel" required /></Field>
              </div>
              <Field label={`${t.city} *`} id="city" icon={<MapPin />}><Input id="city" name="city" className={field} maxLength={60} autoComplete="address-level2" required /></Field>
              <Field label={`${t.cv.replace("{0}", String(job?.max_mb ?? cfg.max_mb))} *`} id="cv" icon={<Upload />}><Input id="cv" name="cv" type="file" accept=".pdf" className={`${field} cursor-pointer py-2.5 file:mr-3 file:rounded-md file:bg-[#e8f2fe] file:px-2.5 file:text-sm file:font-medium file:text-primary`} required /></Field>
              <p className="rounded-lg border bg-muted/40 p-3 text-xs leading-relaxed text-muted-foreground">{t.consent}</p>
              <div className="flex items-start gap-2.5">
                <Checkbox id="consent" checked={agree} onCheckedChange={(v) => setAgree(v === true)} className="mt-0.5" />
                <Label htmlFor="consent" className="text-sm leading-snug font-normal">{t.agree}</Label>
              </div>
              {error && <p role="alert" className="rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</p>}
              <Button type="submit" disabled={!agree} className="h-12 w-full gap-2.5 rounded-xl bg-[#0a80f3] text-[1.05rem] font-semibold hover:bg-[#0a74dc]">{t.send}<ArrowRight className="size-5" /></Button>
            </form>
            {!job && cfg.jobs.length > 0 && (
              <p className="mt-6 border-t pt-4 text-sm text-muted-foreground">
                {t.openJobs}{" "}
                {cfg.jobs.map((j, i) => (
                  <span key={j.name}>{i > 0 && " · "}<a className="text-[#0a80f3] hover:underline" href={`?job=${encodeURIComponent(j.name)}&lang=${lang}`}>{j.job_title}</a></span>
                ))}
              </p>
            )}
          </Card>
        )}
        </div>
      </div>
    </main>
  );
}

// The scorer names its criteria "Relevansi Pendidikan" / "Education relevance"; the page only needs the subject.
const label = (name: string) => name.replace(/^(Relevansi|Relevance of)\s+/i, "").replace(/\s+relevance$/i, "");

function ResultView({ r, t, onAgain }: { r: Result; t: (typeof T)["id"] | (typeof T)["en"]; onAgain: () => void }) {
  const [sel, setSel] = useState(Math.max(0, r.metrics.findIndex((x) => x.status !== "ok")));
  const total = Math.max(0, Math.min(100, r.total));
  const tone = r.passed ? COLOR.ok : total >= 50 ? COLOR.mid : COLOR.bad;
  const m = r.metrics[sel] ?? r.metrics[0];
  const todo = r.metrics.filter((x) => x.status !== "ok").length;
  const isSkills = m && r.missing_skills.length > 0 && /skill|keahlian/i.test(m.metric);
  return (
    <div className="grid items-start gap-4 md:grid-cols-[250px_minmax(0,1fr)]">
      <aside className="rounded-2xl border border-slate-200 bg-white p-4 shadow-[0_2px_10px_rgba(60,50,120,0.06)]">
        <h2 className="text-center text-lg font-medium text-[#0d1b3e]">{t.total}</h2>
        <svg viewBox="0 0 120 66" className="mx-auto mt-3 w-40">
          <path d="M10 60 A50 50 0 0 1 110 60" fill="none" stroke="#e6e8ef" strokeWidth="11" strokeLinecap="round" pathLength="100" />
          <path d="M10 60 A50 50 0 0 1 110 60" fill="none" stroke={tone} strokeWidth="11" strokeLinecap="round" pathLength="100" strokeDasharray={`${total} 100`} />
        </svg>
        <p className="text-center text-xl font-medium" style={{ color: tone }}>{total}/100</p>
        <p className="text-center text-xs text-slate-500">{r.pass_score != null ? t.passmark.replace("{0}", String(r.pass_score)) : t.of}</p>
        <p className={`mt-3 rounded-lg px-3 py-2 text-center text-xs leading-snug ${r.passed ? "bg-emerald-50 text-emerald-800" : "bg-amber-50 text-amber-800"}`}>{r.passed ? t.pass : t.fail}</p>
        <hr className="my-4" />
        <ul className="space-y-1">
          {r.metrics.map((x, i) => (
            <li key={x.metric}>
              <button type="button" onClick={() => setSel(i)} className={`flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-xs ${i === sel ? "bg-[#e8f2fe]" : "hover:bg-slate-50"}`}>
                {x.status === "ok" ? <Check className="size-3.5 shrink-0" style={{ color: COLOR.ok }} /> : <X className="size-3.5 shrink-0" style={{ color: COLOR[x.status] }} />}
                <span className="min-w-0 flex-1 truncate font-medium text-slate-700">{label(x.metric)}</span>
                <span className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${PILL[x.status]}`}>{x.score}%</span>
              </button>
            </li>
          ))}
        </ul>
        <Button variant="outline" onClick={onAgain} className="mt-4 h-9 w-full rounded-lg text-xs">{t.retry}</Button>
      </aside>
      <section className="rounded-2xl bg-[#e3eefc] p-4 sm:p-5">
        <div className="mb-4 flex items-center justify-between gap-3">
          <h2 className="flex min-w-0 items-center gap-2.5 text-lg font-semibold tracking-wide text-[#0d1b3e] uppercase">
            <span className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-[#0a80f3] text-xs text-white">{(r.title || "CV").charAt(0).toUpperCase()}</span>
            <span className="truncate">{r.title}</span>
          </h2>
          <span className="shrink-0 rounded-full bg-white px-3.5 py-1.5 text-[11px] font-semibold tracking-wide text-slate-700 uppercase shadow-sm">{todo} {t.todo}</span>
        </div>
        {m && (
          <div className="rounded-xl bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold tracking-wide text-slate-700 uppercase">{label(m.metric)}</h3>
              <ChevronDown className="size-4 text-slate-400" />
            </div>
            <p className="mt-3 text-sm text-slate-600">{m.note}</p>
            <div className="mt-8 mb-4 px-1">
              <div className="relative">
                <MapPin className="absolute -top-7 size-6 -translate-x-1/2" style={{ left: `${Math.max(3, Math.min(97, m.score))}%`, color: COLOR[m.status] }} aria-hidden />
                <div className="h-2.5 overflow-hidden rounded-full bg-slate-200"><div className="h-full rounded-full" style={{ width: `${Math.max(m.score, 2)}%`, background: COLOR[m.status] }} /></div>
              </div>
              <div className="mt-1.5 flex justify-between text-[11px] text-slate-400"><span>0</span><span className={`rounded px-1.5 font-semibold ${PILL[m.status]}`}>{m.score}/100</span><span>100</span></div>
            </div>
            {isSkills && (
              <div className="border-t pt-4">
                <h4 className="mb-2 text-xs font-semibold text-slate-600">{t.missing}</h4>
                <div className="flex flex-wrap gap-1.5">{r.missing_skills.map((s) => <Chip key={s}>{s}</Chip>)}</div>
              </div>
            )}
          </div>
        )}
        {!isSkills && r.missing_skills.length > 0 && (
          <div className="mt-3 rounded-xl bg-white p-5 shadow-sm">
            <h4 className="mb-2 text-xs font-semibold tracking-wide text-slate-600 uppercase">{t.missing}</h4>
            <div className="flex flex-wrap gap-1.5">{r.missing_skills.map((s) => <Chip key={s}>{s}</Chip>)}</div>
          </div>
        )}
      </section>
    </div>
  );
}

const Card = ({ className = "", children }: { className?: string; children: React.ReactNode }) => (
  <div className={`rounded-[1.375rem] bg-white px-6 py-8 shadow-[0_24px_60px_-28px_rgb(20_70_150/0.35)] sm:px-10 ${className}`}>{children}</div>
);
const Chip = ({ children }: { children: React.ReactNode }) => <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700">{children}</span>;
const Section = ({ n, title, hint }: { n: number; title: string; hint?: string }) => (
  <div className="pt-2">
    <h2 className="flex items-center gap-2 text-sm font-semibold tracking-wide text-[#0d1b3e] uppercase">
      <span className="flex size-5 items-center justify-center rounded-full bg-[#0a80f3] text-[11px] text-white">{n}</span>{title}
    </h2>
    {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
  </div>
);
const Field = ({ label, id, icon, hint, children }: { label: string; id: string; icon?: React.ReactNode; hint?: string; children: React.ReactNode }) => (
  <div className="flex flex-col gap-2">
    <Label htmlFor={id} className="text-base font-semibold text-[#0d1b3e]">{label}</Label>
    <div className="relative">
      {icon && <span aria-hidden className="pointer-events-none absolute inset-y-0 left-0 z-10 flex w-12 items-center justify-center text-[#8a94a6] [&_svg]:size-5">{icon}</span>}
      {children}
    </div>
    {hint && <span className="text-sm text-[#5b6b84]">{hint}</span>}
  </div>
);
