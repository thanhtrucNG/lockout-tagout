from pathlib import Path
from collections import Counter, defaultdict
import csv, json, re
import openpyxl
import pdfplumber

root=Path(r'C:\Users\Latitude 5410\Downloads\LOTO')
template=root/'LOTO_and_devices_23.7.4_existing_Odoo_update_prefix.xlsx'
catalog=root/'LOTO_Full_Catalog_Brady_and_SafeD.xlsx'

wb=openpyxl.load_workbook(template,data_only=False,read_only=False)
s=wb['Sheet1']
headers=[c.value for c in s[1]]
rows=[dict(zip(headers,[c.value for c in r])) for r in s.iter_rows(min_row=2) if r[0].value is not None]
dist={h:Counter(str(r.get(h)) for r in rows) for h in ['Producer','Origin','x_studio_delivery_time','Sales Taxes/ID','Is Published']}
refs=[str(r['Internal Reference']).strip() for r in rows]
print(json.dumps({'templateRows':len(rows),'headers':headers,'distributions':{k:v.most_common(8) for k,v in dist.items()},'refPrefixes':Counter(re.split(r'[.]',x)[0] for x in refs).most_common(12),'formulas':sum(c.data_type=='f' for row in s for c in row),'tables':[t.ref for t in s.tables.values()]},ensure_ascii=False,default=str))
wb.close()

with (root/'Brady_Catalog_All_SKUs.csv').open(encoding='utf-8-sig',newline='') as f:
    brady=list(csv.DictReader(f))
dups=defaultdict(list)
for i,r in enumerate(brady,2): dups[r['Brady SKU / Catalog #'].strip()].append({'row':i,'subcategory':r['Subcategory'],'description':r['Description / Notes']})
print(json.dumps({'bradyRows':len(brady),'duplicateSkus':{k:v for k,v in dups.items() if len(v)>1}},ensure_ascii=False))

cwb=openpyxl.load_workbook(catalog,data_only=False,read_only=True)
safe=list(cwb['Safe-D-Lock vs Brady'].values)
safeh=safe[0]
safer=[dict(zip(safeh,r)) for r in safe[1:] if r[2]]
print(json.dumps({'safeRows':len(safer),'models':len(set(str(r['Model']).strip() for r in safer)),'duplicateModels':[m for m,n in Counter(str(r['Model']).strip() for r in safer).items() if n>1],'sample':safer[:5]},ensure_ascii=False,default=str))
cwb.close()

for filename in ['Lockout_Tagout_Catalog_Brady_US_DIGITAL.pdf','Safe-D-Lock PRODUCTS PRICE.pdf']:
    file=root/'LOTO - Other_brand_s_catalogue_and_price_lists'/filename
    with pdfplumber.open(file) as pdf:
        samples=[]
        for page_no in sorted(set([0,min(1,len(pdf.pages)-1),len(pdf.pages)-1])):
            samples.append({'page':page_no+1,'text':(pdf.pages[page_no].extract_text() or '')[:1500]})
        print(json.dumps({'pdf':filename,'pages':len(pdf.pages),'sample':samples},ensure_ascii=False))
