from pathlib import Path
from collections import Counter
import hashlib, json, re, zipfile
import openpyxl

target = Path(r'C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_existing_Odoo_update.xlsx')
out = Path(__file__).parent
wb = openpyxl.load_workbook(target, read_only=False, data_only=False)

changes, skipped, blanks = [], [], []
for sheet in wb.worksheets:
    headers = {str(cell.value).strip(): cell.column for cell in sheet[1] if cell.value is not None}
    assert 'Name' in headers, (sheet.title, list(headers))
    name_col = headers['Name']
    for row in range(2, sheet.max_row + 1):
        cell = sheet.cell(row, name_col)
        value = cell.value
        if value is None or str(value).strip() == '':
            blanks.append({'sheet': sheet.title, 'cell': cell.coordinate, 'value': value})
        elif re.match(r'^\s*Handyman\b', str(value), flags=re.IGNORECASE):
            skipped.append({'sheet': sheet.title, 'cell': cell.coordinate, 'value': value})
        else:
            assert cell.data_type != 'f', (sheet.title, cell.coordinate, value)
            changes.append({'sheet': sheet.title, 'cell': cell.coordinate, 'old': value, 'new': 'Handyman ' + str(value)})

groups = []
for change in changes:
    row = int(re.search(r'\d+$', change['cell']).group())
    col = re.match(r'[A-Z]+', change['cell']).group()
    if groups and groups[-1]['sheet'] == change['sheet'] and groups[-1]['col'] == col and row == groups[-1]['lastRow'] + 1:
        groups[-1]['lastRow'] = row
        groups[-1]['values'].append([change['new']])
    else:
        groups.append({'sheet': change['sheet'], 'col': col, 'firstRow': row, 'lastRow': row, 'values': [[change['new']]]})
for group in groups:
    group['range'] = f"{group['col']}{group['firstRow']}:{group['col']}{group['lastRow']}"

checks = []
if changes:
    rows = [int(re.search(r'\d+$', c['cell']).group()) for c in changes]
    for index, row in enumerate([min(rows), rows[len(rows)//2], max(rows)]):
        checks.append({'sheet': changes[0]['sheet'], 'range': f'A{max(1,row-1)}:D{min(wb[changes[0]["sheet"]].max_row,row+1)}', 'file': f'names-after-{index+1}.png'})

with zipfile.ZipFile(target) as z:
    package = {'parts': z.namelist(), 'sheetXml': [p for p in z.namelist() if p.startswith('xl/worksheets/sheet') and p.endswith('.xml')]}

plan = {
    'target': str(target),
    'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
    'sheets': wb.sheetnames,
    'changes': changes,
    'skipped': skipped,
    'blanks': blanks,
    'groups': groups,
    'checks': checks,
    'package': package,
}
(out/'names-plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({
    'sheets': wb.sheetnames,
    'rows': {s.title: s.max_row for s in wb.worksheets},
    'changed': len(changes),
    'alreadyHandyman': len(skipped),
    'blankNames': len(blanks),
    'groups': len(groups),
    'examplesChanged': changes[:5],
    'examplesSkipped': skipped[:5],
    'sha256': plan['sha256'],
}, ensure_ascii=False))
wb.close()
