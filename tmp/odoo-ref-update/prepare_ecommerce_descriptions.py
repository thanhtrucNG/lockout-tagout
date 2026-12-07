import json
import re

import openpyxl


INPUT = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_energy_source_names.xlsx"
REFERENCE = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_Full_Catalog_Brady_and_SafeD.xlsx"
OFFICIAL = r"C:\Users\Latitude 5410\Downloads\LOTO\Official Product Category including ID.xlsx"
MERGE_PLAN = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\full-merge-plan.json"
OUTPUT = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_ecommerce_descriptions.xlsx"
PLAN = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\ecommerce-description-plan.json"


def clean_text(value):
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text


def finish_sentence(value):
    value = clean_text(value)
    return value if not value or value.endswith((".", "!", "?")) else value + "."


def readable_variant(description):
    text = clean_text(description)
    # The Brady table appends pack quantity as the last integer in many rows.
    match = re.match(r"^(.*?)(?:,\s*)?(\d+)/pk$", text, re.IGNORECASE)
    if match:
        return f"{finish_sentence(match.group(1))} Pack quantity: {match.group(2)}."
    match = re.match(r"^(.*\S)\s+(\d+)$", text)
    if match:
        return f"{finish_sentence(match.group(1))} Pack quantity: {match.group(2)}."
    return finish_sentence(text)


def brady_description(item):
    description = item["description"]
    if item["subcategory"] == "Energy Source Tags":
        match = re.match(
            r"^(CP|E|G|P|S|V|W)-(\d+)\s+(.+?)\s+(5|25)(?:\s+\(catalog.*)?$",
            description,
        )
        if match:
            code, number, color, quantity = match.groups()
            if code == "CP":
                heading = "Control Panel"
            elif code == "E":
                heading = "Electrical"
            elif code == "G":
                heading = "Gas"
            elif code == "P":
                heading = "Pneumatic / Air"
            elif code == "S" and color == "White on Red":
                heading = "Steam Red"
            elif code == "S" and color == "Black on Orange":
                heading = "Steam Orange"
            elif code == "V":
                heading = "Valve"
            else:
                heading = "Water"
            return (
                f"{heading} energy source tag with {code}-{number} legend, "
                f"{color.lower()}. Pack quantity: {quantity}."
            )
    return readable_variant(description)


reference_wb = openpyxl.load_workbook(REFERENCE, data_only=True)
brady_sheet = reference_wb["Brady Catalog (all SKUs)"]
brady = {}
for row in range(2, brady_sheet.max_row + 1):
    category, family, subcategory, sku, description = [
        brady_sheet.cell(row, col).value for col in range(1, 6)
    ]
    if not sku or str(sku).strip() == "USSC2":
        continue
    sku = str(sku).strip()
    description = clean_text(description)
    ref = f"HANDYMAN.BRADY.{sku}"
    if sku == "105673":
        legend = description.split()[0]
        ref += f".{legend}"
    brady[ref] = {
        "category": clean_text(category),
        "family": clean_text(family),
        "subcategory": clean_text(subcategory),
        "sku": sku,
        "description": description,
    }

# Two orderable signs were omitted from the structured extraction but verified
# directly on the Brady catalogue page during the merge.
with open(MERGE_PLAN, encoding="utf-8") as handle:
    merge_plan = json.load(handle)
for item in merge_plan["newMeta"]:
    if item.get("sourceCode") in {"43753", "43760"}:
        brady[item["ref"]] = {
            "category": item["category"],
            "family": item["family"],
            "subcategory": item["subcategory"],
            "sku": item["sourceCode"],
            "description": item["description"],
        }

safe_sheet = reference_wb["Safe-D-Lock vs Brady"]
safe_d = {}
for row in range(2, safe_sheet.max_row + 1):
    category, family, model, description = [safe_sheet.cell(row, col).value for col in range(1, 5)]
    if model:
        safe_d[str(model).strip()] = {
            "category": clean_text(category),
            "family": clean_text(family),
            "model": str(model).strip(),
            "description": clean_text(description),
        }

official_wb = openpyxl.load_workbook(OFFICIAL, data_only=True)
official_sheet = official_wb.active
category_name_by_code = {}
for row in range(2, official_sheet.max_row + 1):
    value = clean_text(official_sheet.cell(row, 1).value)
    match = re.match(r"^(23(?:\.\d+)+)\s+(.+)$", value)
    if match:
        category_name_by_code[match.group(1)] = match.group(2)

workbook = openpyxl.load_workbook(INPUT, data_only=False)
sheet = workbook["Sheet1"]
updates = []
counts = {"Brady catalogue": 0, "Safe-D-Lock catalogue": 0, "Existing Odoo preserved": 0, "Existing Odoo fallback": 0}

for row in range(2, sheet.max_row + 1):
    internal_ref = clean_text(sheet.cell(row, 3).value)
    if not internal_ref:
        continue
    name = clean_text(sheet.cell(row, 2).value)
    public_ref = clean_text(sheet.cell(row, 4).value)
    old = sheet.cell(row, 12).value

    brady_key = internal_ref
    if internal_ref.startswith("BRADY."):
        brady_key = "HANDYMAN.BRADY." + internal_ref.split(".", 1)[1]
    if brady_key in brady:
        item = brady[brady_key]
        new = (
            f"{brady_description(item)} "
            f"Product family: {item['family']}. Catalogue number: {item['sku']}."
        )
        source = "Brady catalogue"
    elif internal_ref.startswith("HANDYMAN.SAFE-D-LOCK."):
        model = internal_ref.removeprefix("HANDYMAN.SAFE-D-LOCK.")
        item = safe_d.get(model)
        if item is None:
            raise ValueError(f"Safe-D-Lock model not found in reference: {model}")
        new = (
            f"{finish_sentence(item['description'])} "
            f"Product family: {item['family']}. Model: {model}."
        )
        source = "Safe-D-Lock catalogue"
    elif old not in (None, ""):
        new = old
        source = "Existing Odoo preserved"
    else:
        product = re.sub(r"^Handyman\s+", "", name, flags=re.IGNORECASE)
        branch = public_ref.rsplit(".", 1)[0] if "." in public_ref else ""
        category_name = category_name_by_code.get(branch)
        parts = [finish_sentence(product), f"Internal reference: {internal_ref}."]
        if category_name:
            parts.append(f"Product category: {category_name}.")
        new = " ".join(parts)
        source = "Existing Odoo fallback"

    updates.append(
        {
            "row": row,
            "internalRef": internal_ref,
            "source": source,
            "old": old,
            "new": new,
        }
    )
    counts[source] += 1

if len(updates) != 1005:
    raise ValueError(f"Expected 1005 products, found {len(updates)}")
if any(not clean_text(item["new"]) for item in updates):
    raise ValueError("Blank eCommerce description remains in plan")
if counts["Brady catalogue"] != 729 or counts["Safe-D-Lock catalogue"] != 55:
    raise ValueError(f"Unexpected catalogue coverage: {counts}")

with open(PLAN, "w", encoding="utf-8") as handle:
    json.dump({"input": INPUT, "output": OUTPUT, "updates": updates, "counts": counts}, handle, ensure_ascii=False, indent=2)

print(json.dumps({"products": len(updates), "counts": counts, "output": OUTPUT}, indent=2))
