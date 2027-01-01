// Cek sinkronisasi menu dengan web: node scripts/cek-menu.js
const assert = require("node:assert");
const fs = require("node:fs");
const ts = require("typescript");
const baca = (p) => fs.readFileSync(`${__dirname}/../src/${p}`, "utf8");
const muat = (p) => {
  const js = ts.transpileModule(baca(p), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
  const m = { exports: {} };
  new Function("require", "module", "exports", js)(() => ({}), m, m.exports);
  return m.exports;
};
const { WEB_MENU, BASE_SCREENS, makeCanOpen } = muat("navigation/webMenu.ts");
const { tabOrder } = muat("navigation/tabOrder.ts");

// Tiap layar di navigator wajib layar dasar atau punya pasangan menu web; yang baru tanpa pasangan menggagalkan cek ini.
const layar = [...baca("navigation/RootNavigator.tsx").matchAll(/<Stack\.Screen\s+name="(\w+)"/g)].map((m) => m[1]);
assert(layar.length > 30);
const kunci = Object.keys(WEB_MENU).map((k) => k.split(":")[0]);
for (const l of layar) assert(BASE_SCREENS.includes(l) || kunci.includes(l), `layar ${l} belum punya pasangan menu web`);
for (const k of kunci) assert(!BASE_SCREENS.includes(k), `${k} tidak boleh sekaligus layar dasar`);

// Tiap menu Beranda wajib punya layar tujuan yang terdaftar.
const home = baca("screens/home/HomeScreen.tsx");
const rute = new Map([...home.split("MENU_ROUTE")[1].split("};")[0].matchAll(/(\w+): \["(\w+)"(?:, "(\w+)")?\]/g)].map((m) => [m[1], [m[2], m[3]]]));
const semua = makeCanOpen(Object.values(WEB_MENU).flat());
for (const [, key] of home.matchAll(/makeMenuItem\(\s*"(\w+)"/g)) assert(rute.has(key) && semua(...rute.get(key)), `menu ${key} belum terdaftar`);

// Menu dibaca: hanya yang ada di web yang terbuka; belum diketahui = layar dasar saja.
const staf = makeCanOpen(["Leave Application", "Attendance"]);
assert(staf("LeaveRequest") && staf("LeaveRequest", "cuti") && staf("History") && staf("Clock"));
assert(!staf("LeaveRequest", "lembur") && !staf("PayslipList") && !staf("LayarTakDikenal"));
assert.deepStrictEqual(tabOrder("ess", staf), ["Beranda", "Absensi", "Notifikasi", "Profil"]);
assert.deepStrictEqual(tabOrder("hr", makeCanOpen(null)), ["Beranda", "Absensi", "Notifikasi", "Profil"]);
assert.deepStrictEqual(tabOrder("mss", semua), ["Beranda", "Approval", "Notifikasi", "Slip Gaji", "Profil"]);
console.log(`menu OK (${layar.length} layar)`);
