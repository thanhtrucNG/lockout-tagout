import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';

const outDir = path.dirname(fileURLToPath(import.meta.url));
const target = 'C:/Users/Latitude 5410/Downloads/LOTO/LOTO-Odoo-import-prices-blank-and-updating.xlsx';
const mode = process.argv[2] || 'inspect';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(target));
const sheet = wb.worksheets.getItem('Sheet1');
if (mode === 'inspect') {
  console.log((await wb.inspect({kind:'workbook,sheet,table',maxChars:3000,tableMaxRows:3,tableMaxCols:5})).ndjson);
  console.log(wb.help('workbook.render',{include:'index,examples,notes',maxChars:5000}).ndjson);
  const preview = await wb.render({sheetName:'Sheet1',range:'B1:D5',scale:1,format:'png'});
  await fs.writeFile(path.join(outDir,'before.png'), new Uint8Array(await preview.arrayBuffer()));
} else if (mode === 'edit') {
  const plan = JSON.parse(await fs.readFile(path.join(outDir,'plan.json'),'utf8'));
  for (const group of plan.writeGroups) {
    sheet.getRange(group.range).values = group.values;
  }
  wb.recalculate();
  console.log((await wb.inspect({kind:'region',sheetId:'Sheet1',range:'C1:D5',maxChars:2000})).ndjson);
  for (const [name,range] of [['after-brady','C1:D5'],['after-safe-d-lock','C31:D34'],['after-existing','C393:D395']]) {
    const preview = await wb.render({sheetName:'Sheet1',range,scale:1,format:'png'});
    await fs.writeFile(path.join(outDir,name+'.png'),new Uint8Array(await preview.arrayBuffer()));
  }
  const output = await SpreadsheetFile.exportXlsx(wb);
  await output.save(path.join(outDir,'artifact-draft.xlsx'));
  console.log(JSON.stringify({edited:plan.changes.length,preserved:plan.existing.length}));
} else {
  throw new Error('Unknown mode '+mode);
}
