"use client";

import { useEffect, useState, type FormEvent } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Building2,
  ChartNoAxesColumnIncreasing,
  ChevronDown,
  Eye,
  EyeOff,
  Globe,
  KeyRound,
  Loader2,
  Lock,
  Mail,
  ShieldCheck,
  Zap,
} from "lucide-react";

import "./login.css";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  ApiError,
  chooseSite,
  findCompany,
  login,
  otherHost,
  redirectTarget,
  resetPassword,
  verifyOtp,
  type LoginResult,
  type Tenant,
} from "@/lib/frappe";
import { browserLang, TEXT, type Lang, type Text } from "@/lib/i18n";

const ASSETS = "/assets/sentra_ats";
const MARK = `${ASSETS}/images/sigi-mark.png`;
const STORE = "sigi-login";
const LANG_STORE = "sigi-login-lang";
const INPUT = "lp-input h-12 rounded-[0.625rem] border-[1.5px] border-[#d8dde5] bg-white pl-[3.25rem] text-base md:text-base placeholder:text-[#6b778c]";

type Step = "company" | "login" | "otp" | "forgot";
type Saved = { tenant: Tenant; email: string };

// Storage can throw in private windows; the page must still work without it.
function load<T>(key: string): T | null {
  try {
    return JSON.parse(localStorage.getItem(key) || "null") as T | null;
  } catch {
    return null;
  }
}
function save(key: string, value: unknown) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch {}
}

type Key = keyof Text;

function errorKey(err: unknown, fallback: Key): Key {
  if (err instanceof ApiError) return err.status === 429 ? "errTooMany" : fallback;
  return "errNetwork";
}

