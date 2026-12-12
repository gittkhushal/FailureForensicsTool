from pathlib import Path
from openpyxl import load_workbook
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET

source = Path(r"D:\Downloads\GreenSched_Mapping.xlsx")
target = Path(r"D:\Downloads\TY-ERI_SDG_CO_PO_PSO AY 26-27 Sem-1.xlsx")
output = Path(r"D:\sem5\EDI\outputs\failureforensics_mapping_20261204\TY-ERI_SDG_CO_PO_PSO_FailureForensics_filled.xlsx")
output.parent.mkdir(parents=True, exist_ok=True)

wb = load_workbook(target)
ws = wb["G1"]

ws["I2"] = "SDG 9 (Industry & Infrastructure)\nSDG 12 (Responsible Consumption)\nSDG 16 (Justice & Strong Institutions)"
ws["B42"] = "Dr. Vidya S. Gaikwad      Signature: __________________"
ws["A27"] = ("SDG ratings: 1 very low, 2 low, 3 moderate, 4 high, 5 very high. "
             "Scores describe project relevance and available evidence. Claimed goals: 9, 12 and 16. "
             "Ratings are proposed for guide review.")
ws["A38"] = ("FailureForensicsTool CO–PO–PSO mapping: 0 no direct link, 1 low, 2 moderate, 3 strong. "
             "Ratings are proposed project correlations for guide review.")
ws["A39"] = ("PO and PSO definitions: VIT Computer Engineering AY 2026–27 syllabus "
             "(verify current syllabus wording). https://www.vit.edu/computer/undergraduate-programme/")

sdg = [
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [3, 4, 3, 4, 4, 3],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [3, 4, 3, 3, 5, 3],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1],
    [2, 3, 4, 4, 5, 3],
    [1, 1, 1, 1, 1, 1],
]
for row, values in enumerate(sdg, start=10):
    for col, value in enumerate(values, start=2):
        ws.cell(row=row, column=col).value = value
    ws.cell(row=row, column=8).value = f"=ROUND(AVERAGE(B{row}:G{row}),2)"

mapping = [
    [3, 3, 2, 2, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1],
    [3, 3, 3, 2, 2, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2],
    [1, 1, 1, 0, 1, 0, 0, 2, 3, 3, 2, 2, 1, 1, 2, 2],
    [3, 3, 3, 3, 3, 2, 1, 2, 2, 2, 2, 2, 3, 3, 3, 2],
    [3, 2, 3, 3, 3, 2, 1, 2, 2, 2, 2, 2, 3, 3, 3, 2],
    [3, 3, 2, 3, 3, 2, 1, 2, 2, 2, 2, 3, 3, 3, 3, 3],
]
for row, values in enumerate(mapping, start=32):
    for col, value in enumerate(values, start=2):
        ws.cell(row=row, column=col).value = value

if hasattr(wb, "calculation"):
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"

wb.save(output)

# openpyxl preserves the formulas but does not write cached formula results.
# Add the known averages to the worksheet XML so previews and spreadsheet
# readers can display the results before Excel performs its next calculation.
averages = [1, 1, 1, 1, 1, 1, 1, 1, 3.5, 1, 1, 3.5, 1, 1, 1, 3.5, 1]
patched = output.with_suffix(".patched.xlsx")
with ZipFile(output, "r") as zin, ZipFile(patched, "w", ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "xl/worksheets/sheet1.xml":
            root = ET.fromstring(data)
            ns = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            for row, value in enumerate(averages, start=10):
                cell = root.find(f".//x:c[@r='H{row}']", ns)
                if cell is None:
                    continue
                value_node = cell.find("x:v", ns)
                if value_node is None:
                    value_node = ET.SubElement(cell, "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
                value_node.text = str(value)
            data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        zout.writestr(item, data)
patched.replace(output)
print(output)
