"""Lectura segura de XLSX y compatibilidad de la ruta anterior."""
from io import BytesIO
import zipfile

import pytest

from app import xlsx
from app.imports import xlsx_reader


def test_xlsx_reader_keeps_cached_values_and_skips_uncomputed_formulas():
    assert xlsx is xlsx_reader
    data = BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("xl/workbook.xml", """<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
          <sheets><sheet name="LivingFormLITE" r:id="rId1"/></sheets></workbook>""")
        archive.writestr("xl/_rels/workbook.xml.rels", """<Relationships>
          <Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>""")
        archive.writestr("xl/worksheets/sheet1.xml", """<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
          <sheetData><row r="2"><c r="A2" t="inlineStr"><is><t> Pikachu </t></is></c>
          <c r="C2"><f>1+1</f><v>2</v></c><c r="D2"><f>2+2</f></c></row></sheetData></worksheet>""")
    data.seek(0)
    assert xlsx_reader.list_sheet_names(data) == {"LivingFormLITE"}
    data.seek(0)
    assert xlsx_reader.read_sheets(data, {"LivingFormLITE"}) == {
        "LivingFormLITE": [{"A": "Pikachu", "C": "2"}]}
    data.seek(0)
    with pytest.raises(ValueError, match="No están las hojas requeridas"):
        xlsx_reader.read_sheets(data, {"S-LivingFormLITE"})
