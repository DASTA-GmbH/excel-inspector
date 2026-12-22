from io import BytesIO
from pathlib import Path
from unittest import TestCase
from zipfile import ZipFile
from dasta_excel_inspector import inspect_xlsx, UnsupportedWorkbook

FOLDER = Path(__file__).resolve().parents[1] / 'examples'
BOOK = FOLDER/'example.xlsx'


def mutate(part, old, new):
    buf=BytesIO()
    found=False
    with ZipFile(BOOK) as source, ZipFile(buf, 'w') as dest:
        for name in source.namelist():
            data=source.read(name)
            if name==part:
                assert old in data
                data=data.replace(old,new)
                found=True
            dest.writestr(name,data)
    assert found
    return buf.getvalue()


class Checks(TestCase):
    def test_examples(self):
        expected={'sheets':2,'findings':[
          {'sheet':1,'kind':'columns','location':'C:C'},
          {'sheet':1,'kind':'row','location':'4'},
          {'sheet':1,'kind':'note','location':'B2'},
          {'sheet':2,'kind':'sheet','location':'veryHidden'}]}
        self.assertEqual(inspect_xlsx(BOOK),expected)
        self.assertEqual(inspect_xlsx(BOOK.read_bytes()),expected)
        self.assertEqual(inspect_xlsx(FOLDER/'values.xlsx'),{'sheets':1,'findings':[]})

    def test_hidden(self):
        data=mutate('xl/workbook.xml',b'veryHidden',b'hidden')
        self.assertEqual('hidden',inspect_xlsx(data)['findings'][-1]['location'])

    def test_no_values(self):
        data=mutate('xl/worksheets/sheet1.xml',b'Ring',b'EXAMPLE PRIVATE')
        self.assertEqual(inspect_xlsx(data),inspect_xlsx(BOOK))

    def test_invalid_visibility(self):
        data=mutate('xl/workbook.xml',b'veryHidden',b'unrecognized')
        self.assertRaises(UnsupportedWorkbook,inspect_xlsx,data)

    def test_no_external_worksheet(self):
        data=mutate('xl/_rels/workbook.xml.rels',b'Target=',b'TargetMode="External" Target=')
        self.assertRaises(UnsupportedWorkbook,inspect_xlsx,data)

    def test_read_errors(self):
        for value in (b'',b'not an XLSX', BOOK.read_bytes()[:100],bytes(10*1024*1024+1)):
            self.assertRaises(UnsupportedWorkbook,inspect_xlsx,value)

    def test_no_macros(self):
        data=mutate('[Content_Types].xml',b'spreadsheetml.sheet.main+xml',b'ms-excel.sheet.macroEnabled.main+xml')
        self.assertRaises(UnsupportedWorkbook,inspect_xlsx,data)

    def test_range(self):
        data=mutate('xl/worksheets/sheet1.xml',b'max="3"',b'max="27"')
        self.assertEqual('C:AA',inspect_xlsx(data)['findings'][0]['location'])

    def test_unresolved_reference(self):
        data=mutate('xl/_rels/workbook.xml.rels',b'sheet1.xml',b'unknown.xml')
        self.assertRaises(UnsupportedWorkbook,inspect_xlsx,data)
