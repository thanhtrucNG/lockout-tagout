import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const workDir = path.dirname(fileURLToPath(import.meta.url));
const plan = JSON.parse(await fs.readFile(path.join(workDir, 'full-merge-plan.json'), 'utf8'));
const mode = process.argv[2] ?? 'inspect';
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(plan.template));
const sheet = workbook.worksheets.getItem('Sheet1');

console.log((await workbook.inspect({kind:'workbook,sheet,table',maxChars:5000,tableMaxRows:6,tableMaxCols:15,tableMaxCellChars:100})).ndjson);

if (mode === 'inspect') {
  for (const [name,range] of [['top','A1:O10'],['middle','A105:O115'],['bottom','A219:O228']]) {
    const preview = await workbook.render({sheetName:'Sheet1',range,scale:1,format:'png'});
    await fs.writeFile(path.join(workDir,`merge-before-${name}.png`),new Uint8Array(await preview.arrayBuffer()));
  }
} else if (mode === 'edit') {
  const firstRow = plan.existingRows + 2;
  const lastRow = plan.existingRows + plan.newRows.length + 1;
  const styleSource = sheet.getRange(`A${plan.styleRow}:O${plan.styleRow}`);
  for (let row=firstRow; row<=lastRow; row++) {
    sheet.getRange(`A${row}:O${row}`).copyFrom(styleSource,'all');
  }
  sheet.getRange(`A${firstRow}:N${lastRow}`).values = plan.newRows.map(row=>row.slice(0,14));
  sheet.getRange(`O${firstRow}:O${lastRow}`).formulas = plan.newRows.map(()=>['=TRUE()']);

  const review = workbook.worksheets.add('Merge review');
  review.getRange('A1:I1').values = [plan.reviewHeaders];
  if (plan.reviewRows.length) review.getRange(`A2:I${plan.reviewRows.length+1}`).values = plan.reviewRows;
  review.getRange(`A1:I${plan.reviewRows.length+1}`).format.font = {name:'Arial',size:10,color:'#1F1F1F'};
  review.getRange('A1:I1').format = {fill:'#5B2D90',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},horizontalAlignment:'center',verticalAlignment:'center',wrapText:true};
  review.getRange(`A2:I${plan.reviewRows.length+1}`).format = {verticalAlignment:'top',wrapText:true};
  review.getRange(`A1:I${plan.reviewRows.length+1}`).format.borders = {preset:'all',style:'thin',color:'#D9D9D9'};
  review.getRange(`A2:A${plan.reviewRows.length+1}`).format.font = {name:'Arial',size:10,bold:true,color:'#1F1F1F'};
  for (let i=0;i<plan.reviewRows.length;i++) {
    const status=plan.reviewRows[i][0];
    const fill=status==='EXACT OVERLAP'?'#F4CCCC':status==='POSSIBLE OVERLAP'?'#FFF2CC':status==='SOURCE SKU CONFLICT'?'#FCE5CD':'#E7E6E6';
    review.getRange(`A${i+2}:I${i+2}`).format.fill=fill;
  }
  const widths=[22,14,20,38,70,34,58,20,72];
  widths.forEach((width,index)=>review.getRangeByIndexes(0,index,plan.reviewRows.length+1,1).format.columnWidth=width);
  review.freezePanes.freezeRows(1);
  review.showGridLines=false;

  workbook.recalculate();
  const checks=[
    ['first-new','Sheet1',`A${firstRow-2}:O${firstRow+4}`],
    ['last-new','Sheet1',`A${lastRow-4}:O${lastRow}`],
    ['review','Merge review',`A1:I${plan.reviewRows.length+1}`],
  ];
  for (const [name,sheetName,range] of checks) {
    console.log((await workbook.inspect({kind:'region',sheetId:sheetName,range,maxChars:4500})).ndjson);
    const preview=await workbook.render({sheetName,range,scale:1,format:'png'});
    await fs.writeFile(path.join(workDir,`merge-after-${name}.png`),new Uint8Array(await preview.arrayBuffer()));
  }
  console.log((await workbook.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:300},summary:'final formula error scan',maxChars:5000})).ndjson);
  const output=await SpreadsheetFile.exportXlsx(workbook);
  await output.save(plan.output);
  console.log(JSON.stringify({output:plan.output,...plan.summary}));
}
