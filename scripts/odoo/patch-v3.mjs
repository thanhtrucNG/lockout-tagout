// Builds make-import-v3.mjs from make-import-v2.mjs: 9 Oct rules (smallest MSC branch, HANDYMAN. prefix, renumbered wrong Public References).
import fs from 'node:fs';
const f = new URL('./make-import-v3.mjs', import.meta.url);
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('not found: ' + a.slice(0, 80)); s = s.replace(a, () => b); };

// --- inputs now live in LOTO/
rep("const TEMPLATE = path.join(downloads, 'Product (product.template).xlsx');", "const TEMPLATE = [path.join(loto, 'Product (product.template).xlsx'), path.join(downloads, 'Product (product.template).xlsx')].find(f => fs.existsSync(f));");
rep("const OFFICIAL = path.join(downloads, 'Official Product Category - DLV - Name to ID.xlsx');", "const OFFICIAL = [path.join(loto, 'Official Product Category including ID.xlsx'), path.join(downloads, 'Official Product Category - DLV - Name to ID.xlsx')].find(f => fs.existsSync(f));\nconst MSC = path.join(loto, 'MSC Master Data.xlsx');");
rep("const BRANCH_DIR = path.join(downloads, '23.7.4');", "const BRANCH_DIR = path.join(loto, '23.7.4');");
// producer text that is really a name (shifted columns in some exports) is ignored
rep("for (const [oldRef, e] of existing) {\n  const fixed", "for (const e of existing.values()) if (e.producer.length > 24) e.producer = '';\nfor (const [oldRef, e] of existing) {\n  const fixed");

// --- MSC check: every target branch must be a leaf (smallest branch) of the MSC master data
rep("// ---------- existing Odoo items ----------", `// ---------- MSC Master Data: the target branch of every product type must be the smallest branch ----------
const mscCodes = new Set(readXlsx(MSC, { sheet: 23 }).map(r => (r[0] ?? '').toString().trim()).filter(c => /^23(\\.\\d+)*$/.test(c)));
for (const code of new Set(TYPE_CATEGORY.values())) {
  if (!mscCodes.has(code)) throw new Error('Branch ' + code + ' is not in MSC Master Data');
  if ([...mscCodes].some(c => c.startsWith(code + '.'))) throw new Error('Branch ' + code + ' is not the smallest branch (it has children in MSC Master Data)');
}

// ---------- existing Odoo items ----------`);

// --- move site data loading above the numbering block
const lines = s.split('\n');
const take = prefix => { const i = lines.findIndex(l => l.startsWith(prefix)); if (i < 0) throw new Error('no line ' + prefix); return lines.splice(i, 1)[0]; };
const moved = [take('const lotoData = '), take('const refs = '), take('const site = ')];
const at = lines.findIndex(l => l.startsWith('// ---------- running numbers per category'));
lines.splice(at, 0, ...moved);
s = lines.join('\n');

// --- renumber existing products whose Public Reference is not in the smallest branch of their product type
rep("const startSeq = new Map(maxSeq);", `const startSeq = new Map(maxSeq);
// existing products in the catalogue whose Public Reference does not follow their smallest branch: renumber inside the right branch (rule 1)
const siteIdByRef = new Map(Object.entries(refs).map(([id, m]) => [m.iref, id]));
const typeOfSite = new Map(lotoData.products.map(p => [p.id, p.concept_id]));
const movedRows = [];
for (const e of existingRows) {
  const sid = siteIdByRef.get(e.oldRef) ?? siteIdByRef.get(e.ref);
  const want = (sid ? TYPE_CATEGORY.get(typeOfSite.get(sid)) : null) ?? ((sid || e.from.startsWith('Product (product.template)')) ? CATEGORY_FIX[e.oldRef] : null); if (!want) continue;
  const prefix = e.pub.split('.').slice(0, -1).join('.');
  if (prefix === want) continue;
  const c = CAT(want), seq = (maxSeq.get(want) ?? 0) + 1; maxSeq.set(want, seq);
  e.pubOld = e.pub; e.catOld = e.oldCategory; e.pub = want + '.' + seq; e.pubChanged = true;
  Object.assign(e, { catCode: want, catId: c.id, catName: c.name, categoryChanged: true });
  movedRows.push([e.oldRef, e.name, e.pubOld, e.pub, e.catOld, c.name]);
}`);

// --- new rows keep the raw catalogue code here; the HANDYMAN. prefix is added at assembly
rep("// ---------- assemble ----------", `// ---------- Internal Reference: PRODUCER.<code> (rule 4) ----------
const producerPrefix = p => { const x = (p ?? '').trim(); if (!x || /^handyman/i.test(x)) return 'HANDYMAN'; if (/^bran(d|dy)$/i.test(x)) return 'BRADY'; if (/^spa+g?e? ?age$/i.test(x)) return 'SPACEAGE'; return x; };
const refMap = new Map();   // raw/old reference -> final Internal Reference
const finalRefs = new Set();
const unique = ref => { let r = ref, k = 2; while (finalRefs.has(r)) r = ref + '-' + (k++ === 2 ? 'B' : k - 1); finalRefs.add(r); return r; };
for (const r of existingRows) {
  if (!(siteRefSetEarly.has(r.ref) || siteRefSetEarly.has(r.oldRef) || r.from.startsWith('Product (product.template)'))) continue;
  const pre = producerPrefix(r.producer);
  const raw = r.ref.replace(/^(HANDYMAN|BRANDY|BRADY)\\./i, '');
  const final = new RegExp('^' + pre + '\\\\.', 'i').test(r.ref) ? r.ref : pre + '.' + raw;
  r.finalRef = unique(final); refMap.set(r.oldRef, r.finalRef); refMap.set(r.ref, r.finalRef);
}
for (const r of newRows) { r.raw = r.ref; r.ref = unique('HANDYMAN.' + r.raw); refMap.set(r.raw, r.ref); }
for (const row of crossRef) row[0] = refMap.get(row[0]) ?? row[0];
for (const r of existingRows) if (r.finalRef) { r.refOld = r.oldRef; r.ref = r.finalRef; }

// ---------- assemble ----------`);
rep("const siteRefSet = new Set(Object.values(refs).map(x => x.iref));", "const siteRefSet = siteRefSetEarly;");
rep("const newRows = [], crossRef = [], notes = [];", "const newRows = [], crossRef = [], notes = [];\nconst siteRefSetEarly = new Set(Object.values(refs).map(x => x.iref));");

