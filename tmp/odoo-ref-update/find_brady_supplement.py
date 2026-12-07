from pathlib import Path
import json, pdfplumber
p=Path(r'C:\Users\Latitude 5410\Downloads\LOTO\LOTO - Other_brand_s_catalogue_and_price_lists\Lockout_Tagout_Catalog_Brady_US_DIGITAL.pdf')
out=[]
with pdfplumber.open(p) as pdf:
    for i,page in enumerate(pdf.pages):
        text=page.extract_text() or ''
        hits=[text.find(code) for code in ('43753','43760','USSC2') if code in text]
        if hits:
            start=max(0,min(hits)-700); end=min(len(text),max(hits)+1600)
            out.append({'page':i+1,'text':text[start:end]})
print(json.dumps(out,ensure_ascii=False))
