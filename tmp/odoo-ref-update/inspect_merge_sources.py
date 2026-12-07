from pathlib import Path
import csv, json
import openpyxl

root = Path(r'C:\Users\Latitude 5410\Downloads\LOTO')
files = [
    root/'LOTO_and_devices_23.7.4_existing_Odoo_update_prefix.xlsx',
    root/'LOTO_Full_Catalog_Brady_and_SafeD.xlsx',
    root/'LOTO_Odoo_Existing_Comparison.xlsx',
]
for file in files:
    wb = openpyxl.load_workbook(file, read_only=False, data_only=False)
    print(json.dumps({'file':file.name,'sheets':[{'name':s.title,'rows':s.max_row,'cols':s.max_column,'headers':[c.value for c in s[1]],'sample':[[c.value for c in r] for r in s.iter_rows(min_row=2,max_row=min(6,s.max_row))]} for s in wb.worksheets]},ensure_ascii=False,default=str))
    wb.close()

csvfile = root/'Brady_Catalog_All_SKUs.csv'
with csvfile.open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
print(json.dumps({'file':csvfile.name,'headers':list(rows[0]),'rows':len(rows),'sample':rows[:6],'blankSku':sum(not (r.get('Brady SKU / Catalog #') or '').strip() for r in rows),'uniqueSku':len(set((r.get('Brady SKU / Catalog #') or '').strip() for r in rows if (r.get('Brady SKU / Catalog #') or '').strip()))},ensure_ascii=False))
