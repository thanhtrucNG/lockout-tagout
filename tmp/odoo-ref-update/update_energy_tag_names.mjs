import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const workDir = path.dirname(fileURLToPath(import.meta.url));
const plan = JSON.parse(await fs.readFile(path.join(workDir, 'energy-tag-name-plan.json'), 'utf8'));
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(plan.input));
const sheet = workbook.worksheets.getItem('Sheet1');

for (const update of plan.updates) {
  sheet.getRange(`B${update.row}`).values = [[update.newName]];
}

workbook.recalculate();
const rows = plan.updates.map(update => update.row).sort((a, b) => a - b);
const firstRow = rows[0];
const lastRow = rows.at(-1);
console.log((await workbook.inspect({
  kind: 'region', sheetId: 'Sheet1', range: `B${firstRow}:D${lastRow}`, maxChars: 30000,
})).ndjson);
console.log((await workbook.inspect({
  kind: 'match',
  searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options: {useRegex: true, maxResults: 300},
  summary: 'formula error scan',
  maxChars: 5000,
})).ndjson);

for (const [name, start, end] of [
  ['energy-tags-start', firstRow, Math.min(firstRow + 11, lastRow)],
  ['energy-tags-middle', firstRow + 30, Math.min(firstRow + 41, lastRow)],
  ['energy-tags-end', Math.max(lastRow - 11, firstRow), lastRow],
]) {
  const image = await workbook.render({
    sheetName: 'Sheet1', range: `B${start}:D${end}`, scale: 1, format: 'png',
  });
  await fs.writeFile(path.join(workDir, `${name}.png`), new Uint8Array(await image.arrayBuffer()));
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(plan.output);
console.log(JSON.stringify({output: plan.output, renamed: plan.updates.length, firstRow, lastRow}));
