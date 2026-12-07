import json

import openpyxl


PLAN_PATH = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\energy-tag-name-plan.json"
with open(PLAN_PATH, encoding="utf-8") as handle:
    plan = json.load(handle)

before_wb = openpyxl.load_workbook(plan["input"], data_only=False)
after_wb = openpyxl.load_workbook(plan["output"], data_only=False)
before = before_wb["Sheet1"]
after = after_wb["Sheet1"]
updates = {item["row"]: item for item in plan["updates"]}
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

if before_wb["Merge review"].max_row != after_wb["Merge review"].max_row:
    errors.append("Merge review row count changed")
for row in range(1, before_wb["Merge review"].max_row + 1):
    for col in range(1, 10):
        if before_wb["Merge review"].cell(row, col).value != after_wb["Merge review"].cell(row, col).value:
            errors.append(f"Merge review value changed at row {row}, column {col}")

families = {}
for item in plan["updates"]:
    families[item["family"]] = families.get(item["family"], 0) + 1
    if after.cell(item["row"], 3).value != item["internalRef"]:
        errors.append(f"reference mismatch for row {item['row']}")
    if item["family"] not in after.cell(item["row"], 2).value:
        errors.append(f"family missing from name at row {item['row']}")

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
    "errors": errors[:30],
    "energy_source_tag_names_updated": len(updates),
    "families": families,
    "products": len(refs),
    "unique_internal_references": len(set(refs)),
    "unique_public_references": len(set(public_refs)),
}
print(json.dumps(result, indent=2))
raise SystemExit(0 if not errors else 1)
