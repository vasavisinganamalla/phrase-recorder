from inputs import candidates
from openpyxl import Workbook
from tempfile import TemporaryDirectory
from pathlib import Path
with TemporaryDirectory() as d:
    def read(rows):
        b=Workbook()
        for row in rows:b.active.append(row)
        path=Path(d)/'sample.xlsx';b.save(path)
        return [c[1] for c in candidates(path)]
    assert read([['First'],[None],['Second']])==[['First','Second']]
    assert read([['Phrases'],['First'],['Second']])==[['First','Second']]
    assert read([['Translation','Input phrases'],['Hola','Hi']])==[['Hi']]
    assert read([['Source text','Translation (Spanish)'],['Yes','Sí']])==[['Yes']]
    assert read([['Hello','Hola'],['Yes','Sí']])==[['Hello','Yes'],['Hola','Sí']]
    assert read([[None,None],['','世界']])==[['世界']]
    assert read([['INPUT (ENGLISH)'],['Hello']])==[['Hello']]
    print('Seven import tests passed')
