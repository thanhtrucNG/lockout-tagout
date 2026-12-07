import json

import openpyxl


PLAN_PATH = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\ecommerce-description-plan.json"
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
        expected = updates[row]["new"] if row in updates and col == 12 else old.value
        if new.value != expected:
            errors.append(f"unexpected value at {new.coordinate}")
        if old.style_id != new.style_id:
            errors.append(f"style changed at {new.coordinate}")

for row, item in updates.items():
    value = after.cell(row, 12).value
    if not value or not str(value).strip():
        errors.append(f"blank eCommerce description at row {row}")
    if item["source"] == "Brady catalogue":
        if "Product family:" not in str(value) or "Catalogue number:" not in str(value):
            errors.append(f"Brady source context missing at row {row}")
    elif item["source"] == "Safe-D-Lock catalogue":
        if "Product family:" not in str(value) or "Model:" not in str(value):
            errors.append(f"Safe-D-Lock source context missing at row {row}")
    elif item["source"] == "Existing Odoo preserved" and value != item["old"]:
        errors.append(f"existing Odoo description changed at row {row}")
    elif item["source"] == "Existing Odoo fallback":
        if "Internal reference:" not in str(value):
            errors.append(f"fallback reference missing at row {row}")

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
    "errors": errors[:30],
    "products_with_ecommerce_descriptions": sum(
        1 for row in range(2, after.max_row + 1)
        if after.cell(row, 3).value and after.cell(row, 12).value not in (None, "")
    ),
    "source_counts": plan["counts"],
    "unique_internal_references": len(set(refs)),
    "unique_public_references": len(set(public_refs)),
}
print(json.dumps(result, indent=2))
raise SystemExit(0 if not errors else 1)
