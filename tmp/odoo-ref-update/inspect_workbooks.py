from pathlib import Path
from collections import Counter
import json, zipfile, re
import openpyxl

root = Path(r'C:\Users\Latitude 5410\Downloads\LOTO')
target = root / 'LOTO-Odoo-import-prices-blank-and-updating.xlsx'
w = openpyxl.load_workbook(target, data_only=False)
s = w['Sheet1']
print(json.dumps({'target':target.name, 'shape':[s.max_row,s.max_column], 'headers':[c.value for c in s[1]], 'colC':str(s.column_dimensions['C']), 'styleC2':str(s['C2'].alignment)}, ensure_ascii=False))
for name in ['LOTO_Odoo_Import_v2.xlsx','Product (product.template).xlsx','23.7.4/23.7.4.10.xlsx']:
    wb = openpyxl.load_workbook(root/name, read_only=True, data_only=False)
    print(json.dumps({'file':name,'sheets':[(ss.title,ss.max_row,ss.max_column) for ss in wb]}, ensure_ascii=False))
    for ss in wb:
        if 'Cross' in ss.title or name != 'LOTO_Odoo_Import_v2.xlsx':
            print(json.dumps({'sheet':ss.title,'rows':[list(r) for r in ss.iter_rows(min_row=1,max_row=min(ss.max_row,30),values_only=True)]},ensure_ascii=False,default=str))
    wb.close()
with zipfile.ZipFile(target) as z:
    xml=z.read('xl/worksheets/sheet1.xml').decode('utf-8')
    print(json.dumps({'parts':z.namelist(),'cells':[re.search(r'<c\b[^>]*\br="'+a+r'"[^>]*>.*?</c>',xml).group(0) for a in ['C2','C32','C394','C758','C859']]}))
