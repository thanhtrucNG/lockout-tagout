import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const workDir = path.dirname(fileURLToPath(import.meta.url));
const plan = JSON.parse(await fs.readFile(path.join(workDir, 'clean-product-name-plan.json'), 'utf8'));
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(plan.input));
const sheet = workbook.worksheets.getItem('Sheet1');

for (const item of plan.updates) {
  sheet.getRange(`B${item.row}`).values = [[item.newName]];
}
workbook.recalculate();

for (const [name, range] of [
  ['clean-names-existing', 'B110:C118'],
  ['clean-names-brady-1', 'B423:C453'],
  ['clean-names-brady-2', 'B744:C772'],
  ['clean-names-brady-3', 'B942:C961'],
]) {
  console.log((await workbook.inspect({kind: 'region', sheetId: 'Sheet1', range, maxChars: 20000})).ndjson);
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
console.log(JSON.stringify({output: plan.output, cleanedProductNames: plan.updates.length}));
