import fs from 'node:fs';
import { readXlsx, rowsToObjects } from '../odoo/xlsx-read.mjs';
const p = JSON.parse(fs.readFileSync('src/data/products.json', 'utf8'));
const book = new Map(rowsToObjects(readXlsx('../LOTO/LOTO_and_devices_23.7.4_full_catalog_price_blank.xlsx')).map(r => [r['Public Reference'], r]));
const VAGUE = /\b(x-?small|small|medium|large|x-?large|big|mini|long|short|regular|standard)\b/i, MEASURE = /\d\s*(mm|cm|in\b|in\.|"|”|ft|m\b|inch|V\b|A\b|locks?|pcs|keys?|mtr)/i;
const dims = {}; for (const x of p) { const d = x.dimensions_display; if (d !== 'Standard' && VAGUE.test(d) && !MEASURE.test(d)) (dims[d] ??= []).push(x); }
console.log('vague size labels:', Object.keys(dims).length);
for (const [d, list] of Object.entries(dims)) {
  console.log(`\n## "${d}" (${list.length})`);
  for (const x of list.slice(0, 14)) { const b = book.get(x.barcode); const desc = (b['eCommerce Description'] ?? '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' '); const m = desc.match(/[^.;|]*\d\s*(mm|in\.|in\b|")[^;|]{0,40}/i); console.log(`  ${x.barcode} ${x.product_family_id} | ${b['Internal Reference']} | ${b.Name} | ${m ? m[0].trim().slice(0, 90) : '-'}`); }
}
// names of single-SKU designs that differ only by a vague size word (the Design step)
const f = JSON.parse(fs.readFileSync('src/data/families.json', 'utf8'));
console.log('\n## design labels with a vague size word and no measure');
for (const x of f) if (/\b(small|medium|large|big|x-?large)\b/i.test(x.design_en) && !MEASURE.test(x.design_en)) console.log(`  ${x.id} | ${x.design_en}`);