// --- Brandy.153452 -> BRADY.SDPL-... ; name stays as in Odoo
// --- sheets / notes
rep("const out = path.join(loto, 'LOTO_Odoo_Import_v2.xlsx');", "const out = path.join(loto, 'LOTO_Odoo_Import_v3.xlsx');");
rep("odoo-import-summary-v2.json", "odoo-import-summary-v3.json");
rep("  { name: 'Cross-reference',", "  { name: 'Public Reference moves', headers: ['Internal Reference (now)', 'Name', 'Public Reference (Odoo now)', 'Public Reference (new)', 'Category now', 'Category new'], rows: movedRows, widths: [24, 70, 24, 22, 44, 40] },\n  { name: 'Cross-reference',");
rep("['Internal Reference', '', 'Brady-range SKU = Brady catalogue number; price-list SKU = its model code (V-..., CBL SET...); existing Handyman Odoo item = its Odoo reference; Brandy.153452 -> SDPL-RED-38ST-KD'],",
    "['Internal Reference', '', 'PRODUCER.<code>: HANDYMAN.<catalogue code> for Handyman products (Brady number, GS-/V- model code); other producers keep their own prefix (SOFAMEL., Klaxon.); Brandy.153452 (Brady) -> BRADY.SDPL-RED-38ST-KD; a second product with the same code gets -B'],");
rep("['Public Reference', '', 'Category code + running number, continuing after the biggest number in that category (existing items keep theirs)'],",
    "['Public Reference', '', 'Smallest branch of MSC Master Data + running number after the biggest number of that branch in the Odoo lists (LOTO/23.7.4). Existing items already in the right branch keep theirs; the ones in a wrong branch are renumbered (sheet Public Reference moves). 23.2.8 continues from 106; 23.7.8.5 starts at 1 (no list received); number of segments depends on the branch'],");
rep("['Category corrected on existing items', existingRows.filter(r => r.categoryChanged).length, 'Brady-numbered items that sat under 32.5.x Marine Engines, the wall case 4400-L (SCBA accessories) and the fire alarm kit ELOCK-FA (Fire detection) moved to Lockout categories. Their Public Reference was left unchanged'],",
    "['Existing items moved to the right branch', movedRows.length, 'Category and Public Reference both changed (rule 1); old values on the sheet Public Reference moves'],");
rep("['Existing items filed under the parent 23.7.4', existingRows.filter(r => r.catCode === '23.7.4').length, 'Cable lockouts, tags etc. that Odoo files directly under Lockout/Tagout Tags & Devices; left as they are (new cable SKUs use 23.7.4.1 Cable Lockouts)'],", "");

// --- pre-assigned Public References typed by the user into the branch lists (blank name / blank Internal Reference rows: Public Reference | Internal Reference | name)
rep("const ref = clean(r['Internal Reference']); if (!ref) continue;\n    const catId", "const ref = clean(r['Internal Reference']);\n    if (!ref) { const pre = clean(r['Public Reference']), key = clean(r['Sales Price']); if (!clean(r.Name) && /^23\./.test(pre) && key) preassigned.set(key, pre); continue; }\n    const catId");
rep("// v2: the per-branch exports", "const preassigned = new Map();   // Internal Reference (catalogue code) -> Public Reference typed by the user\n// v2: the per-branch exports");
rep("const startSeq = new Map(maxSeq);", "for (const pub of preassigned.values()) { const p = pub.split('.'), k = p.slice(0, -1).join('.'); maxSeq.set(k, Math.max(maxSeq.get(k) ?? 0, Number(p.at(-1)))); }\nconst startSeq = new Map(maxSeq);");
rep("const seq = (maxSeq.get(cat) ?? 0) + 1; maxSeq.set(cat, seq);\n  const dim", "const preRef = preassigned.get(iref);\n  const seq = preRef ? null : (maxSeq.get(cat) ?? 0) + 1; if (seq) maxSeq.set(cat, seq);\n  const dim");
rep("pub: `${cat}.${seq}`, price: ''", "pub: preRef ?? `${cat}.${seq}`, price: ''");
rep("const cleanDesc = desc ? desc.replace(", "const cleanDesc = desc ? desc.replace(/SlimView - Red, Permit Display Station/i, 'Slim permit display station, red').replace(/SlimView/gi, 'Slim').replace(/BatteryBlock/gi, 'Battery').replace(/Hubbell Plugout/gi, 'Plug-out').replace(");

fs.writeFileSync(f, s);
console.log('patched make-import-v3.mjs');
