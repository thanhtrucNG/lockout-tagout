// Third patch on make-import-v3.mjs (10 Oct): the Import sheet uses all 15 fields of "product import template.xlsx".
import fs from 'node:fs';
const f = new URL('./make-import-v3.mjs', import.meta.url);
let s = fs.readFileSync(f, 'utf8');
const rep = (a, b) => { if (!s.includes(a)) throw new Error('not found: ' + a.slice(0, 80)); s = s.replace(a, () => b); };

rep("const TEMPLATE_HEADERS = readXlsx(TEMPLATE)[0];",
`const IMPORT_TEMPLATE = [path.join(loto, 'product import template.xlsx'), path.join(downloads, 'product import template.xlsx')].find(f => fs.existsSync(f));
const TEMPLATE_HEADERS = readXlsx(IMPORT_TEMPLATE)[0];   // ID | Name | Internal Reference | Public Reference | Cost | Sales Price | Sales Taxes/External ID | Producer | Origin | Description | eCommerce Description | Product Category/ID | Website URL | Image | Is Published
const SALES_TAX = rowsToObjects(readXlsx(IMPORT_TEMPLATE))[0]?.['Sales Taxes/External ID'] || 'account.13_tax_sale_vat10';`);
rep("const importHeaders = idsArg ? ['ID', ...TEMPLATE_HEADERS] : [...TEMPLATE_HEADERS];", "const importHeaders = [...TEMPLATE_HEADERS];");
rep("const importRows = all.map(r => [...(idsArg ? [r.id ?? ''] : []), r.name, r.ref, r.pub, typeof r.price === 'number' ? r.price : '', r.producer, r.origin, r.catId]);",
`// ID always blank unless an Odoo export is supplied with --ids (IDs belong to Odoo); new SKUs: VAT as in the template, always published (1), image blank until photos are collected; existing products: only the fields we know (blank = untouched)
const fieldsOf = r => ({
  'ID': r.kind === 'existing' ? (r.id ?? '') : '', 'Name': r.name, 'Internal Reference': r.ref, 'Public Reference': r.pub, 'Cost': '',
  'Sales Price': typeof r.price === 'number' ? r.price : '', 'Sales Taxes/External ID': r.kind === 'new' ? SALES_TAX : '', 'Producer': r.producer, 'Origin': r.origin,
  'Description': '', 'eCommerce Description': '', 'Product Category/ID': r.catId, 'Website URL': '', 'Image': '', 'Is Published': 1,
});
const importRows = all.map(r => { const v = fieldsOf(r); return importHeaders.map(h => v[h] ?? ''); });
const SALES_PRICE_COL = importHeaders.indexOf('Sales Price');`);
rep("importRows.filter(r => r[4] !== '').length", "importRows.filter(r => r[SALES_PRICE_COL] !== '').length");
rep("widths: [80, 24, 18, 12, 14, 12, 44] },", "widths: [34, 80, 26, 20, 12, 14, 26, 14, 12, 24, 24, 44, 30, 12, 12] },");
fs.writeFileSync(f, s);
console.log('patched make-import-v3.mjs (15-field template)');
