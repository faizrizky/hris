// Calls to Frappe from the login page. The page is served by every site on the same host, so the site is chosen by
// the hris_site cookie (read by nginx, see docker/nginx/site-map.conf.template) or by the X-Frappe-Site-Name header.

const REGISTRY_SITE = "admin.localhost";
const SITE_COOKIE = "hris_site";

export type Tenant = { kode: string; nama_company: string; site: string; base_url: string | null };

export class ApiError extends Error {
  constructor(public status: number) {
    super(`HTTP ${status}`);
  }
}

async function call<T>(method: string, init: RequestInit): Promise<T> {
  const res = await fetch(`/api/method/${method}`, {
    credentials: "same-origin",
    ...init,
    headers: { Accept: "application/json", ...init.headers },
  });
  if (!res.ok) throw new ApiError(res.status);
  return res.json() as Promise<T>;
}

const form = (data: Record<string, string>) => ({
  method: "POST",
  headers: { "Content-Type": "application/x-www-form-urlencoded" },
  body: new URLSearchParams(data),
});

export async function findCompany(kode: string): Promise<Tenant> {
  const r = await call<{ message: Tenant }>(`hris_cek_company?kode=${encodeURIComponent(kode)}`, {
    headers: { "X-Frappe-Site-Name": REGISTRY_SITE },
  });
  return r.message;
}

/** The browser needs another host for this company (its own domain): log in there instead. */
export function otherHost(t: Tenant): string | null {
  if (!t.base_url) return null;
  try {
    const url = new URL(t.base_url);
    return url.host === location.host ? null : url.origin;
  } catch {
    return null;
  }
}

export function chooseSite(site: string) {
  const secure = location.protocol === "https:" ? "; Secure" : "";
  document.cookie = `${SITE_COOKIE}=${encodeURIComponent(site)}; Path=/; Max-Age=31536000; SameSite=Lax${secure}`;
}

export type LoginResult = { home_page?: string; verification?: unknown; tmp_id?: string };

export const login = (usr: string, pwd: string) => call<LoginResult>("login", form({ usr, pwd }));

export const verifyOtp = (otp: string, tmp_id: string) => call<LoginResult>("login", form({ otp, tmp_id }));

export const resetPassword = (user: string) =>
  call<unknown>("frappe.core.doctype.user.user.reset_password", form({ user }));

/** Same-origin paths only, like Frappe's own sanitize_redirect. */
export function redirectTarget(fallback?: string): string {
  const to = new URLSearchParams(location.search).get("redirect-to");
  if (to && to.startsWith("/") && !to.startsWith("//") && !to.startsWith("/login")) return to;
  return fallback || "/desk";
}