export default function LoginPage() {
  const [lang, setLang] = useState<Lang>("id");
  const t = TEXT[lang];
  const [step, setStep] = useState<Step>("company");
  const [tenant, setTenant] = useState<Tenant | null>(null);
  const [kode, setKode] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [remember, setRemember] = useState(true);
  const [otp, setOtp] = useState("");
  const [tmpId, setTmpId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Key | "">("");
  const [notice, setNotice] = useState<Key | "">("");

  function selectCompany(found: Tenant) {
    const host = otherHost(found);
    if (host) {
      // This company has its own domain: continue there so its session cookie lands on the right host.
      location.href = `${host}/login?kode=${encodeURIComponent(found.kode)}${location.search.replace(/^\?/, "&")}`;
      return;
    }
    chooseSite(found.site);
    setTenant(found);
    setKode(found.kode);
    setStep("login");
  }

  async function lookUp(code: string) {
    setBusy(true);
    setError("");
    try {
      selectCompany(await findCompany(code.trim().toUpperCase()));
    } catch (err) {
      setError(errorKey(err, "errCompany"));
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    const storedLang = load<Lang>(LANG_STORE);
    const initialLang = storedLang === "id" || storedLang === "en" ? storedLang : browserLang();
    setLang(initialLang);
    document.documentElement.lang = initialLang;

    const params = new URLSearchParams(location.search);
    const fromLink = params.get("kode");
    const saved = load<Saved>(STORE);
    if (saved?.email) setEmail(saved.email);
    if (fromLink) {
      setKode(fromLink);
      void lookUp(fromLink);
    } else if (saved?.tenant?.site) {
      selectCompany(saved.tenant);
    }
    // Runs once on load.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function switchLang() {
    const next: Lang = lang === "id" ? "en" : "id";
    setLang(next);
    save(LANG_STORE, next);
    document.documentElement.lang = next;
  }

  function finish(res: LoginResult) {
    save(STORE, remember && tenant ? { tenant, email } : null);
    location.href = redirectTarget(res.home_page);
  }

  async function onCompany(e: FormEvent) {
    e.preventDefault();
    if (kode.trim()) await lookUp(kode);
  }

  async function onLogin(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await login(email.trim(), password);
      if (res.verification && res.tmp_id) {
        setTmpId(res.tmp_id);
        setStep("otp");
      } else {
        finish(res);
        return;
      }
    } catch (err) {
      setError(errorKey(err, "errLogin"));
    }
    setBusy(false);
  }

  async function onOtp(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      finish(await verifyOtp(otp.trim(), tmpId));
      return;
    } catch (err) {
      setError(errorKey(err, "errOtp"));
    }
    setBusy(false);
  }

  async function onForgot(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await resetPassword(email.trim());
      setNotice("resetSent");
    } catch (err) {
      // An unknown email gets the same answer, so the form does not reveal which accounts exist.
      if (err instanceof ApiError && err.status !== 429) setNotice("resetSent");
      else setError(errorKey(err, "errNetwork"));
    }
    setBusy(false);
  }

  function goTo(next: Step) {
    setError("");
    setNotice("");
    setStep(next);
  }

  function changeCompany() {
    save(STORE, null);
    setTenant(null);
    setPassword("");
    goTo("company");
  }

  const hint = step === "company" ? t.companyHint : step === "otp" ? t.otpHint : step === "forgot" ? t.resetHint : t.signInHint;

  return (
    <main className="lp relative isolate flex min-h-svh flex-col overflow-hidden text-foreground">
      {/* Background measured from the 1600x900 mockup (see login.css): pale arc, light wedge, right rings, the
          two-tone blue curve and the office photo fading in from the bottom left. */}
      <div aria-hidden className="pointer-events-none absolute inset-0 -z-10">
        <div className="lp-beam" />
        <div className="lp-arc-outer" />
        <div className="lp-arc" />
        <div className="lp-ring-fill" />
        <div className="lp-ring-line" />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={`${ASSETS}/login/building.jpg`} alt="" className="lp-photo" />
        <div className="lp-blob-light" />
        <div className="lp-blob-outer" />
        <div className="lp-blob-inner" />
      </div>

      <header className="flex items-center justify-between px-5 pt-5 sm:px-10 sm:pt-8">
        <Brand className="lp-logo gap-2.5 [&_img]:h-10 [&_span]:text-[1.75rem] sm:[&_img]:h-12 sm:[&_span]:text-[2.1rem]" />
        <button
          type="button"
          onClick={switchLang}
          aria-label={lang === "id" ? "ID, switch to English" : "EN, ganti ke Bahasa Indonesia"}
          className="lp-lang flex items-center gap-1.5 rounded-lg px-2 py-1 text-sm font-semibold hover:bg-white/60 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
        >
          <Globe className="size-5" />
          {lang.toUpperCase()}
          <ChevronDown className="size-4" />
        </button>
      </header>

      <section className="lp-copy hidden">
        <h1>
          {t.tagline1}
          <br />
          <span className="text-primary">{t.tagline2}</span>
        </h1>
        <p className="lp-subtitle">{t.subtitle}</p>
        <ul className="lp-features">
          {[
            { icon: <Zap className="fill-primary text-primary" strokeWidth={1.5} />, label: t.feature1 },
            { icon: <ShieldCheck className="fill-primary text-white" strokeWidth={2} />, label: t.feature2 },
            { icon: <ChartNoAxesColumnIncreasing className="text-primary" strokeWidth={3.5} />, label: t.feature3 },
          ].map(({ icon, label }, i) => (
            <li key={label}>
              {i > 0 && <span aria-hidden className="lp-divider" />}
              <div className="lp-feature">
                <span className="lp-tile">{icon}</span>
                <span className="lp-feature-label">{label}</span>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <div className="flex flex-1 items-center justify-center px-4 py-8 sm:px-10">
        <section className="lp-card w-full max-w-[28rem] rounded-[1.375rem] bg-white px-6 py-8 shadow-[0_24px_60px_-28px_rgb(20_70_150/0.35)] sm:px-10">
          <div className="text-center">
            <Brand className="lp-card-logo justify-center gap-3 [&_img]:h-14 [&_span]:text-[2.4rem]" />
            <h1 className="lp-welcome mt-5 text-[1.75rem] leading-tight font-bold tracking-tight">{t.welcome}</h1>
            <p className="lp-hint mt-2 text-base text-balance text-[#5b6b84]">
              {tenant && step !== "company" ? (
                <>
                  {t.signInTo} <span className="font-semibold text-[#1f2d45]">{tenant.nama_company}</span>
                  {" · "}
                  <button type="button" onClick={changeCompany} className="font-medium text-primary hover:underline">
                    {t.change}
                  </button>
                </>
              ) : (
                hint
              )}
            </p>
          </div>

          {error && (
            <p role="alert" className="lp-msg mt-5 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">
              {t[error]}
            </p>
          )}
          {notice && (
            <p role="status" className="lp-msg mt-5 rounded-lg bg-primary/10 px-3 py-2 text-sm text-primary">
              {t[notice]}
            </p>
          )}

          {step === "company" && (
            <form onSubmit={onCompany} className="lp-form mt-7 flex flex-col gap-5">
              <Field id="kode" label={t.companyCode} icon={<Building2 />}>
                <Input
                  id="kode"
                  value={kode}
                  onChange={(e) => setKode(e.target.value.toUpperCase())}
                  placeholder={t.companyPlaceholder}
                  autoComplete="organization"
                  autoCapitalize="characters"
                  autoFocus
                  required
                  maxLength={40}
                  className={`${INPUT} uppercase placeholder:normal-case`}
                />
              </Field>
              <Submit busy={busy}>{t.next}</Submit>
            </form>
          )}

          {step === "login" && (
            <form onSubmit={onLogin} className="lp-form mt-7 flex flex-col gap-5">
              <Field id="email" label={t.email} icon={<Mail />}>
                <Input
                  id="email"
                  type="text"
                  inputMode="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@company.com"
                  autoComplete="username"
                  autoFocus={!email}
                  required
                  className={INPUT}
                />
              </Field>
              <Field id="password" label={t.password} icon={<Lock />}>
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t.passwordPlaceholder}
                  autoComplete="current-password"
                  autoFocus={!!email}
                  required
                  className={`${INPUT} lp-input-eye pr-12`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? t.hidePassword : t.showPassword}
                  className="lp-eye absolute inset-y-0 right-0 flex w-12 items-center justify-center text-[#7d889b] hover:text-foreground"
                >
                  {showPassword ? <EyeOff /> : <Eye />}
                </button>
              </Field>
              <div className="lp-row flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <Checkbox id="remember" className="lp-check size-5 rounded-[0.3rem]" checked={remember} onCheckedChange={(v) => setRemember(v === true)} />
                  <Label htmlFor="remember" className="lp-remember text-[0.95rem] font-medium text-[#1f2d45]">
                    {t.remember}
                  </Label>
                </div>
                <button type="button" onClick={() => goTo("forgot")} className="lp-forgot text-sm font-medium text-primary hover:underline">
                  {t.forgot}
                </button>
              </div>
              <Submit busy={busy}>{t.signIn}</Submit>
            </form>
          )}

          {step === "otp" && (
            <form onSubmit={onOtp} className="lp-form mt-7 flex flex-col gap-5">
              <Field id="otp" label={t.otp} icon={<KeyRound />}>
                <Input
                  id="otp"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  autoFocus
                  required
                  className={`${INPUT} tracking-widest`}
                />
              </Field>
              <Submit busy={busy}>{t.verify}</Submit>
              <Back onClick={() => goTo("login")}>{t.back}</Back>
            </form>
          )}

          {step === "forgot" && (
            <form onSubmit={onForgot} className="lp-form mt-7 flex flex-col gap-5">
              <Field id="reset-email" label={t.email} icon={<Mail />}>
                <Input
                  id="reset-email"
                  type="text"
                  inputMode="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@company.com"
                  autoComplete="username"
                  autoFocus
                  required
                  className={INPUT}
                />
              </Field>
              <Submit busy={busy}>{t.sendReset}</Submit>
              <Back onClick={() => goTo("login")}>{t.back}</Back>
            </form>
          )}

          <p className="lp-footer mt-7 text-center text-[0.95rem] text-[#3c485d]">
            {t.noAccount} <span className="ml-1 font-medium text-primary underline underline-offset-[3px]">{t.contactAdmin}</span>
          </p>
        </section>
      </div>
    </main>
  );
}

/** Sigi logo: the S mark plus the name set in the rounded geometric brand font. */
function Brand({ className }: { className: string }) {
  return (
    <div className={`flex items-center ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={MARK} alt="" className="w-auto" />
      <span className="font-brand leading-none font-extrabold tracking-[-0.005em] text-[#13234a]">Sigi</span>
    </div>
  );
}

function Field({ id, label, icon, children }: { id: string; label: string; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="lp-field flex flex-col gap-2">
      <Label htmlFor={id} className="lp-label text-base font-semibold text-[#0d1b3e]">
        {label}
      </Label>
      <div className="relative">
        <span aria-hidden className="lp-icon pointer-events-none absolute inset-y-0 left-0 flex w-12 items-center justify-center text-[#8a94a6] [&_svg]:size-5">
          {icon}
        </span>
        {children}
      </div>
    </div>
  );
}

function Submit({ busy, children }: { busy: boolean; children: React.ReactNode }) {
  return (
    <Button type="submit" disabled={busy} className="lp-submit h-12 w-full gap-2.5 rounded-xl bg-[#0a80f3] text-[1.05rem] font-semibold hover:bg-[#0a74dc]">
      {busy ? <Loader2 className="size-5 animate-spin" /> : children}
      {!busy && <ArrowRight className="size-5" />}
    </Button>
  );
}

function Back({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
  return (
    <Button type="button" variant="ghost" onClick={onClick} className="lp-back w-full">
      <ArrowLeft className="size-4" />
      {children}
    </Button>
  );
}
