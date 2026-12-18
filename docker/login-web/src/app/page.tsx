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
const LOGO = `${ASSETS}/images/sigi-logo.png`;
const STORE = "sigi-login";
const LANG_STORE = "sigi-login-lang";
const INPUT = "h-[clamp(2.9rem,3.1vw,3.25rem)] rounded-[0.7rem] border-[#d6dce6] text-[clamp(0.95rem,1.05vw,1.08rem)] md:text-[clamp(0.95rem,1.05vw,1.08rem)] placeholder:text-[#7d889b]";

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
    <main className="relative isolate flex min-h-svh flex-col overflow-hidden bg-[linear-gradient(135deg,#f4f8fe_0%,#e9f2fd_55%,#dfecfc_100%)] text-foreground">
      {/* Background as in the mockup: pale arc behind the logo, light beam, white rings and a blue curve bottom right,
          with the office photo fading up from the bottom left. Sizes follow the viewport width like the 1600px design. */}
      <div aria-hidden className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute top-[-52.6vw] left-[-11.4vw] size-[64vw] rounded-full bg-[linear-gradient(180deg,#e2eefc_40%,#c9dffa_100%)]" />
        <div className="absolute top-[-15vh] left-[38vw] h-[150vh] w-[26vw] rotate-[28deg] bg-white/55 blur-3xl" />
        <div className="absolute top-[22vw] right-[-14vw] size-[42vw] rounded-full border-[1.6vw] border-white/60" />
        <div className="absolute top-[33vw] right-[-8vw] size-[30vw] rounded-full border-[0.8vw] border-white/50" />
        <div className="absolute right-[-37.5vw] bottom-[-46.9vw] size-[62.5vw] rounded-full bg-[linear-gradient(160deg,#5ba6f7_0%,#1f74ea_70%)]" />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={`${ASSETS}/login/building.jpg`}
          alt=""
          className="absolute bottom-0 left-0 h-[46vh] w-full object-cover object-[70%_75%] opacity-60 [mask-image:linear-gradient(to_top,black_45%,transparent)] lg:h-[35vh] lg:w-[64vw] lg:object-[70%_82%] lg:opacity-90 lg:[mask-image:linear-gradient(to_top,black_40%,transparent),linear-gradient(to_right,black_75%,transparent)] lg:[mask-composite:intersect]"
        />
      </div>

      <header className="flex items-center justify-between px-5 pt-5 sm:px-10 lg:px-[6.5vw] lg:pt-[2.5vw]">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={LOGO} alt="Sigi" className="h-10 w-auto sm:h-12 lg:h-[clamp(3rem,4.7vw,4.75rem)]" />
        <Button
          type="button"
          variant="ghost"
          onClick={switchLang}
          aria-label={lang === "id" ? "Switch to English" : "Ganti ke Bahasa Indonesia"}
          className="gap-1.5 text-[clamp(0.875rem,1.05vw,1.05rem)] font-semibold hover:bg-white/60"
        >
          <Globe className="size-5" />
          {lang.toUpperCase()}
          <ChevronDown className="size-4" />
        </Button>
      </header>

      <div className="flex w-full flex-1 flex-col items-center justify-center gap-10 px-5 py-8 sm:px-10 lg:flex-row lg:items-start lg:justify-between lg:py-0 lg:pr-[11vw] lg:pl-[6.5vw]">
        <section className="hidden lg:block lg:pt-[6.6vw]">
          <h1 className="text-[clamp(2.75rem,5.25vw,5.75rem)] leading-[1.02] font-extrabold tracking-[-0.03em]">
            {t.tagline1}
            <br />
            <span className="text-primary">{t.tagline2}</span>
          </h1>
          <p className="mt-[1.6vw] max-w-[33ch] text-[clamp(1.05rem,1.62vw,1.75rem)] leading-snug text-[#3d4b63]">{t.subtitle}</p>
          <ul className="mt-[2.1vw] flex items-start">
            {[
              { icon: <Zap className="size-[55%] fill-primary text-primary" strokeWidth={1.5} />, label: t.feature1 },
              { icon: <ShieldCheck className="size-[58%] fill-primary text-white" strokeWidth={2} />, label: t.feature2 },
              { icon: <ChartNoAxesColumnIncreasing className="size-[55%] text-primary" strokeWidth={3.5} />, label: t.feature3 },
            ].map(({ icon, label }, i) => (
              <li key={label} className="flex items-start">
                {i > 0 && <span aria-hidden className="mx-[3.2vw] mt-[0.5vw] h-[2.9vw] w-px bg-[#c5d3e6]" />}
                <div className="flex w-[clamp(4.5rem,7vw,8rem)] flex-col items-center text-center">
                  <span className="flex size-[clamp(2.75rem,3.6vw,3.75rem)] items-center justify-center rounded-[0.9rem] bg-[#dcebfd]/90 shadow-[0_1px_2px_rgb(31_116_234/0.08)]">
                    {icon}
                  </span>
                  <span className="mt-[0.9vw] text-[clamp(0.8rem,1.05vw,1.05rem)] leading-snug text-[#44536b]">{label}</span>
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="w-full max-w-[30rem] shrink-0 rounded-[1.5rem] bg-white px-7 py-8 shadow-[0_30px_80px_-30px_rgb(31_80_160/0.35)] sm:px-10 lg:mt-[-1.5vw] lg:w-[clamp(25rem,34.7vw,36rem)] lg:max-w-none lg:px-[2.9vw] lg:py-[2.1vw]">
          <div className="text-center">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={LOGO} alt="" className="mx-auto h-14 w-auto lg:h-[clamp(3.5rem,5vw,5.25rem)]" />
            <h2 className="mt-5 text-[clamp(1.75rem,2.5vw,2.6rem)] leading-tight font-bold tracking-tight">{t.welcome}</h2>
            <p className="mt-2 text-[clamp(1rem,1.25vw,1.3rem)] text-[#5a6880]">{hint}</p>
          </div>

          {tenant && step !== "company" && (
            <div className="mt-6 flex items-center gap-3 rounded-xl border bg-[oklch(0.97_0.02_250)] px-4 py-3">
              <Building2 className="size-5 shrink-0 text-primary" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold">{tenant.nama_company}</p>
                <p className="text-xs text-muted-foreground">{tenant.kode}</p>
              </div>
              <Button type="button" variant="link" size="sm" onClick={changeCompany} className="px-0">
                {t.change}
              </Button>
            </div>
          )}

          {error && (
            <p role="alert" className="mt-5 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">
              {t[error]}
            </p>
          )}
          {notice && (
            <p role="status" className="mt-5 rounded-lg bg-primary/10 px-3 py-2 text-sm text-primary">
              {t[notice]}
            </p>
          )}

          {step === "company" && (
            <form onSubmit={onCompany} className="mt-6 space-y-5">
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
                  className={`${INPUT} pl-12 uppercase placeholder:normal-case`}
                />
              </Field>
              <Submit busy={busy}>{t.next}</Submit>
            </form>
          )}

          {step === "login" && (
            <form onSubmit={onLogin} className="mt-6 space-y-5">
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
                  className={`${INPUT} pl-12`}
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
                  className={`${INPUT} pr-12 pl-12`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? t.hidePassword : t.showPassword}
                  className="absolute inset-y-0 right-0 flex w-12 items-center justify-center text-[#7d889b] hover:text-foreground"
                >
                  {showPassword ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
                </button>
              </Field>
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Checkbox className="size-5 rounded-[0.35rem]" id="remember" checked={remember} onCheckedChange={(v) => setRemember(v === true)} />
                  <Label htmlFor="remember" className="text-[clamp(0.875rem,1.03vw,1.05rem)] font-medium text-[#2b3950]">
                    {t.remember}
                  </Label>
                </div>
                <Button type="button" variant="link" size="sm" onClick={() => goTo("forgot")} className="px-0 text-[clamp(0.85rem,0.95vw,0.95rem)]">
                  {t.forgot}
                </Button>
              </div>
              <Submit busy={busy}>{t.signIn}</Submit>
            </form>
          )}

          {step === "otp" && (
            <form onSubmit={onOtp} className="mt-6 space-y-5">
              <Field id="otp" label={t.otp} icon={<KeyRound />}>
                <Input
                  id="otp"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  autoFocus
                  required
                  className={`${INPUT} pl-12 tracking-widest`}
                />
              </Field>
              <Submit busy={busy}>{t.verify}</Submit>
              <Back onClick={() => goTo("login")}>{t.back}</Back>
            </form>
          )}

          {step === "forgot" && (
            <form onSubmit={onForgot} className="mt-6 space-y-5">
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
                  className={`${INPUT} pl-12`}
                />
              </Field>
              <Submit busy={busy}>{t.sendReset}</Submit>
              <Back onClick={() => goTo("login")}>{t.back}</Back>
            </form>
          )}

          <p className="mt-7 text-center text-[clamp(0.875rem,1vw,1rem)] text-[#44536b]">
            {t.noAccount} <span className="ml-1 font-medium text-primary underline underline-offset-4">{t.contactAdmin}</span>
          </p>
        </section>
      </div>
    </main>
  );
}

function Field({ id, label, icon, children }: { id: string; label: string; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <Label htmlFor={id} className="text-[clamp(0.95rem,1.06vw,1.08rem)] font-semibold">
        {label}
      </Label>
      <div className="relative">
        <span
          aria-hidden
          className="pointer-events-none absolute inset-y-0 left-0 flex w-12 items-center justify-center text-[#8a94a6] [&_svg]:size-5"
        >
          {icon}
        </span>
        {children}
      </div>
    </div>
  );
}

function Submit({ busy, children }: { busy: boolean; children: React.ReactNode }) {
  return (
    <Button type="submit" disabled={busy} className="h-[clamp(3rem,3.25vw,3.4rem)] w-full rounded-[0.8rem] text-[clamp(1rem,1.2vw,1.2rem)] font-semibold shadow-[0_8px_20px_-8px_rgb(22_119_240/0.6)] hover:bg-primary/90">
      {busy ? <Loader2 className="size-5 animate-spin" /> : children}
      {!busy && <ArrowRight className="size-5" />}
    </Button>
  );
}

function Back({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
  return (
    <Button type="button" variant="ghost" onClick={onClick} className="w-full">
      <ArrowLeft className="size-4" />
      {children}
    </Button>
  );
}
