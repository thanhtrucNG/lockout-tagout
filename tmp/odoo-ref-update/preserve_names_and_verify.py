from pathlib import Path
import hashlib, json, os, re, shutil, zipfile
from xml.sax.saxutils import escape
import openpyxl

work = Path(__file__).parent
plan = json.loads((work/'names-plan.json').read_text(encoding='utf-8'))
target = Path(plan['target'])
original = work/'names-original.xlsx'
candidate = work/'names-verified-candidate.xlsx'
draft = work/'names-artifact-draft.xlsx'

assert hashlib.sha256(target.read_bytes()).hexdigest() == plan['sha256'], 'Input workbook changed after inspection.'
assert not original.exists(), 'Names backup already exists; refusing to overwrite it.'
shutil.copyfile(target, original)

draft_wb = openpyxl.load_workbook(draft, data_only=False)
for change in plan['changes']:
    assert draft_wb[change['sheet']][change['cell']].value == change['new'], change
for skipped in plan['skipped']:
    assert draft_wb[skipped['sheet']][skipped['cell']].value == skipped['value'], skipped
draft_wb.close()

sheet_part = 'xl/worksheets/sheet1.xml'
with zipfile.ZipFile(original) as zin:
    old_xml = zin.read(sheet_part).decode('utf-8')
    new_xml = old_xml
    for change in plan['changes']:
        address = change['cell']
        pattern = re.compile(r'<c\b(?=[^>]*\br="'+re.escape(address)+r'")[^>]*>.*?</c>', re.DOTALL)
        match = pattern.search(new_xml)
        assert match is not None, address
        old_cell = match.group(0)
        assert '<f' not in old_cell, (address, old_cell)
        attrs = old_cell[:old_cell.index('>')]
        if ' t="s"' in attrs:
            attrs = attrs.replace(' t="s"', ' t="inlineStr"')
        elif ' t="inlineStr"' not in attrs:
            attrs += ' t="inlineStr"'
        new_cell = attrs + '><is><t>' + escape(change['new']) + '</t></is></c>'
        new_xml, count = pattern.subn(lambda _: new_cell, new_xml)
        assert count == 1, (address, count)

    normalized_old, normalized_new = old_xml, new_xml
    for change in plan['changes']:
        pattern = re.compile(r'<c\b(?=[^>]*\br="'+re.escape(change['cell'])+r'")[^>]*>.*?</c>', re.DOTALL)
        marker = '<edited-name r="'+change['cell']+'"/>'
        normalized_old = pattern.sub(lambda _: marker, normalized_old)
        normalized_new = pattern.sub(lambda _: marker, normalized_new)
    assert normalized_old == normalized_new

    with zipfile.ZipFile(candidate, 'w') as zout:
        zout.comment = zin.comment
        for entry in zin.infolist():
            data = new_xml.encode('utf-8') if entry.filename == sheet_part else zin.read(entry.filename)
            zout.writestr(entry, data)

before = openpyxl.load_workbook(original, data_only=False)
after = openpyxl.load_workbook(candidate, data_only=False)
assert before.sheetnames == after.sheetnames == plan['sheets']
expected = {(c['sheet'], c['cell']): c for c in plan['changes']}
changed = []
formula_count = 0
error_cells = []
total_cells = 0
for sheet_name in before.sheetnames:
    bs, a = before[sheet_name], after[sheet_name]
    assert (bs.max_row, bs.max_column) == (a.max_row, a.max_column)
    for row in bs.iter_rows():
        for b in row:
            total_cells += 1
            c = a[b.coordinate]
            key = (sheet_name, b.coordinate)
            assert b._style == c._style, (sheet_name, b.coordinate, 'style')
            assert b.number_format == c.number_format, (sheet_name, b.coordinate, 'format')
            assert b.comment == c.comment, (sheet_name, b.coordinate, 'comment')
            assert b.hyperlink == c.hyperlink, (sheet_name, b.coordinate, 'hyperlink')
            if key in expected:
                item = expected[key]
                assert b.value == item['old'] and c.value == item['new']
                changed.append(key)
            else:
                assert b.value == c.value and b.data_type == c.data_type, (sheet_name, b.coordinate, b.value, c.value)
            if c.data_type == 'f': formula_count += 1
            if c.data_type == 'e': error_cells.append((sheet_name, c.coordinate))

assert len(changed) == 63
assert not error_cells
names = [after['Sheet1'].cell(row, 2).value for row in range(2, after['Sheet1'].max_row + 1)]
assert len(names) == 227 and all(isinstance(n, str) and re.match(r'^\s*Handyman\b', n, flags=re.IGNORECASE) for n in names)
assert all(after[x['sheet']][x['cell']].value == x['value'] for x in plan['skipped'])
before.close(); after.close()

with zipfile.ZipFile(original) as bz, zipfile.ZipFile(candidate) as az:
    assert bz.namelist() == az.namelist()
    changed_parts = [p for p in bz.namelist() if bz.read(p) != az.read(p)]
    assert changed_parts == [sheet_part], changed_parts
    assert az.testzip() is None

assert hashlib.sha256(target.read_bytes()).hexdigest() == plan['sha256']
os.replace(candidate, target)
result = {
    'file': str(target),
    'productRows': 227,
    'namesUpdated': len(changed),
    'existingHandymanNamesPreserved': len(plan['skipped']),
    'blankNames': len(plan['blanks']),
    'allNamesStartWithHandyman': True,
    'otherCellsUnchanged': total_cells - len(changed),
    'formulasPreserved': formula_count,
    'formattingAndMetadataPreserved': True,
    'packagePartsChanged': changed_parts,
    'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
}
(work/'names-verification.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result))
