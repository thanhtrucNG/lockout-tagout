from pathlib import Path
from collections import Counter, defaultdict
import csv, json, re
import openpyxl

root=Path(r'C:\Users\Latitude 5410\Downloads\LOTO')
template=root/'LOTO_and_devices_23.7.4_existing_Odoo_update_prefix.xlsx'
catalog=root/'LOTO_Full_Catalog_Brady_and_SafeD.xlsx'

with (root/'Brady_Catalog_All_SKUs.csv').open(encoding='utf-8-sig',newline='') as f: brady=list(csv.DictReader(f))
bset={r['Brady SKU / Catalog #'].strip() for r in brady}
cwb=openpyxl.load_workbook(catalog,read_only=True,data_only=True)
safe=list(cwb['Safe-D-Lock vs Brady'].values); sh=safe[0]; safer=[dict(zip(sh,r)) for r in safe[1:] if r[2]]; sset={str(r['Model']).strip() for r in safer}
cwb.close()

wb=openpyxl.load_workbook(template,read_only=True,data_only=False); ws=wb['Sheet1']; h=[c.value for c in ws[1]]; existing=[dict(zip(h,row)) for row in ws.iter_rows(min_row=2,values_only=True)]
def candidates(ref,name):
    ref=str(ref or '').strip(); name=str(name or '')
    out={ref}
    for p in ['HANDYMAN.BRADY.','BRADY.','Brady.','Brandy.','HANDYMAN.SAFE-D-LOCK.','HANDYMAN.SAFEDLOCK.','HANDYMAN.']:
        if ref.startswith(p): out.add(ref[len(p):])
    tokens=set(re.findall(r'[A-Za-z0-9]+(?:[-./][A-Za-z0-9]+)*',name))
    out.update(tokens & (bset|sset))
    return out
matches=[]
for i,r in enumerate(existing,2):
    cs=candidates(r['Internal Reference'],r['Name'])
    bm=sorted(cs & bset); sm=sorted(cs & sset)
    if bm or sm: matches.append({'row':i,'ref':r['Internal Reference'],'name':r['Name'],'brady':bm,'safe':sm,'public':r['Public Reference']})
print(json.dumps({'existingRows':len(existing),'sourceMatches':matches,'bradyMatchCount':sum(bool(x['brady']) for x in matches),'safeMatchCount':sum(bool(x['safe']) for x in matches)},ensure_ascii=False))

pubs=defaultdict(list); refs=defaultdict(list)
for i,r in enumerate(existing,2): pubs[str(r['Public Reference']).strip()].append(i); refs[str(r['Internal Reference']).strip()].append(i)
print(json.dumps({'duplicatePublicRefs':{k:v for k,v in pubs.items() if k and len(v)>1},'duplicateInternalRefs':{k:v for k,v in refs.items() if k and len(v)>1}},ensure_ascii=False))

owb=openpyxl.load_workbook(root/'Official Product Category including ID.xlsx',read_only=True,data_only=True)
for s in owb:
    vals=list(s.values); headers=[str(v or '').strip() for v in vals[0]]
    if 'Name' not in headers or 'ID' not in headers: continue
    hi={k:i for i,k in enumerate(headers)}
    relevant=[]
    for row in vals[1:]:
        name=str(row[hi['Name']] or '').strip()
        if name.startswith('23.7.4') or name.startswith('23.2.8'):
            relevant.append({'name':name,'id':row[hi['ID']]})
    print(json.dumps({'officialSheet':s.title,'relevant':relevant},ensure_ascii=False))
owb.close(); wb.close()
