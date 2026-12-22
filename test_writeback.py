from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from openpyxl import Workbook,load_workbook
from inputs import candidates
from results import identify,Results,stable,filehash
with TemporaryDirectory() as tmp,patch.object(Path,'home',return_value=Path(tmp)):
    home=Path(tmp)
    for mode in ['normal','locked','edited','occupied']:
        folder=home/mode;folder.mkdir()
        p=home/(mode+'.xlsx')
        book=Workbook()
        for text in ['東京',None,'東京','مرحبا']:book.active.append([text])
        if mode=='occupied':book.active['B1']='keep'
        book.create_sheet('Notes')['C3']='preserve'
        book.save(p)
        _,rows,where=candidates(p)[0]
        info=identify(p,where)
        results=Results(folder,rows,info)
        results.put(1,'Tokio!');results.save()
        if mode=='locked':p.with_name('~$'+p.name).touch()
        if mode=='edited':book.active['D5']='new edit';book.save(p)
        previous=filehash(p)
        results.sync_source()
        if mode=='normal':
            assert filehash(results.backup)==previous
            assert load_workbook(p).active['B1'].value=='Tokio!'
            again=identify(p,candidates(p)[0][2])
            assert stable(again)==stable(info)
            results=Results(folder,rows,again)
            results.put(2,'東京。');results.save();results.sync_source()
            saved=load_workbook(p)
            assert saved.active['B3'].value=='東京。' and saved.active['B2'].value is None and saved['Notes']['C3'].value=='preserve'
        else:assert filehash(p)==previous and results.notice==results.fallback
        print(mode,'passed')
