import json
import re
from collections import Counter
import openpyxl


ROOT = r"C:\Users\Latitude 5410\Downloads"
PLAN_PATH = ROOT + r"\lockout-tagout\tmp\odoo-ref-update\full-merge-plan.json"
OFFICIAL_PATH = ROOT + r"\LOTO\Official Product Category including ID.xlsx"


def norm(value):
    return None if value is None else value


with open(PLAN_PATH, encoding="utf-8") as handle:
    plan = json.load(handle)

source = openpyxl.load_workbook(plan["template"], data_only=False)
output = openpyxl.load_workbook(plan["output"], data_only=False)
src = source["Sheet1"]
out = output["Sheet1"]
review = output["Merge review"]

errors = []

expected_product_rows = int(plan["existingRows"]) + len(plan["newRows"])
if out.max_row != expected_product_rows + 1 or out.max_column != src.max_column:
    errors.append(f"Sheet1 dimensions {out.max_row}x{out.max_column}")

# Existing Odoo content and presentation must be preserved exactly.
for row in range(1, src.max_row + 1):
    for col in range(1, 16):
        a = src.cell(row, col)
        b = out.cell(row, col)
        if norm(a.value) != norm(b.value):
            errors.append(f"existing value changed {a.coordinate}: {a.value!r} -> {b.value!r}")
        if a.style_id != b.style_id:
            errors.append(f"existing style changed {a.coordinate}")
        if (a.hyperlink.target if a.hyperlink else None) != (b.hyperlink.target if b.hyperlink else None):
            errors.append(f"existing hyperlink changed {a.coordinate}")
        if (a.comment.text if a.comment else None) != (b.comment.text if b.comment else None):
            errors.append(f"existing comment changed {a.coordinate}")

if src.freeze_panes != out.freeze_panes:
    errors.append(f"freeze panes changed: {src.freeze_panes!r} -> {out.freeze_panes!r}")
if list(src.merged_cells.ranges) != list(out.merged_cells.ranges):
    errors.append("merged ranges changed")
for key, dim in src.column_dimensions.items():
    other = out.column_dimensions[key]
    if abs((dim.width or 0) - (other.width or 0)) > 0.001 or dim.hidden != other.hidden:
        errors.append(f"column dimension changed {key}")
for key, dim in src.row_dimensions.items():
    other = out.row_dimensions[key]
    if abs((dim.height or 0) - (other.height or 0)) > 0.001 or dim.hidden != other.hidden:
        errors.append(f"row dimension changed {key}")

# Appended product rows must match the approved data plan.
start_row = src.max_row + 1
for offset, planned in enumerate(plan["newRows"]):
    row_num = start_row + offset
    actual = [out.cell(row_num, col).value for col in range(1, 15)]
    if [None if value in (None, "") else value for value in actual] != [
        None if value in (None, "") else value for value in planned[:14]
    ]:
        errors.append(f"new row {row_num} differs from merge plan")
    if out.cell(row_num, 15).value != "=TRUE()":
        errors.append(f"new row {row_num} has invalid Is Published formula")

# Review sheet must be complete and match the plan.
if review.max_row != len(plan["reviewRows"]) + 1 or review.max_column != 9:
    errors.append(f"review dimensions {review.max_row}x{review.max_column}")
for col, expected in enumerate(plan["reviewHeaders"], 1):
    if review.cell(1, col).value != expected:
        errors.append(f"review header {col} differs")
for row_index, expected_row in enumerate(plan["reviewRows"], 2):
    actual_row = [review.cell(row_index, col).value for col in range(1, 10)]
    if [None if value in (None, "") else value for value in actual_row] != [
        None if value in (None, "") else value for value in expected_row
    ]:
        errors.append(f"review row {row_index} differs from plan")

product_rows = list(out.iter_rows(min_row=2, max_col=15, values_only=False))
internal_refs = [r[2].value for r in product_rows]
public_refs = [r[3].value for r in product_rows]
if any(not value for value in internal_refs):
    errors.append("blank internal reference found")
if any(not value for value in public_refs):
    errors.append("blank public reference found")
if len(internal_refs) != len(set(internal_refs)):
    errors.append("duplicate internal reference found")
if len(public_refs) != len(set(public_refs)):
    errors.append("duplicate public reference found")

for row_num in range(start_row, out.max_row + 1):
    if not str(out.cell(row_num, 2).value or "").startswith("Handyman "):
        errors.append(f"new name lacks Handyman prefix at row {row_num}")
    if out.cell(row_num, 1).value is not None:
        errors.append(f"new ID should be blank at row {row_num}")
    if out.cell(row_num, 5).value is not None or out.cell(row_num, 6).value is not None:
        errors.append(f"unverified price populated at row {row_num}")

# Category IDs and public-reference branches must match the official workbook.
official = openpyxl.load_workbook(OFFICIAL_PATH, data_only=True)
category_code_by_id = {}
for sheet in official.worksheets:
    for values in sheet.iter_rows(values_only=True):
        texts = [str(v).strip() for v in values if v is not None]
        codes = []
        for text in texts:
            match = re.match(r"^(23(?:\.\d+)+)", text)
            if match:
                codes.append(match.group(1))
        ids = [text for text in texts if "product_category_" in text]
        if codes:
            for category_id in ids:
                category_code_by_id[category_id] = codes[0]

for row_num in range(start_row, out.max_row + 1):
    public = str(out.cell(row_num, 4).value)
    category_id = str(out.cell(row_num, 13).value)
    public_branch = public.rsplit(".", 1)[0]
    official_branch = category_code_by_id.get(category_id)
    if official_branch != public_branch:
        errors.append(
            f"category mismatch row {row_num}: {public_branch} vs {category_id} ({official_branch})"
        )

# Catalogue accounting and review statuses.
source_counts = Counter(meta["source"] for meta in plan["newMeta"])
status_counts = Counter(row[0] for row in plan["reviewRows"])
expected_source_counts = {"Brady": 723, "Safe-D-Lock": 58}
expected_status_counts = {
    "EXACT OVERLAP": 6,
    "POSSIBLE OVERLAP": 3,
    "SOURCE SKU CONFLICT": 2,
    "SOURCE HEADING EXCLUDED": 1,
}
if dict(source_counts) != expected_source_counts:
    errors.append(f"source counts differ: {dict(source_counts)}")
if dict(status_counts) != expected_status_counts:
    errors.append(f"review status counts differ: {dict(status_counts)}")

# Formula-error scan.
for sheet in output.worksheets:
    for row in sheet.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("#"):
                errors.append(f"formula error-like value {sheet.title}!{cell.coordinate}: {cell.value}")

result = {
    "valid": not errors,
    "errors": errors[:50],
    "existing_product_rows": src.max_row - 1,
    "new_product_rows": len(plan["newRows"]),
    "final_product_rows": len(product_rows),
    "new_by_source": dict(source_counts),
    "review_statuses": dict(status_counts),
    "unique_internal_references": len(set(internal_refs)),
    "unique_public_references": len(set(public_refs)),
    "category_public_mismatches": sum(1 for e in errors if e.startswith("category mismatch")),
}
print(json.dumps(result, indent=2, ensure_ascii=False))
raise SystemExit(0 if not errors else 1)
