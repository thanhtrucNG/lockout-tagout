import json
import openpyxl


BEFORE = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\before_overlap_cleanup.xlsx"
AFTER = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_revised.xlsx"

NAMES = {
    "HANDYMAN.BRADY.149280": "Handyman 0.56 in. Block Fuse Lockout - Fits 0.56 in. Fuse Blocks - Qty. 2",
    "HANDYMAN.BRADY.149281": "Handyman 0.56 in. Block Fuse Lockout - Fits 0.56 in. Fuse Blocks - Qty. 50",
    "HANDYMAN.BRADY.149282": "Handyman USSC2 Modular Fuse Lockout - Fits USSC2 Modular Blocks - Qty. 2",
    "HANDYMAN.BRADY.149283": "Handyman USSC2 Modular Fuse Lockout - Fits USSC2 Modular Blocks - Qty. 50",
    "HANDYMAN.BRADY.149284": "Handyman GE NEC Fuse Lockout - Fits GE, NEC Fuse Blocks - Qty. 2",
    "HANDYMAN.BRADY.149285": "Handyman GE NEC Fuse Lockout - Fits GE, NEC Fuse Blocks - Qty. 50",
    "HANDYMAN.BRADY.149278": "Handyman Terminal Block Lockout - Fits Multiple Terminal Blocks - Qty. 2",
    "HANDYMAN.BRADY.149279": "Handyman Terminal Block Lockout - Fits Multiple Terminal Blocks - Qty. 50",
}
REMOVED = {
    "HANDYMAN.SAFE-D-LOCK.V-AGV",
    "HANDYMAN.SAFE-D-LOCK.V-BFV",
    "HANDYMAN.SAFE-D-LOCK.V-LB12",
}
EXISTING_EXACT = {
    "BRADY.50940", "BRADY.65387", "BRADY.66321",
    "BRADY.65392", "BRADY.65690", "BRADY.65691",
}


before_wb = openpyxl.load_workbook(BEFORE, data_only=False)
after_wb = openpyxl.load_workbook(AFTER, data_only=False)
before = before_wb["Sheet1"]
after = after_wb["Sheet1"]
errors = []


def rows_by_ref(sheet):
    result = {}
    for row in range(2, sheet.max_row + 1):
        ref = sheet.cell(row, 3).value
        if ref:
            result[str(ref)] = [sheet.cell(row, col).value for col in range(1, 16)]
    return result


before_rows = rows_by_ref(before)
after_rows = rows_by_ref(after)

if len(after_rows) != 1005:
    errors.append(f"expected 1005 products, found {len(after_rows)}")
if set(after_rows) != set(before_rows) - REMOVED:
    errors.append("final SKU set differs from before minus approved removals")

for ref, row in after_rows.items():
    expected = list(before_rows[ref])
    if ref in NAMES:
        expected[1] = NAMES[ref]
    if row != expected:
        errors.append(f"unexpected product data change for {ref}")

for ref, expected_name in NAMES.items():
    if after_rows.get(ref, [None, None])[1] != expected_name:
        errors.append(f"name not updated for {ref}")
for ref in REMOVED:
    if ref in after_rows:
        errors.append(f"approved overlap still present: {ref}")
for ref in EXISTING_EXACT:
    if ref not in after_rows:
        errors.append(f"existing Odoo exact-overlap record missing: {ref}")

internal_refs = list(after_rows)
public_refs = [row[3] for row in after_rows.values()]
if len(internal_refs) != len(set(internal_refs)):
    errors.append("duplicate internal reference")
if len(public_refs) != len(set(public_refs)):
    errors.append("duplicate public reference")
if any(not value for value in public_refs):
    errors.append("blank public reference")

review = after_wb["Merge review"]
for row in (11, 12, 13):
    if review.cell(row, 1).value != "REMOVED POSSIBLE OVERLAP":
        errors.append(f"review status not updated at row {row}")
    if "Removed from Sheet1" not in str(review.cell(row, 9).value):
        errors.append(f"review action not updated at row {row}")

if after.freeze_panes != "A171":
    errors.append(f"frozen pane changed: {after.freeze_panes}")

for sheet in after_wb.worksheets:
    for row in sheet.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("#"):
                errors.append(f"formula error-like value {sheet.title}!{cell.coordinate}: {cell.value}")

result = {
    "valid": not errors,
    "errors": errors[:30],
    "products": len(after_rows),
    "renamed": len(NAMES),
    "removed_possible_overlaps": len(REMOVED),
    "existing_exact_overlap_records_retained": len(EXISTING_EXACT),
    "unique_internal_references": len(set(internal_refs)),
    "unique_public_references": len(set(public_refs)),
    "public_reference_resequencing_needed": False,
}
print(json.dumps(result, indent=2))
raise SystemExit(0 if not errors else 1)
