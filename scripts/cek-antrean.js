// Cek cepat aturan antrean absen offline: node scripts/cek-antrean.js
const assert = require("node:assert");
const ts = require("typescript");
const src = require("node:fs").readFileSync(__dirname + "/../src/services/offlineQueue.ts", "utf8");
const js = ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.CommonJS, esModuleInterop: true, target: ts.ScriptTarget.ES2022 } }).outputText;
const store = { "hris.checkinQueue": JSON.stringify([{ clientId: "lama" }]) };
const AsyncStorage = { getItem: async (k) => store[k] ?? null, setItem: async (k, v) => void (store[k] = v) };
const m = { exports: {} };
new Function("require", "module", "exports", js)(() => ({ default: AsyncStorage, __esModule: true }), m, m.exports);
const q = m.exports;
const ids = async () => (await q.getQueue()).map((x) => x.clientId);
(async () => {
  assert.deepStrictEqual(await ids(), [], "belum masuk: tidak ada yang boleh terkirim");
  await q.setQueueOwner("a|1");
  await q.antre({ clientId: "milikA" });
  assert.deepStrictEqual(await ids(), ["lama", "milikA"]);
  await q.setQueueOwner("b|1"); // nomor karyawan sama, company beda
  assert.deepStrictEqual(await ids(), ["lama"], "B tidak boleh melihat antrean A");
  await q.setQueueOwner("a|1");
  assert.deepStrictEqual(await ids(), ["lama", "milikA"], "antrean A tidak hilang");
  for (const s of [400, 409, 417]) assert(q.isPermanentRejection(s));
  for (const s of [0, 401, 402, 403, 404, 408, 429, 500]) assert(!q.isPermanentRejection(s), "harus dicoba lagi: " + s);
  console.log("antrean OK");
})().catch((e) => { console.error(e.message); process.exit(1); });
