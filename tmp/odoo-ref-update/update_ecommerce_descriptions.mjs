import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const workDir = path.dirname(fileURLToPath(import.meta.url));
const plan = JSON.parse(await fs.readFile(path.join(workDir, 'ecommerce-description-plan.json'), 'utf8'));
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(plan.input));
const sheet = workbook.worksheets.getItem('Sheet1');

sheet.getRange('L2:L1006').values = plan.updates.map(item => [item.new]);
workbook.recalculate();

for (const [name, range] of [
  ['ecommerce-odoo', 'K2:L12'],
  ['ecommerce-brady', 'K229:L238'],
  ['ecommerce-energy-tags', 'K773:L782'],
  ['ecommerce-safe-d-lock', 'K952:L961'],
]) {
  console.log((await workbook.inspect({kind: 'region', sheetId: 'Sheet1', range, maxChars: 14000})).ndjson);
  const image = await workbook.render({sheetName: 'Sheet1', range, scale: 1, format: 'png'});
  await fs.writeFile(path.join(workDir, `${name}.png`), new Uint8Array(await image.arrayBuffer()));
}

console.log((await workbook.inspect({
  kind: 'match',
  searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options: {useRegex: true, maxResults: 300},
  summary: 'formula error scan',
  maxChars: 5000,
})).ndjson);

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(plan.output);
console.log(JSON.stringify({output: plan.output, products: plan.updates.length, counts: plan.counts}));
