"""Create synthetic examples with openpyxl, required for regeneration only."""
from pathlib import Path
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from datetime import datetime
import io,zipfile
folder=Path(__file__).resolve().parents[1]/'examples'
for hidden in [True,False]:
    book=Workbook()
    book.properties.creator='DASTA GmbH'
    book.properties.created=datetime(2026,12,22)
    table=book.active
    table.title='Order'
    for cells in [('Item','Qty','For review'),('Ring',10,'A1' if hidden else None),('Cap',2,'A2' if hidden else None),('Trial part',7,'Sample' if hidden else None),('Valve',3,'A3' if hidden else None)]:
        table.append(cells)
    if hidden:
        table.column_dimensions['C'].hidden=True
        table.row_dimensions[4].hidden=True
        table['B2'].comment=Comment('Fictional note. Verify packing unit.', 'DASTA GmbH')
        book.create_sheet('Draft')['A1']='Fictional draft'
        book['Draft'].sheet_state='veryHidden'
    else:
        table.delete_rows(4)
        table.delete_cols(3)
    for cell in table[1]:
        cell.font=Font(color="FFFFFF",bold=True)
        cell.fill=PatternFill('solid',fgColor='14345A')
    for n in (1,2,3): table.column_dimensions[get_column_letter(n)].width=22
    buf=io.BytesIO()
    book.save(buf)
    # Pin archive timestamps so regenerated examples can be compared.
    with zipfile.ZipFile(buf) as src,zipfile.ZipFile(folder/('example.xlsx' if hidden else 'values.xlsx'),'w') as dest:
        for name in src.namelist():
            data=src.read(name)
            if name=='docProps/core.xml':
                import re
                data=re.sub(rb'(modified[^>]*>)[0-9T:Z-]+<',rb'\g<1>2026-12-22T00:00:00Z<',data)
            dest.writestr(zipfile.ZipInfo(name,(2026,12,22,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
