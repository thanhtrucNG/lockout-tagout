import json
import re

import openpyxl


INPUT = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_website_descriptions.xlsx"
SOURCE_PLAN = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\product-description-v2-plan.json"
OUTPUT = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_clean_product_names.xlsx"
PLAN = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\clean-product-name-plan.json"


with open(SOURCE_PLAN, encoding="utf-8") as handle:
    source_plan = json.load(handle)
meta_by_row = {item["row"]: item for item in source_plan["updates"]}

workbook = openpyxl.load_workbook(INPUT, data_only=False)
sheet = workbook["Sheet1"]
updates = []
PAREN_CODE = re.compile(
    r"\(\s*(?:ref\s+)?(?:\d{4,}|[A-Z]{1,10}[A-Z0-9._+-]*\d[A-Z0-9._+-]*)\s*\)",
    flags=re.IGNORECASE,
)
EXPLICIT_REF = re.compile(r"\(?\s*ref\s+[A-Z0-9._+-]+\s*\)?", flags=re.IGNORECASE)

for row in range(2, sheet.max_row + 1):
    old_name = str(sheet.cell(row, 2).value or "")
    internal_ref = str(sheet.cell(row, 3).value or "").strip()
    if not internal_ref:
        continue
    source_code = str(meta_by_row.get(row, {}).get("sourceCode") or "").strip()
    code_like = source_code and any(character.isdigit() or not character.isalnum() for character in source_code)
    should_clean = (
        internal_ref.lower() in old_name.lower()
        or (code_like and source_code.lower() in old_name.lower())
        or bool(re.search(r"\(?\bB-\d{3}\b\)?", old_name, flags=re.IGNORECASE))
        or bool(PAREN_CODE.search(old_name))
        or bool(EXPLICIT_REF.search(old_name))
    )
    if not should_clean:
        continue
    new_name = old_name

    # Remove a full internal reference if it was accidentally copied into Name.
    new_name = re.sub(re.escape(internal_ref), "", new_name, flags=re.IGNORECASE)

    # Remove explicit supplier SKU/model references. Common product words such
    # as the Brady order entry "CABLE" remain when they are ordinary prose.
    if code_like:
        new_name = re.sub(
            rf"\s*\(\s*(?:ref\s+)?{re.escape(source_code)}\s*\)",
            "",
            new_name,
            flags=re.IGNORECASE,
        )
        new_name = re.sub(
            rf"\bref\s+{re.escape(source_code)}\b",
            "",
            new_name,
            flags=re.IGNORECASE,
        )

    new_name = PAREN_CODE.sub("", new_name)
    new_name = EXPLICIT_REF.sub("", new_name)

    # Brady material/reference numbers are supplier identifiers, not customer
    # facing product names. Preserve all surrounding dimensions and quantities.
    new_name = re.sub(r"\s*\(B-\d{3}\)", "", new_name, flags=re.IGNORECASE)
    new_name = re.sub(r"\bB-\d{3}\b", "", new_name, flags=re.IGNORECASE)

    new_name = new_name.replace("]", " ")
    new_name = re.sub(r"\bHandyman\s+Handyman\b", "Handyman", new_name, flags=re.IGNORECASE)
    new_name = re.sub(r"\s+([,;)])", r"\1", new_name)
    new_name = re.sub(r"\s{2,}", " ", new_name).strip(" -\n\t")

    if new_name != old_name:
        updates.append(
            {
                "row": row,
                "internalRef": internal_ref,
                "sourceCode": source_code,
                "oldName": old_name,
                "newName": new_name,
            }
        )

if len(updates) < 68:
    raise ValueError(f"Expected at least 68 product names to change, found {len(updates)}")
if any(not item["newName"].startswith("Handyman ") for item in updates):
    raise ValueError("A cleaned name lost the Handyman prefix")

with open(PLAN, "w", encoding="utf-8") as handle:
    json.dump({"input": INPUT, "output": OUTPUT, "updates": updates}, handle, ensure_ascii=False, indent=2)

print(json.dumps({"updated_names": len(updates), "output": OUTPUT}, indent=2))
