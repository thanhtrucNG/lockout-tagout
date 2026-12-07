import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const workDir = path.dirname(fileURLToPath(import.meta.url));
const inputPath = 'C:/Users/Latitude 5410/Downloads/LOTO/LOTO_and_devices_23.7.4_existing_Odoo_update.xlsx';
const mode = process.argv[2] ?? 'inspect';
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const overview = await workbook.inspect({
  kind: 'workbook,sheet,table',
  maxChars: 5000,
  tableMaxRows: 6,
  tableMaxCols: 10,
  tableMaxCellChars: 100,
});
console.log(overview.ndjson);

if (mode === 'inspect') {
  const sheetInfo = await workbook.inspect({ kind: 'sheet', include: 'id,name', maxChars: 3000 });
  console.log(sheetInfo.ndjson);
  for (const sheet of workbook.worksheets.items) {
    const used = sheet.getUsedRange();
    if (!used) continue;
    const preview = await workbook.render({ sheetName: sheet.name, range: used.address, scale: 1, format: 'png' });
    await fs.writeFile(path.join(workDir, `before-${sheet.name.replace(/[^A-Za-z0-9_-]+/g, '_')}.png`), new Uint8Array(await preview.arrayBuffer()));
  }
} else if (mode === 'edit') {
  const plan = JSON.parse(await fs.readFile(path.join(workDir, 'plan.json'), 'utf8'));
  for (const group of plan.groups) {
    const sheet = workbook.worksheets.getItem(group.sheet);
    sheet.getRange(group.range).values = group.values;
  }
  workbook.recalculate();
  for (const check of plan.checks) {
    const inspection = await workbook.inspect({ kind: 'region', sheetId: check.sheet, range: check.range, maxChars: 2500 });
    console.log(inspection.ndjson);
    const preview = await workbook.render({ sheetName: check.sheet, range: check.range, scale: 1, format: 'png' });
    await fs.writeFile(path.join(workDir, check.file), new Uint8Array(await preview.arrayBuffer()));
  }
  const errors = await workbook.inspect({
    kind: 'match',
    searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
    options: { useRegex: true, maxResults: 300 },
    summary: 'final formula error scan',
    maxChars: 5000,
  });
  console.log(errors.ndjson);
  const output = await SpreadsheetFile.exportXlsx(workbook);
  await output.save(path.join(workDir, 'artifact-draft.xlsx'));
  console.log(JSON.stringify({ changed: plan.changes.length, skipped: plan.skipped.length }));
}
