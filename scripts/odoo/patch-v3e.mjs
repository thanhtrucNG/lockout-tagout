// Fifth patch on make-import-v3.mjs (12 Oct): the newest Odoo export ("Odoo-existing-All-LOTO and LOTO Devices-23.7.4.xlsx") is the current state;
// every Handyman product in it joins the import (existing rows: Odoo's own Public Reference, price, name, category; only the Internal Reference gets HANDYMAN.).
import fs from 'node:fs';
const f = new URL('./make-import-v3.mjs', import.meta.url);
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('not found: ' + a.slice(0, 80)); s = s.replace(a, () => b); };

rep("// Catalogue code for existing items; categories are corrected only for rows that are not in the branch folder.",
`const EXPORT_NEW = path.join(loto, 'Odoo-existing-All-LOTO and LOTO Devices-23.7.4.xlsx');
const EXTRA_REFS = new Set();
if (fs.existsSync(EXPORT_NEW)) {
  for (const r of rowsToObjects(readXlsx(EXPORT_NEW))) {
    const ref = clean(r['Internal Reference']); if (!ref) continue;
    const catId = clean(r['Product Category/ID']), catName = byId.get(catId) ?? catId;
    const prev = existing.get(ref);
    existing.set(ref, { oldRef: ref, name: clean(r.Name), pub: clean(r['Public Reference']), price: Number(r['Sales Price']) || '', producer: clean(r.Producer), origin: clean(r.Origin), oldCategory: catName, catCode: (catName.match(/^([\\d.]+)\\s/) ?? [])[1] ?? null, origCatId: catId, from: 'Odoo export (12 Oct)', cost: Number(r.Cost) || '' });
    if (/^handyman$/i.test(clean(r.Producer))) EXTRA_REFS.add(ref);
  }
}
// Catalogue code for existing items; categories are corrected only for rows that are not in the branch folder.`);
rep("const inCatalogue = existingRows.filter(r => siteRefSet.has(r.ref) || siteRefSet.has(r.oldRef) || r.from.startsWith('Product (product.template)'));",
    "const inCatalogue = existingRows.filter(r => siteRefSet.has(r.ref) || siteRefSet.has(r.oldRef) || r.from.startsWith('Product (product.template)') || EXTRA_REFS.has(r.oldRef));\nfs.writeFileSync(path.join(root, 'data-source/odoo-extra-refs.json'), JSON.stringify([...EXTRA_REFS].filter(ref => !siteRefSet.has(ref) && !siteRefSet.has('HANDYMAN.' + ref))));");
// Cost from Odoo for existing rows
rep("'Cost': '',", "'Cost': r.kind === 'existing' ? (r.cost ?? '') : '',");
rep("if (!(siteRefSetEarly.has(r.ref) || siteRefSetEarly.has(r.oldRef) || r.from.startsWith('Product (product.template)'))) continue;", "if (!(siteRefSetEarly.has(r.ref) || siteRefSetEarly.has(r.oldRef) || r.from.startsWith('Product (product.template)') || EXTRA_REFS.has(r.oldRef))) continue;");
fs.writeFileSync(f, s);
console.log('patched make-import-v3.mjs (existing Odoo export, extra Handyman products)');
