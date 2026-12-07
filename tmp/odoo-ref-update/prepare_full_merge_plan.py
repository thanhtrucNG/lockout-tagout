from pathlib import Path
from collections import Counter, defaultdict
import csv, hashlib, json, re
import openpyxl

root = Path(r'C:\Users\Latitude 5410\Downloads\LOTO')
work = Path(__file__).parent
template = root/'LOTO_and_devices_23.7.4_existing_Odoo_update_prefix.xlsx'
structured_catalog = root/'LOTO_Full_Catalog_Brady_and_SafeD.xlsx'
old_import = work/'artifact-draft.xlsx'

def clean(value):
    return re.sub(r'\s+', ' ', str(value or '')).strip()

def normalize_name(value):
    value = re.sub(r'^handyman\s+', '', clean(value), flags=re.I)
    return re.sub(r'[^a-z0-9]+', ' ', value.lower()).strip()

wb = openpyxl.load_workbook(template, read_only=False, data_only=False)
sheet = wb['Sheet1']
headers = [c.value for c in sheet[1]][:15]
assert headers == ['ID','Name','Internal Reference','Public Reference','Cost','Sales Price','Sales Taxes/ID','Producer','Origin','x_studio_delivery_time','Description','eCommerce Description','Product Category/ID','Image','Is Published']
existing = [dict(zip(headers, [c.value for c in row[:15]])) for row in sheet.iter_rows(min_row=2) if row[0].value is not None]
existing_refs = {clean(r['Internal Reference']) for r in existing}
existing_pubs = {clean(r['Public Reference']): clean(r['Internal Reference']) for r in existing if clean(r['Public Reference'])}
assert len(existing_refs) == len(existing) and len(existing_pubs) == len(existing)
existing_names = defaultdict(list)
for row in existing:
    existing_names[normalize_name(row['Name'])].append(row)

style_patterns = Counter(tuple(c.style_id for c in sheet[row][:15]) for row in range(2, sheet.max_row+1))
dominant_style, dominant_count = style_patterns.most_common(1)[0]
style_row = next(row for row in range(2, sheet.max_row+1) if tuple(c.style_id for c in sheet[row][:15]) == dominant_style)

official_wb = openpyxl.load_workbook(root/'Official Product Category including ID.xlsx', read_only=True, data_only=True)
official = {}
for osheet in official_wb:
    values = list(osheet.values)
    if not values: continue
    oh = {clean(v): i for i,v in enumerate(values[0])}
    if 'Name' not in oh or 'ID' not in oh: continue
    for row in values[1:]:
        name, oid = clean(row[oh['Name']]), clean(row[oh['ID']])
        match = re.match(r'^([\d.]+)\s+', name)
        if match: official[match.group(1)] = {'id':oid,'name':name}
official_wb.close()
for required in ['23.2.8','23.7.4.1','23.7.4.2','23.7.4.3','23.7.4.4','23.7.4.5','23.7.4.6','23.7.4.7','23.7.4.8','23.7.4.9','23.7.4.10','23.7.4.11','23.7.4.12','23.7.8.5']:
    assert required in official, required

with (root/'Brady_Catalog_All_SKUs.csv').open(encoding='utf-8-sig', newline='') as stream:
    brady = list(csv.DictReader(stream))
brady += [
    {'Brady Category':'Confined Space Covers','Subcategory':'Covers & Signs','Brady SKU / Catalog #':'43753','Description / Notes':'DANGER Confined Space Entry Can Be Fatal Follow All Confined Space Entry Procedures Sign 21" x 30"'},
    {'Brady Category':'Confined Space Covers','Subcategory':'Covers & Signs','Brady SKU / Catalog #':'43760','Description / Notes':'CAUTION Confined Space Do Not Enter Without Obtaining Permit Sign 21" x 30"'},
]

catalog_wb = openpyxl.load_workbook(structured_catalog, read_only=True, data_only=True)
safe_values = list(catalog_wb['Safe-D-Lock vs Brady'].values)
safe_headers = list(safe_values[0])
safe = [dict(zip(safe_headers,row)) for row in safe_values[1:] if clean(row[2])]
catalog_wb.close()
assert len(safe) == 58 and len({clean(r['Model']) for r in safe}) == 58

old_map = {}
if old_import.exists():
    old_wb = openpyxl.load_workbook(old_import, read_only=True, data_only=False)
    old_sheet = old_wb['Sheet1']
    old_headers = [c.value for c in old_sheet[1]]
    for row in old_sheet.iter_rows(min_row=2, values_only=True):
        item = dict(zip(old_headers,row))
        ref = clean(item.get('Internal Reference'))
        if ref: old_map[ref] = {'public':clean(item.get('Public Reference')),'categoryId':clean(item.get('Product Category/ID'))}
    old_wb.close()

