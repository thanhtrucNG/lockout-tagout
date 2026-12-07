import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const workDir = path.dirname(fileURLToPath(import.meta.url));
const workbookPath = 'C:/Users/Latitude 5410/Downloads/LOTO/LOTO_and_devices_23.7.4_full_catalog.xlsx';
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const sheet = workbook.worksheets.getItem('Sheet1');
const review = workbook.worksheets.getItem('Merge review');

const names = new Map([
  ['HANDYMAN.BRADY.149280', 'Handyman 0.56 in. Block Fuse Lockout - Fits 0.56 in. Fuse Blocks - Qty. 2'],
  ['HANDYMAN.BRADY.149281', 'Handyman 0.56 in. Block Fuse Lockout - Fits 0.56 in. Fuse Blocks - Qty. 50'],
  ['HANDYMAN.BRADY.149282', 'Handyman USSC2 Modular Fuse Lockout - Fits USSC2 Modular Blocks - Qty. 2'],
  ['HANDYMAN.BRADY.149283', 'Handyman USSC2 Modular Fuse Lockout - Fits USSC2 Modular Blocks - Qty. 50'],
  ['HANDYMAN.BRADY.149284', 'Handyman GE NEC Fuse Lockout - Fits GE, NEC Fuse Blocks - Qty. 2'],
  ['HANDYMAN.BRADY.149285', 'Handyman GE NEC Fuse Lockout - Fits GE, NEC Fuse Blocks - Qty. 50'],
  ['HANDYMAN.BRADY.149278', 'Handyman Terminal Block Lockout - Fits Multiple Terminal Blocks - Qty. 2'],
  ['HANDYMAN.BRADY.149279', 'Handyman Terminal Block Lockout - Fits Multiple Terminal Blocks - Qty. 50'],
]);

const allRefs = (await workbook.inspect({
  kind: 'region', sheetId: 'Sheet1', range: 'C2:C1009', maxChars: 250000,
})).ndjson;
const parsed = JSON.parse(allRefs);
const refs = parsed.preview ?? parsed.values ?? [];

// Inspect returns a truncated preview for large regions, so write names by the
// verified source rows. The preflight script checked each reference at these rows.
const nameRows = new Map([
  [708, 'HANDYMAN.BRADY.149280'], [709, 'HANDYMAN.BRADY.149281'],
  [710, 'HANDYMAN.BRADY.149282'], [711, 'HANDYMAN.BRADY.149283'],
  [712, 'HANDYMAN.BRADY.149284'], [713, 'HANDYMAN.BRADY.149285'],
  [714, 'HANDYMAN.BRADY.149278'], [715, 'HANDYMAN.BRADY.149279'],
]);
for (const [row, ref] of nameRows) {
  sheet.getRange(`B${row}`).values = [[names.get(ref)]];
}

// Remove the three approved possible-overlap source rows, bottom-up, while
// retaining each existing Odoo product that represents the same generic item.
let lastRow = 1009;
for (const row of [986, 978, 971]) {
  sheet.getRange(`A${row}:P${lastRow - 1}`).copyFrom(
    sheet.getRange(`A${row + 1}:P${lastRow}`), 'all'
  );
  sheet.getRange(`A${lastRow}:P${lastRow}`).clear({applyTo: 'all'});
  lastRow -= 1;
}

// Keep the review sheet as an audit trail and record the approved outcome.
for (const row of [11, 12, 13]) {
  review.getRange(`A${row}`).values = [['REMOVED POSSIBLE OVERLAP']];
  review.getRange(`I${row}`).values = [[
    'Removed from Sheet1 after user confirmation; existing Odoo product retained.'
  ]];
  review.getRange(`A${row}:I${row}`).format.fill = '#D9EAD3';
}

workbook.recalculate();
for (const [name, sheetName, range] of [
  ['renamed-fuse-products', 'Sheet1', 'B706:D717'],
  ['overlap-removal-tail', 'Sheet1', 'B962:O1009'],
  ['overlap-review', 'Merge review', 'A1:I13'],
]) {
  console.log((await workbook.inspect({kind: 'region', sheetId: sheetName, range, maxChars: 9000})).ndjson);
  const image = await workbook.render({sheetName, range, scale: 1, format: 'png'});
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
await output.save(workbookPath);
console.log(JSON.stringify({workbookPath, renamed: names.size, removedPossibleOverlaps: 3, productRows: 1005}));
