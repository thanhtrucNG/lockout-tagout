from pathlib import Path
from collections import defaultdict, Counter
import json, hashlib, csv
import openpyxl

root = Path(r'C:\Users\Latitude 5410\Downloads\LOTO')
out = Path(__file__).parent
target = root/'LOTO-Odoo-import-prices-blank-and-updating.xlsx'
def text(value):
    return '' if value is None else str(value).strip()

sources = sorted(root.glob('Odoo-export*.xlsx')) + sorted((root/'23.7.4').glob('*.xlsx')) + [root/'Product (product.template).xlsx']
refs, pubs = defaultdict(list), defaultdict(list)
excluded = []
for file in sources:
    wb = openpyxl.load_workbook(file,read_only=True,data_only=False)
    for sheet in wb:
        records = list(sheet.values)
        headers = {text(h):i for i,h in enumerate(records[0])}
        if not all(h in headers for h in ['Name','Internal Reference','Public Reference']):
            continue
        for rownum, values in enumerate(records[1:],2):
            item = {h:text(values[i]) for h,i in headers.items() if h}
            if not item['Name']:
                if any(text(v) for v in values):
                    excluded.append({'file':file.name,'row':rownum,'values':list(values)})
                continue
            evidence = {'file':str(file),'sheet':sheet.title,'row':rownum,'name':item['Name'],'ref':item['Internal Reference'],'public':item['Public Reference']}
            if item['Internal Reference']:
                refs[item['Internal Reference']].append(evidence)
            if item['Public Reference']:
                pubs[item['Public Reference']].append(evidence)
    wb.close()

crosswb = openpyxl.load_workbook(root/'LOTO_Odoo_Import_v2.xlsx',read_only=True,data_only=False)
crossrows = list(crosswb['Cross-reference'].values)
crossheaders = [text(v) for v in crossrows[0]]
cross = {text(row[0]):dict(zip(crossheaders,row)) for row in crossrows[1:] if row[0]}
crosswb.close()

wb = openpyxl.load_workbook(target,read_only=True,data_only=False)
sheet = wb['Sheet1']
assert [c.value for c in sheet[1]][2:4] == ['Internal Reference','Public Reference']
changes,existing = [],[]
for row in sheet.iter_rows(min_row=2):
    ref,pub = text(row[2].value),text(row[3].value)
    assert isinstance(row[2].value,str) and row[2].value == ref, (row[2].coordinate,ref)
    hit = refs.get(ref) or pubs.get(pub)
    if hit:
        kind = 'exact-ref' if refs.get(ref) else 'public-alias'
        existing.append({'cell':row[2].coordinate,'ref':ref,'public':pub,'match':kind,'evidence':hit})
        continue
    source = cross[ref]
    assert source['In Odoo already']=='No (new)',source
    origin = source['Origin of the SKU']
    brand = {'Brady-range SKU':'BRADY','Price-list SKU':'SAFE-D-LOCK'}[origin]
    assert not ref.startswith('HANDYMAN.'),(ref,origin)
    changes.append({'cell':row[2].coordinate,'row':row[2].row,'old':ref,'new':'HANDYMAN.'+brand+'.'+ref,'brand':brand,'origin':origin,'evidence':source})
wb.close()

new_values = [c['new'] for c in changes] + [e['ref'] for e in existing]
assert len(new_values)==858 and len(set(new_values))==858
assert len(existing)==125 and len(changes)==733
assert Counter(c['brand'] for c in changes)=={'BRADY':691,'SAFE-D-LOCK':42}
assert all(c['new'] not in refs for c in changes)
assert len([e for e in existing if e['match']=='public-alias'])==1

groups = []
for c in changes:
    if groups and c['row']==groups[-1]['lastRow']+1:
        groups[-1]['lastRow']=c['row']
        groups[-1]['values'].append([c['new']])
    else:
        groups.append({'firstRow':c['row'],'lastRow':c['row'],'values':[[c['new']]]})
for group in groups:
    group['range']='C'+str(group['firstRow'])+':C'+str(group['lastRow'])
plan={'target':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'sources':[str(p) for p in sources],'excludedAllocationRows':excluded,'changes':changes,'existing':existing,'writeGroups':groups}
(out/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'records':858,'new':len(changes),'existing':len(existing),'byBrand':dict(Counter(c['brand'] for c in changes)),'writeGroups':len(groups),'excludedAllocationRows':len(excluded),'aliases':[{'cell':e['cell'],'ref':e['ref'],'exportedRef':e['evidence'][0]['ref']} for e in existing if e['match']=='public-alias'],'sha256':plan['sha256']}))