def category_code(source, category, family, subcategory, description):
    text = ' '.join([clean(category), clean(family), clean(subcategory), clean(description)]).lower()
    if category == 'Lockout Padlocks':
        return '23.7.4.4' if family == 'Padlock Labels' else '23.7.4.8'
    if category == 'Group Lockout':
        return '23.7.4.7' if family == 'Group Lockout Hasps' else '23.7.4.3'
    if category == 'Kits & Stations':
        if family == 'LOTO Kits': return '23.7.4.11'
        if any(word in text for word in [' bag',' pouch','cinch']): return '23.7.4.6'
        return '23.7.4.5'
    if category == 'Devices - Cable': return '23.7.4.1'
    if category == 'Devices - Valve': return '23.7.4.12'
    if category == 'Devices - Electrical': return '23.7.4.2'
    if category == 'Devices - Fuse & Terminal': return '23.7.4.2'
    if category == 'Devices - Plug & Vehicle':
        return '23.7.4.10' if 'gladhand' in text or 'glad hand' in text else '23.7.4.2'
    if category == 'Devices - Covers & Gas/Air':
        return '23.7.4.10' if family == 'Pneumatic, Gas Cylinder & Regulator Lockouts' else '23.7.4.2'
    if category == 'Confined Space Covers':
        return '23.7.8.5' if ' sign ' in ' '+text+' ' else '23.2.8'
    if category == 'Lockout Tags': return '23.7.4.9'
    raise AssertionError((source,category,family,subcategory,description))

def direct_source_ref(ref, source):
    prefixes = ['HANDYMAN.BRADY.','BRADY.','Brady.','Brandy.'] if source == 'Brady' else ['HANDYMAN.SAFE-D-LOCK.','HANDYMAN.SAFEDLOCK.']
    for prefix in prefixes:
        if ref.startswith(prefix): return ref[len(prefix):]
    return None

brady_skus = {clean(r['Brady SKU / Catalog #']) for r in brady}
safe_models = {clean(r['Model']) for r in safe}
existing_brady = {}
existing_safe = {}
for row in existing:
    ref = clean(row['Internal Reference'])
    b = direct_source_ref(ref,'Brady')
    sref = direct_source_ref(ref,'Safe-D-Lock')
    if b in brady_skus: existing_brady[b] = row
    if sref in safe_models: existing_safe[sref] = row

review = []
source_rows = []
sku_counts = Counter(clean(r['Brady SKU / Catalog #']) for r in brady)
for row in brady:
    sku = clean(row['Brady SKU / Catalog #'])
    description = clean(row['Description / Notes'])
    if sku == 'USSC2':
        review.append({'status':'SOURCE HEADING EXCLUDED','source':'Brady','sourceSku':sku,'assignedRef':'','sourceDescription':description,'existingRef':'','existingName':'','publicRef':'','action':'Not added: catalogue family heading; orderable SKUs are 149282 and 149283.'})
        continue
    if sku in existing_brady:
        old = existing_brady[sku]
        review.append({'status':'EXACT OVERLAP','source':'Brady','sourceSku':sku,'assignedRef':'','sourceDescription':description,'existingRef':clean(old['Internal Reference']),'existingName':clean(old['Name']),'publicRef':clean(old['Public Reference']),'action':'Kept existing Odoo row; Brady source row not added.'})
        continue
    variant = ''
    if sku_counts[sku] > 1:
        match = re.match(r'^([A-Za-z]+-\d+)', description)
        assert match, (sku,description)
        variant = match.group(1).upper()
    ref = f'HANDYMAN.BRADY.{sku}' + (f'.{variant}' if variant else '')
    if variant:
        review.append({'status':'SOURCE SKU CONFLICT','source':'Brady','sourceSku':sku,'assignedRef':ref,'sourceDescription':description,'existingRef':'','existingName':'','publicRef':'','action':'Kept as a distinct variant; derived import reference includes the catalogue variant code. Verify Brady catalogue number before import.'})
    source_rows.append({'source':'Brady','sourceCode':sku,'ref':ref,'category':clean(row['Brady Category']),'family':clean(row['Subcategory']),'subcategory':clean(row['Subcategory']),'description':description})

for row in safe:
    model = clean(row['Model']); description = clean(row['Description'])
    if model in existing_safe:
        old = existing_safe[model]
        review.append({'status':'EXACT OVERLAP','source':'Safe-D-Lock','sourceSku':model,'assignedRef':'','sourceDescription':description,'existingRef':clean(old['Internal Reference']),'existingName':clean(old['Name']),'publicRef':clean(old['Public Reference']),'action':'Kept existing Odoo row; Safe-D-Lock source row not added.'})
        continue
    ref = f'HANDYMAN.SAFE-D-LOCK.{model}'
    source_rows.append({'source':'Safe-D-Lock','sourceCode':model,'ref':ref,'category':clean(row['Category']),'family':clean(row['Product Family']),'subcategory':clean(row['Product Family']),'description':description})
    possible = existing_names.get(normalize_name(description), [])
    for old in possible:
        review.append({'status':'POSSIBLE OVERLAP','source':'Safe-D-Lock','sourceSku':model,'assignedRef':ref,'sourceDescription':description,'existingRef':clean(old['Internal Reference']),'existingName':clean(old['Name']),'publicRef':clean(old['Public Reference']),'action':'Kept as a unique model because specifications/source SKU differ; review before import.'})

