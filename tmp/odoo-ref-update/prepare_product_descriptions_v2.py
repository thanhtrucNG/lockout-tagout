import html
import json
import re

import openpyxl


INPUT = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_ecommerce_descriptions.xlsx"
PREVIOUS_PLAN = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\ecommerce-description-plan.json"
OUTPUT = r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog_website_descriptions.xlsx"
PLAN = r"C:\Users\Latitude 5410\Downloads\lockout-tagout\tmp\odoo-ref-update\product-description-v2-plan.json"


def clean_spaces(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def plain_text(value):
    text = str(value or "")
    text = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>|</h\d>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text).replace("�", "•")
    lines = [clean_spaces(line) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def remove_code(text, code):
    if not code:
        return text
    return re.sub(re.escape(code), "", text, flags=re.IGNORECASE)


with open(PREVIOUS_PLAN, encoding="utf-8") as handle:
    previous = json.load(handle)
source_by_row = {item["row"]: item for item in previous["updates"]}

workbook = openpyxl.load_workbook(INPUT, data_only=False)
sheet = workbook["Sheet1"]
all_internal_refs = [
    clean_spaces(sheet.cell(row, 3).value)
    for row in range(2, sheet.max_row + 1)
    if sheet.cell(row, 3).value
]

# Known source codes are removed from website prose, including a model code
# accidentally mentioned in another existing Odoo description.
known_codes = set()
for ref in all_internal_refs:
    if ref.startswith("HANDYMAN.BRADY."):
        known_codes.add(ref.removeprefix("HANDYMAN.BRADY.").split(".", 1)[0])
    elif ref.startswith("BRADY."):
        known_codes.add(ref.removeprefix("BRADY."))
    elif ref.startswith("HANDYMAN.SAFE-D-LOCK."):
        known_codes.add(ref.removeprefix("HANDYMAN.SAFE-D-LOCK."))
    elif re.fullmatch(r"[A-Za-z]{2,}[A-Za-z0-9._+ -]*\d[A-Za-z0-9._+ -]*", ref):
        known_codes.add(ref)
known_codes = {code for code in known_codes if len(code) >= 4}

updates = []
counts = {"Brady catalogue": 0, "Safe-D-Lock catalogue": 0, "Existing Odoo": 0}

for row in range(2, sheet.max_row + 1):
    internal_ref = clean_spaces(sheet.cell(row, 3).value)
    if not internal_ref:
        continue
    name = clean_spaces(sheet.cell(row, 2).value)
    public_ref = clean_spaces(sheet.cell(row, 4).value)
    source = source_by_row[row]["source"]
    previous_ecommerce = source_by_row[row]["new"]
    old_internal_note = sheet.cell(row, 11).value

    if source == "Brady catalogue":
        family_match = re.search(r"Product family:\s*(.*?)\.\s*Catalogue number:", previous_ecommerce)
        family = family_match.group(1) if family_match else "Lockout/Tagout Products"
        overview = re.split(r"\s+Product family:", previous_ecommerce, maxsplit=1)[0]
        source_code = (
            internal_ref.removeprefix("HANDYMAN.BRADY.").split(".", 1)[0]
            if internal_ref.startswith("HANDYMAN.BRADY.")
            else internal_ref.removeprefix("BRADY.")
        )
        internal_note = f"Brady source | {family} | SKU {source_code} | {plain_text(old_internal_note)}"
        detail_label = "Product family"
        detail_value = family
        counts["Brady catalogue"] += 1
    elif source == "Safe-D-Lock catalogue":
        family_match = re.search(r"Product family:\s*(.*?)\.\s*Model:", previous_ecommerce)
        family = family_match.group(1) if family_match else "Lockout/Tagout Products"
        overview = re.split(r"\s+Product family:", previous_ecommerce, maxsplit=1)[0]
        source_code = internal_ref.removeprefix("HANDYMAN.SAFE-D-LOCK.")
        internal_note = f"Safe-D-Lock source | {family} | Model {source_code} | {plain_text(old_internal_note)}"
        detail_label = "Product family"
        detail_value = family
        counts["Safe-D-Lock catalogue"] += 1
    else:
        family_match = re.search(r"Product category:\s*(.*?)\.?$", previous_ecommerce)
        family = family_match.group(1).rstrip(".") if family_match else "Lockout/Tagout Products"
        original = source_by_row[row]["old"]
        if original not in (None, ""):
            overview = plain_text(original)
        else:
            product = re.sub(r"^Handyman\s+", "", name, flags=re.IGNORECASE)
            overview = f"{product} from the Handyman {family} range."
        internal_note = f"Existing Odoo product | {name} | Handyman ref {public_ref}"
        detail_label = "Product category"
        detail_value = family
        counts["Existing Odoo"] += 1

    overview = plain_text(overview)
    # Remove the product's own source/internal code first, then other known
    # supplier/model codes that may appear in legacy Odoo copy.
    overview = remove_code(overview, internal_ref)
    if source in {"Brady catalogue", "Safe-D-Lock catalogue"}:
        # Some Brady order entries use a common product word (for example
        # "CABLE") as the order code. Keep the ordinary product word in prose;
        # remove only code-like values with digits or punctuation.
        if any(character.isdigit() or not character.isalnum() for character in source_code):
            overview = remove_code(overview, source_code)
    else:
        for code in known_codes:
            if code in overview:
                overview = remove_code(overview, code)
    overview = re.sub(r"\s+([.,;:])", r"\1", overview)
    overview = re.sub(r"\s{2,}", " ", overview).strip(" |-;,")
    if not overview:
        product = re.sub(r"^Handyman\s+", "", name, flags=re.IGNORECASE)
        overview = f"{product} from the Handyman {detail_value} range."

    internal_note = clean_spaces(internal_note).strip(" |")
    if len(internal_note) > 300:
        internal_note = internal_note[:297].rstrip() + "..."

    overview_html = html.escape(overview).replace("\n", "<br>")
    ecommerce = (
        f"<p><strong>Product overview</strong></p><p>{overview_html}</p>"
        f"<p><strong>Product details</strong></p><ul>"
        f"<li><strong>{html.escape(detail_label)}:</strong> {html.escape(detail_value)}</li>"
        f"<li><strong>Handyman catalogue reference:</strong> {html.escape(public_ref)}</li>"
        f"</ul>"
    )

    updates.append(
        {
            "row": row,
            "internalRef": internal_ref,
            "publicRef": public_ref,
            "source": source,
            "internalNote": internal_note,
            "ecommerce": ecommerce,
            "sourceCode": source_code if source in {"Brady catalogue", "Safe-D-Lock catalogue"} else "",
        }
    )

if len(updates) != 1005:
    raise ValueError(f"Expected 1005 products, found {len(updates)}")
if counts != {"Brady catalogue": 729, "Safe-D-Lock catalogue": 55, "Existing Odoo": 221}:
    raise ValueError(f"Unexpected source counts: {counts}")

with open(PLAN, "w", encoding="utf-8") as handle:
    json.dump({"input": INPUT, "output": OUTPUT, "updates": updates, "counts": counts}, handle, ensure_ascii=False, indent=2)

print(json.dumps({"products": len(updates), "counts": counts, "output": OUTPUT}, indent=2))
