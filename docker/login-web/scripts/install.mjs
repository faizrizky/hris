// Copies the static export (out/) into the sentra_ats app so Frappe serves it on every site:
//   out/index.html -> sentra_ats/www/login.html   (overrides frappe/www/login.html: the last installed app wins)
//   out/**         -> sentra_ats/public/login/    (served at /assets/sentra_ats/login, the build's assetPrefix)
// The Check your Resume page and the job form are installed the same way (check-resume.html, job-form.html).
// Run with `npm run release`; commit the result, since deploy.sh ships only committed files.
import { cpSync, existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const out = join(root, "out");
const app = join(root, "..", "apps", "sentra_ats", "sentra_ats");
const publicDir = join(app, "public", "login");

if (!existsSync(join(out, "index.html"))) throw new Error("out/index.html is missing: run `next build` first");

rmSync(publicDir, { recursive: true, force: true });
cpSync(out, publicDir, { recursive: true, filter: (src) => !src.endsWith(".html") && !src.endsWith(".txt") });

// Frappe renders www pages with Jinja; raw keeps the bundle's braces literal. </body> stops Frappe from wrapping
// the page in its base template.
for (const [from, to] of [["index.html", "login.html"], ["check-resume.html", "check_resume.html"], ["job-form.html", "job_form.html"]]) {
  const html = readFileSync(join(out, from), "utf8");
  if (!html.includes("</body>")) throw new Error(`${from} has no </body>`);
  writeFileSync(join(app, "www", to), `{% raw %}${html}{% endraw %}\n`);
}
console.log("login, check-resume and job-form pages installed into sentra_ats (www/, public/login/)");
