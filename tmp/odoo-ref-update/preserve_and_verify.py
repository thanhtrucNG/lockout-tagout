from pathlib import Path
from collections import Counter
import json, hashlib, re, zipfile, shutil, os
from xml.sax.saxutils import escape
import openpyxl

work = Path(__file__).parent
plan = json.loads((work/'plan.json').read_text(encoding='utf-8'))
target = Path(plan['target'])
assert hashlib.sha256(target.read_bytes()).hexdigest() == plan['sha256'], 'Input changed during editing; stop without overwriting.'
original = work/'original.xlsx'
assert not original.exists(), 'Original backup already exists; stop before another write.'
shutil.copyfile(target,original)
draftwb = openpyxl.load_workbook(work/'artifact-draft.xlsx',read_only=True,data_only=False)
draft = draftwb['Sheet1']
for change in plan['changes']:
    assert draft[change['cell']].value == change['new'], change
for old in plan['existing']:
    assert draft[old['cell']].value == old['ref'], old
draftwb.close()

sheet_part = 'xl/worksheets/sheet1.xml'
with zipfile.ZipFile(original) as zin:
    oldxml = zin.read(sheet_part).decode('utf-8')
    newxml = oldxml
    for change in plan['changes']:
        addr = change['cell']
        pattern = re.compile(r'<c\b(?=[^>]*\br="'+re.escape(addr)+r'")[^>]*>.*?</c>', re.DOTALL)
        match = pattern.search(newxml)
        assert match is not None, addr
        oldcell = match.group(0)
        assert '<f' not in oldcell and 't="s"' in oldcell, oldcell
        attrs = oldcell[:oldcell.index('>')].replace('t="s"','t="inlineStr"')
        newcell = attrs+'><is><t>'+escape(change['new'])+'</t></is></c>'
        newxml, count = pattern.subn(lambda _:newcell,newxml)
        assert count==1,(addr,count)
    # Prove that the only lexical XML changes are the selected C cells.
    old_stripped, new_stripped = oldxml, newxml
    for change in plan['changes']:
        pattern = re.compile(r'<c\b(?=[^>]*\br="'+re.escape(change['cell'])+r'")[^>]*>.*?</c>', re.DOTALL)
        marker = '<edited-cell r="'+change['cell']+'"/>'
        old_stripped = pattern.sub(lambda _:marker,old_stripped)
        new_stripped = pattern.sub(lambda _:marker,new_stripped)
    assert old_stripped==new_stripped
    candidate = work/'verified-candidate.xlsx'
    with zipfile.ZipFile(candidate,'w') as zout:
        zout.comment=zin.comment
        for entry in zin.infolist():
            data = newxml.encode('utf-8') if entry.filename==sheet_part else zin.read(entry.filename)
            zout.writestr(entry,data)

before = openpyxl.load_workbook(original,data_only=False)
after = openpyxl.load_workbook(candidate,data_only=False)
assert before.sheetnames==after.sheetnames==['Sheet1']
changes = {c['cell']:c for c in plan['changes']}
changed, formulas, errors = [], 0, []
bs,asheet = before['Sheet1'],after['Sheet1']
assert (bs.max_row,bs.max_column)==(asheet.max_row,asheet.max_column)==(859,9)
for row in bs:
    for b in row:
        a = asheet[b.coordinate]
        assert b._style==a._style,(b.coordinate,'style')
        assert b.number_format==a.number_format,(b.coordinate,'numberFormat')
        assert b.hyperlink==a.hyperlink,(b.coordinate,'hyperlink')
        assert b.comment==a.comment,(b.coordinate,'comment')
        if b.coordinate in changes:
            assert b.value==changes[b.coordinate]['old'] and a.value==changes[b.coordinate]['new']
            assert a.data_type=='s'
            changed.append(b.coordinate)
        else:
            assert b.value==a.value and b.data_type==a.data_type,(b.coordinate,b.value,a.value)
        if a.data_type=='f':
            formulas+=1
        if a.data_type=='e':
            errors.append(a.coordinate)
assert len(changed)==733 and formulas==858 and not errors
assert len(set(asheet.cell(r,3).value for r in range(2,860)))==858
assert all(asheet[e['cell']].value==e['ref'] for e in plan['existing'])
assert asheet['C2'].value=='HANDYMAN.BRADY.177438'
assert asheet['C32'].value=='HANDYMAN.SAFE-D-LOCK.V-CL6'
assert asheet['C394'].value=='SDPL-RED-38ST-KD'
assert asheet['C859'].value=='HANDYMAN.65564'
before.close();after.close()

with zipfile.ZipFile(original) as beforezip, zipfile.ZipFile(candidate) as afterzip:
    assert beforezip.namelist()==afterzip.namelist()
    parts_changed = [p for p in beforezip.namelist() if beforezip.read(p)!=afterzip.read(p)]
    assert parts_changed==[sheet_part],parts_changed
    assert afterzip.testzip() is None

# Publish the verified cell-only edit directly to the requested attachment.
assert hashlib.sha256(target.read_bytes()).hexdigest() == plan['sha256']
os.replace(candidate,target)
result={'file':str(target),'newReferencesUpdated':len(changed),'existingReferencesPreserved':len(plan['existing']),'bySource':dict(Counter(c['brand'] for c in plan['changes'])),'otherCellsUnchanged':859*9-len(changed),'formulasPreserved':formulas,'formattingAndMetadataPreserved':True,'packagePartsChanged':parts_changed,'uniqueReferences':858,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
(work/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
