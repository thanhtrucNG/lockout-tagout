import csv
import json
import re

import openpyxl


WORKBOOK = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_revised.xlsx"
CATALOG = r"C:\Users\Latitude 5410\Downloads\LOTO\Brady_Catalog_All_SKUs.csv"
OUTPUT = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_energy_source_names.xlsx"
PLAN = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\energy-tag-name-plan.json"


workbook = openpyxl.load_workbook(WORKBOOK, data_only=False)
sheet = workbook["Sheet1"]
row_by_ref = {
    str(sheet.cell(row, 3).value): row
    for row in range(2, sheet.max_row + 1)
    if sheet.cell(row, 3).value
}

updates = []
with open(CATALOG, encoding="utf-8-sig", newline="") as handle:
    for source in csv.DictReader(handle):
        if source["Subcategory"] != "Energy Source Tags":
            continue
        sku = source["Brady SKU / Catalog #"].strip()
        description = source["Description / Notes"].strip()
        match = re.match(
            r"^(CP|E|G|P|S|V|W)-(\d+)\s+(.+?)\s+(5|25)(?:\s+\(catalog.*)?$",
            description,
        )
        if not match:
            raise ValueError(f"Unrecognized Energy Source Tag description: {description}")
        code, number, color, quantity = match.groups()
        legend = f"{code}-{number}"
        if code == "CP":
            family = "Control Panel"
        elif code == "E":
            family = "Electrical"
        elif code == "G":
            family = "Gas"
        elif code == "P":
            family = "Pneumatic / Air"
        elif code == "S" and color == "White on Red":
            family = "Steam Red"
        elif code == "S" and color == "Black on Orange":
            family = "Steam Orange"
        elif code == "V":
            family = "Valve"
        elif code == "W":
            family = "Water"
        else:
            raise ValueError(f"Cannot determine family for {description}")

        internal_ref = f"HANDYMAN.BRADY.{sku}"
        if sku == "105673":
            internal_ref += f".{legend}"
        row = row_by_ref.get(internal_ref)
        if row is None:
            raise ValueError(f"Workbook product not found: {internal_ref}")
        updates.append(
            {
                "row": row,
                "internalRef": internal_ref,
                "family": family,
                "oldName": sheet.cell(row, 2).value,
                "newName": (
                    f"Handyman {family} Energy Source Tag - {legend} - "
                    f"{color} - Qty. {quantity}"
                ),
            }
        )

if len(updates) != 80:
    raise ValueError(f"Expected 80 Energy Source Tag variants, found {len(updates)}")
if len({item["internalRef"] for item in updates}) != 80:
    raise ValueError("Energy Source Tag internal references are not unique")
if len({item["row"] for item in updates}) != 80:
    raise ValueError("Energy Source Tag workbook rows are not unique")

payload = {"input": WORKBOOK, "output": OUTPUT, "updates": updates}
with open(PLAN, "w", encoding="utf-8") as handle:
    json.dump(payload, handle, ensure_ascii=False, indent=2)

families = {}
for item in updates:
    families[item["family"]] = families.get(item["family"], 0) + 1
print(json.dumps({"updates": len(updates), "families": families}, indent=2))
