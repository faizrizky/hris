"use client";

import { useEffect, useState, type FormEvent } from "react";
import { ArrowRight, Building2, Check, ClipboardList, Loader2 } from "lucide-react";

import { Card, Field, JobFields, Section, Shell, field } from "@/components/page-parts";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { browserLang, type Lang } from "@/lib/i18n";
import { JOB, getOptions, save, type Options } from "@/lib/job";
import { T } from "@/lib/resume";

export default function JobForm() {
  const [lang, setLang] = useState<Lang>("id");
  const [opts, setOpts] = useState<Options | null>(null);
  const [problem, setProblem] = useState("");
  const [edu, setEdu] = useState("D4/S1");
  const [template, setTemplate] = useState("");
  const [company, setCompany] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState<{ name: string; title: string } | null>(null);
  const t = JOB[lang];

  useEffect(() => {
    const l = new URLSearchParams(location.search).get("lang");
    const initial: Lang = l === "id" || l === "en" ? l : browserLang();
    setLang(initial);
    document.title = `${JOB[initial].title} | Sigi`;
    const ready = (o: Options) => {
      setOpts(o);
      setTemplate(o.templates[0] ?? "");
      setCompany(o.company);
    };
    // Dev only (`npm run dev`, ?demo=1): draws the form without the backend. Stripped from the production build.
    if (process.env.NODE_ENV === "development" && location.search.includes("demo=1"))
      return ready({ templates: ["Template Umum", "Template Desainer Produk"], companies: ["PT Contoh", "PT Contoh Dua"], company: "PT Contoh", designations: ["QA Engineer"], csrf_token: "" });
    getOptions(initial).then(ready).catch((e: Error) => setProblem(e.message === "403" ? JOB[initial].denied : JOB[initial].failed));
  }, []);

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!opts || busy) return;
    const data = new FormData(e.currentTarget);
    data.set("min_education", edu);
    data.set("screening_template", template);
    data.set("company", company);
    data.set("lang", lang);
    setError("");
    setBusy(true);
    save(data, opts.csrf_token)
      .then((out) => {
        if (!out.ok || !out.name) throw new Error(out.message);
        setDone({ name: out.name, title: out.title ?? "" });
        scrollTo(0, 0);
      })
      .catch((err: Error) => setError(err.message || t.error))
      .finally(() => setBusy(false));
  }

  const notice = problem || (opts && !opts.templates.length ? t.noTemplate : "");
  return (
    <Shell lang={lang}>
      <div className="mx-auto max-w-5xl px-4 py-8 sm:px-10">
        <div className="mb-7 text-center">
          <h1 className="text-[1.75rem] leading-tight font-bold tracking-tight text-[#051c3b] sm:text-[2rem]">{t.title}</h1>
          <p className="mt-2 text-base text-balance text-[#5b6b84]">{t.subtitle}</p>
        </div>
        {done ? (
          <Card className="mx-auto max-w-3xl py-12 text-center">
            <span className="mx-auto flex size-12 items-center justify-center rounded-full bg-emerald-50 text-emerald-700"><Check className="size-6" /></span>
            <h2 className="mt-4 text-xl font-semibold text-[#0d1b3e]">{t.saved}</h2>
            <p className="mt-2 text-[#5b6b84]">{t.savedHint.replace("{0}", () => done.title)}</p>
            <div className="mt-6 flex flex-wrap justify-center gap-3">
              <Button asChild className="h-11 rounded-xl bg-[#0a6fd6] px-5 text-base font-semibold hover:bg-[#085fb8]"><a href={`/desk/job-opening/${encodeURIComponent(done.name)}`}>{t.open}</a></Button>
              <Button variant="outline" className="h-11 rounded-xl px-5 text-base" onClick={() => setDone(null)}>{t.another}</Button>
            </div>
          </Card>
        ) : notice ? (
          <Card className="mx-auto max-w-3xl py-12 text-center"><p role="alert">{notice}</p></Card>
        ) : !opts ? (
          <Card className="mx-auto flex max-w-3xl justify-center py-16"><Loader2 className="size-8 animate-spin text-[#0a80f3]" /></Card>
        ) : (
          <Card className="mx-auto max-w-3xl">
            <form onSubmit={onSubmit} className="flex flex-col gap-5">
              <JobFields t={{ ...T[lang], position: t.position, criteria: t.criteria, criteriaHint: t.criteriaHint }} edu={edu} setEdu={setEdu} titles={opts.designations} />
              <Section n={3} title={t.screening} />
              <div className={`grid gap-4 ${opts.companies.length > 1 ? "sm:grid-cols-2" : ""}`}>
                <Pick id="screening_template" label={t.template} icon={<ClipboardList />} value={template} onChange={setTemplate} items={opts.templates} />
                {opts.companies.length > 1 && <Pick id="company" label={t.company} icon={<Building2 />} value={company} onChange={setCompany} items={opts.companies} />}
              </div>
              {error && <p role="alert" className="rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</p>}
              <Button type="submit" disabled={busy} className="h-12 w-full gap-2.5 rounded-xl bg-[#0a80f3] text-[1.05rem] font-semibold hover:bg-[#0a74dc]">{busy ? t.saving : t.save}<ArrowRight className="size-5" /></Button>
            </form>
          </Card>
        )}
      </div>
    </Shell>
  );
}

const Pick = ({ id, label, icon, value, onChange, items }: { id: string; label: string; icon: React.ReactNode; value: string; onChange: (v: string) => void; items: string[] }) => (
  <Field label={`${label} *`} id={id} icon={icon}>
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger id={id} className={`${field} justify-between`}><SelectValue /></SelectTrigger>
      <SelectContent>{items.map((x) => <SelectItem key={x} value={x}>{x}</SelectItem>)}</SelectContent>
    </Select>
  </Field>
);