for row in source_rows:
    row['categoryCode'] = category_code(row['source'],row['category'],row['family'],row['subcategory'],row['description'])
    row['categoryId'] = official[row['categoryCode']]['id']

all_candidate_refs = [r['ref'] for r in source_rows]
assert len(all_candidate_refs) == len(set(all_candidate_refs))
assert not (set(all_candidate_refs) & existing_refs)

assigned_pubs = set(existing_pubs)
max_seq = defaultdict(int)
for pub in assigned_pubs:
    match = re.match(r'^(.*)\.(\d+)$', pub)
    if match: max_seq[match.group(1)] = max(max_seq[match.group(1)], int(match.group(2)))

pending = []
for row in source_rows:
    old = old_map.get(row['ref'])
    if old and old['public'] and old['public'] not in assigned_pubs:
        row['public'] = old['public']
        if old['categoryId']:
            row['categoryId'] = old['categoryId']
        assigned_pubs.add(row['public'])
        match = re.match(r'^(.*)\.(\d+)$', row['public'])
        if match: max_seq[match.group(1)] = max(max_seq[match.group(1)], int(match.group(2)))
    else:
        pending.append(row)

for row in pending:
    code = row['categoryCode']
    max_seq[code] += 1
    row['public'] = f'{code}.{max_seq[code]}'
    assert row['public'] not in assigned_pubs
    assigned_pubs.add(row['public'])

base_names = Counter(normalize_name('Handyman '+r['description']) for r in source_rows)
existing_name_keys = set(existing_names)
for row in source_rows:
    base = 'Handyman ' + row['description']
    key = normalize_name(base)
    row['name'] = base if base_names[key] == 1 and key not in existing_name_keys else f"{base} ({row['sourceCode']})"

tax = Counter(clean(r['Sales Taxes/ID']) for r in existing if clean(r['Sales Taxes/ID'])).most_common(1)[0][0]
new_rows = []
for row in source_rows:
    new_rows.append([
        '', row['name'], row['ref'], row['public'], '', '', tax, 'Handyman', 'China', '2-4 weeks',
        row['description'], row['description'], row['categoryId'], '', None,
    ])

all_refs = list(existing_refs) + [r[2] for r in new_rows]
all_pubs = list(existing_pubs) + [r[3] for r in new_rows]
assert len(all_refs) == len(set(all_refs))
assert len(all_pubs) == len(set(all_pubs))
assert len(existing) == 227
assert len([r for r in review if r['status']=='EXACT OVERLAP']) == 6
assert len(source_rows) == 781

review_headers = ['Status','Source','Source SKU / Model','Assigned Internal Reference','Source Description','Existing Odoo Internal Reference','Existing Odoo Name','Existing Public Reference','Action']
review_rows = [[r[k] for k in ['status','source','sourceSku','assignedRef','sourceDescription','existingRef','existingName','publicRef','action']] for r in review]
summary = {
    'existingRows':len(existing),
    'newRows':len(new_rows),
    'finalRows':len(existing)+len(new_rows),
    'bradySourceRows':len(brady),
    'safeDSourceRows':len(safe),
    'exactOverlaps':len([r for r in review if r['status']=='EXACT OVERLAP']),
    'possibleOverlaps':len([r for r in review if r['status']=='POSSIBLE OVERLAP']),
    'sourceSkuConflicts':len([r for r in review if r['status']=='SOURCE SKU CONFLICT']),
    'sourceHeadingsExcluded':len([r for r in review if r['status']=='SOURCE HEADING EXCLUDED']),
    'oldMappingsReused':len(source_rows)-len(pending),
    'newMappingsAllocated':len(pending),
    'styleRow':style_row,
    'dominantStyleRows':dominant_count,
    'newBySource':dict(Counter(r['source'] for r in source_rows)),
    'newByCategory':dict(sorted(Counter(r['categoryCode'] for r in source_rows).items())),
}
plan = {
    'template':str(template),
    'templateSha256':hashlib.sha256(template.read_bytes()).hexdigest(),
    'output':str(root/'LOTO_and_devices_23.7.4_full_catalog.xlsx'),
    'headers':headers,
    'existingRows':len(existing),
    'styleRow':style_row,
    'newRows':new_rows,
    'newMeta':source_rows,
    'reviewHeaders':review_headers,
    'reviewRows':review_rows,
    'summary':summary,
}
(work/'full-merge-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))
print(json.dumps({'first':source_rows[:3],'last':source_rows[-3:],'review':review},ensure_ascii=False))
wb.close()
