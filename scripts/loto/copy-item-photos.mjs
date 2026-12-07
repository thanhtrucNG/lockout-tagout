// Product photos for the shop: only our own (the user's supplied photos and the thumbnails of the Odoo export), from the catalogue
// builder's photos/own-index.json. Writes src/assets/products/loto/items/<id>.jpg; build-loto-data.mjs then links them (image_url).
//   node scripts/loto/copy-item-photos.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readXlsx, rowsToObjects } from '../odoo/xlsx-read.mjs';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const CAT = path.resolve(root, '..', 'lockout-tagout-catalogue');
const book = rowsToObjects(readXlsx(path.resolve(root, '..', 'LOTO', 'LOTO_and_devices_23.7.4_full_catalog_price_blank.xlsx')));
const irefByPub = new Map(book.map(r => [r['Public Reference'], r['Internal Reference']]));
const own = JSON.parse(fs.readFileSync(path.join(CAT, 'photos/own-index.json'), 'utf8'));
const source = JSON.parse(fs.readFileSync(path.join(root, 'data-source/loto-book.json'), 'utf8'));
const dir = path.join(root, 'src/assets/products/loto/items');
fs.mkdirSync(dir, { recursive: true });
let n = 0;
for (const product of source.products) {
  const photo = own.refs[irefByPub.get(product.pub)];
  if (!photo) continue;
  fs.copyFileSync(path.join(CAT, 'photos', `${photo}.jpg`), path.join(dir, `${product.id.replace(/[^A-Za-z0-9-]+/g, '_')}.jpg`));
  n++;
}
console.log(`${n} of ${source.products.length} products have a photo of their own`);
