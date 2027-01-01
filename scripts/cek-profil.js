// Cek cepat hitungan kelengkapan profil: node scripts/cek-profil.js
const assert = require("node:assert");
const ts = require("typescript");
const src = require("node:fs").readFileSync(__dirname + "/../src/utils/ProfileCompleteness.ts", "utf8");
const js = ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
const m = { exports: {} };
new Function("require", "module", "exports", js)(() => ({}), m, m.exports);
const kosong = {
  fullName: "A", birthDate: "1995-04-20", gender: "Male", workEmail: "—", idAddress: "—",
  primaryEmergency: { name: "—" },
  editable: { maritalStatus: "", phone: "", personalEmail: "", address: "", family: [], contacts: [] },
};
assert.deepStrictEqual(m.exports.completeness(kosong), { percent: 27, missing: 8 });
const penuh = {
  ...kosong, workEmail: "a@b.co", idAddress: "x",
  editable: { maritalStatus: "Single", phone: "08123456789", personalEmail: "a@b.co", address: "y", family: [{}], contacts: [{ name: "B" }] },
};
assert.deepStrictEqual(m.exports.completeness(penuh), { percent: 100, missing: 0 });
console.log("profil OK");
