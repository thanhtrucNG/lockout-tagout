import os
import re
import sys
import tempfile
import zipfile


WORKBOOK = (
    sys.argv[1]
    if len(sys.argv) > 1
    else r"C:\Users\Latitude 5410\Downloads\LOTO\LOTO_and_devices_23.7.4_full_catalog.xlsx"
)
ENTRY = "xl/worksheets/sheet1.xml"
SHEET_VIEW = (
    '<x:sheetViews><x:sheetView tabSelected="1" zoomScale="89" '
    'zoomScaleNormal="89" workbookViewId="0"><x:pane ySplit="1" '
    'topLeftCell="A171" activePane="bottomLeft" state="frozen" />'
    '<x:selection activeCell="K1" sqref="K1" />'
    '<x:selection pane="bottomLeft" activeCell="B224" sqref="B224" />'
    '</x:sheetView></x:sheetViews>'
)


with zipfile.ZipFile(WORKBOOK, "r") as source_zip:
    xml = source_zip.read(ENTRY).decode("utf-8")
    patched, count = re.subn(
        r"<x:sheetViews>.*?</x:sheetViews>", SHEET_VIEW, xml, count=1
    )
    if count != 1:
        raise RuntimeError("Sheet1 sheetViews element was not found exactly once")

    fd, temp_path = tempfile.mkstemp(suffix=".xlsx", dir=os.path.dirname(WORKBOOK))
    os.close(fd)
    with zipfile.ZipFile(temp_path, "w") as target_zip:
        for item in source_zip.infolist():
            payload = patched.encode("utf-8") if item.filename == ENTRY else source_zip.read(item.filename)
            target_zip.writestr(item, payload)

try:
    os.replace(temp_path, WORKBOOK)
finally:
    if os.path.exists(temp_path):
        os.remove(temp_path)

print(WORKBOOK)
