import json

import openpyxl


PLAN_PATH = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\product-description-v2-plan.json"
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
        if row in updates and col == 11:
            expected = updates[row]["internalNote"]
        elif row in updates and col == 12:
            expected = updates[row]["ecommerce"]
        else:
            expected = old.value
        if new.value != expected:
            errors.append(f"unexpected value at {new.coordinate}")
        if old.style_id != new.style_id:
            errors.append(f"style changed at {new.coordinate}")

for row, item in updates.items():
    note = str(after.cell(row, 11).value or "")
    ecommerce = str(after.cell(row, 12).value or "")
    if not note or len(note) > 300:
        errors.append(f"internal note invalid at row {row}")
    required = [
        "<strong>Product overview</strong>",
        "<strong>Product details</strong>",
        "<strong>Handyman catalogue reference:</strong>",
        item["publicRef"],
    ]
    if any(value not in ecommerce for value in required):
        errors.append(f"website structure incomplete at row {row}")
    forbidden_labels = ["Catalogue number:", "Internal reference:", "Source SKU:", "Source model:"]
    if any(label.lower() in ecommerce.lower() for label in forbidden_labels):
        errors.append(f"source reference label exposed at row {row}")
    if item["internalRef"].lower() in ecommerce.lower():
        errors.append(f"internal reference exposed at row {row}")
    code = item.get("sourceCode") or ""
    code_like = code and any(character.isdigit() or not character.isalnum() for character in code)
    if code_like and code.lower() in ecommerce.lower():
        errors.append(f"source catalogue code exposed at row {row}: {code}")
    if item["source"] == "Brady catalogue" and "SKU " not in note:
        errors.append(f"Brady traceability missing from note at row {row}")
    if item["source"] == "Safe-D-Lock catalogue" and "Model " not in note:
        errors.append(f"Safe-D-Lock traceability missing from note at row {row}")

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
    "products": len(updates),
    "short_internal_notes": sum(1 for item in updates.values() if 0 < len(item["internalNote"]) <= 300),
    "structured_website_descriptions": sum(
        1 for item in updates.values()
        if "<strong>Product overview</strong>" in item["ecommerce"]
        and "<strong>Product details</strong>" in item["ecommerce"]
    ),
    "source_counts": plan["counts"],
    "unique_internal_references": len(set(refs)),
    "unique_public_references": len(set(public_refs)),
}
print(json.dumps(result, indent=2))
raise SystemExit(0 if not errors else 1)
