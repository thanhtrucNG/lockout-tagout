import json
import re

import openpyxl


PLAN_PATH = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\clean-product-name-plan.json"
SOURCE_PLAN_PATH = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\product-description-v2-plan.json"
with open(PLAN_PATH, encoding="utf-8") as handle:
    plan = json.load(handle)
with open(SOURCE_PLAN_PATH, encoding="utf-8") as handle:
    source_plan = json.load(handle)

before_wb = openpyxl.load_workbook(plan["input"], data_only=False)
after_wb = openpyxl.load_workbook(plan["output"], data_only=False)
before = before_wb["Sheet1"]
after = after_wb["Sheet1"]
updates = {item["row"]: item for item in plan["updates"]}
source_meta = {item["row"]: item for item in source_plan["updates"]}
errors = []

for row in range(1, before.max_row + 1):
    for col in range(1, 16):
        old = before.cell(row, col)
        new = after.cell(row, col)
        expected = updates[row]["newName"] if row in updates and col == 2 else old.value
        if new.value != expected:
            errors.append(f"unexpected value at {new.coordinate}")
        if old.style_id != new.style_id:
            errors.append(f"style changed at {new.coordinate}")

paren_code = re.compile(
    r"\(\s*(?:ref\s+)?(?:\d{4,}|[A-Z]{1,10}[A-Z0-9._+-]*\d[A-Z0-9._+-]*)\s*\)",
    flags=re.IGNORECASE,
)
for row in range(2, after.max_row + 1):
    name = str(after.cell(row, 2).value or "")
    internal_ref = str(after.cell(row, 3).value or "")
    source_code = str(source_meta.get(row, {}).get("sourceCode") or "")
    if internal_ref and internal_ref.lower() in name.lower():
        errors.append(f"internal reference exposed in product name at row {row}")
    code_like = source_code and any(character.isdigit() or not character.isalnum() for character in source_code)
    if code_like and source_code.lower() in name.lower():
        errors.append(f"supplier code exposed in product name at row {row}: {source_code}")
    if re.search(r"\(?\s*ref\s+[A-Z0-9._+-]+\s*\)?", name, flags=re.IGNORECASE):
        errors.append(f"explicit supplier ref exposed in product name at row {row}")
    if paren_code.search(name):
        errors.append(f"parenthesized supplier code exposed in product name at row {row}")
    if re.search(r"\bB-\d{3}\b", name, flags=re.IGNORECASE):
        errors.append(f"supplier material code exposed in product name at row {row}")
    if internal_ref and not name.startswith("Handyman "):
        errors.append(f"Handyman prefix missing at row {row}")

# Descriptive parentheses must remain; they are product specifications, not refs.
expected_spec_fragments = {
    115: "(ECONOMY)",
    954: "(3mm shackle)",
    960: "(10pcs/pack)",
}
for row, fragment in expected_spec_fragments.items():
    if fragment not in str(after.cell(row, 2).value):
        errors.append(f"descriptive specification removed at row {row}")

before_review = before_wb["Merge review"]
after_review = after_wb["Merge review"]
for row in range(1, before_review.max_row + 1):
    for col in range(1, 10):
        if before_review.cell(row, col).value != after_review.cell(row, col).value:
            errors.append(f"Merge review changed at row {row}, column {col}")

refs = [after.cell(row, 3).value for row in range(2, after.max_row + 1) if after.cell(row, 3).value]
public_refs = [after.cell(row, 4).value for row in range(2, after.max_row + 1) if after.cell(row, 3).value]
if len(refs) != 1005 or len(refs) != len(set(refs)):
    errors.append("internal reference count or uniqueness failed")
if len(public_refs) != len(set(public_refs)):
    errors.append("public reference uniqueness failed")
if after.freeze_panes != "A171":
    errors.append(f"frozen pane changed: {after.freeze_panes}")

for sheet in after_wb.worksheets:
    for cells in sheet.iter_rows():
        for cell in cells:
            if isinstance(cell.value, str) and cell.value.startswith("#"):
                errors.append(f"formula error-like value {sheet.title}!{cell.coordinate}: {cell.value}")

result = {
    "valid": not errors,
    "errors": errors[:40],
    "cleaned_product_names": len(updates),
    "products": len(refs),
    "unique_internal_references": len(set(refs)),
    "unique_public_references": len(set(public_refs)),
}
print(json.dumps(result, indent=2))
raise SystemExit(0 if not errors else 1)
