from pathlib import Path
from tempfile import TemporaryDirectory
from inputs import candidates
from results import Results
from recorder import digest,pending,checkpoint
from openpyxl import Workbook,load_workbook
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    src=root/'source.xlsx'
    w=Workbook()
    for row in [('Input phrases','Notes'),('こんにちは','keep'),(None,'gap'),('こんにちは','duplicate'),('مرحبا','other')]:w.active.append(row)
    w.create_sheet('Other')['C8']='preserve'
    w.save(src)
    _,rows,where=candidates(src)[0]
    origin=dict(where,path=str(src),digest=digest(src))
    out=Results(root,rows,origin)
    jobs=out.jobs(pending,root,rows,'')
    for i,phrase,path in jobs:
        if i==2:
            checkpoint(root,i,'FAILED','Timeout')
            continue
        path.write_text('synthetic')
        out.put(i,{1:'¿Hola? ¡Sí!',3:'नमस्ते।'}[i])
        out.save()
        checkpoint(root,i,'OK',digest(path))
    resumed=Results(root,rows,origin)
    todo=resumed.jobs(pending,root,rows,'')
    assert [j[0] for j in todo]==[2]
    assert resumed.sheet['B4'].value is None
    resumed.put(2,'=一。');resumed.save()
    book=load_workbook(resumed.path)
    assert book['Other']['C8'].value=='preserve'
    assert [book.active[f'B{row}'].value for row in range(2,6)]==['¿Hola? ¡Sí!',None,'=一。','नमस्ते।']
    assert book.active['B4'].data_type=='s' and book.active['C4'].value=='duplicate'
    assert digest(src)==origin['digest'] and not any(c.hyperlink for row in book.active for c in row)
    try:resumed.put(2,'')
    except ValueError:pass
    else:raise AssertionError('empty output accepted')
    print('Duplicate rows, blank gaps, exact multilingual punctuation, failure and resume, adjacent data, original hash and other sheet passed.')
