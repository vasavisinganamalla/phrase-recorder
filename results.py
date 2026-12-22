"""Keep approved, verbatim results separate from source files and videos."""
from pathlib import Path
import json,uuid,hashlib,shutil,os
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Alignment,Font,PatternFill
from openpyxl.utils import get_column_letter

def literal(cell,value):
    if len(value)>32767:raise ValueError('Text exceeds the Excel cell limit.')
    cell.value=value
    cell.data_type='s'
    cell.alignment=Alignment(vertical='center',wrap_text=True)

def filehash(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def registry(path):
    directory=Path.home()/'Library/Application Support/PhraseRecorder/sources'
    directory.mkdir(parents=True,exist_ok=True)
    return directory/(hashlib.sha256(str(path.resolve()).encode()).hexdigest()+'.json')

def identify(path,where):
    current=filehash(path)
    info=dict(where,path=str(path),digest=current)
    state=registry(path)
    if state.exists():
        meta=json.loads(state.read_text())
        if meta.get('current')==current and Path(meta['backup']).is_file() and meta.get('sheet')==where['sheet'] and meta.get('column')==where['column']:
            info.update(original=meta['original'],backup=meta['backup'],batch=meta['batch'])
    return info

def stable(origin):
    if not isinstance(origin,dict):return origin
    return [origin['path'],origin.get('original',origin['digest']),origin['sheet'],origin['column'],origin['positions']]

class Results:
    def __init__(self,folder,rows,origin):
        self.folder,self.rows=folder,rows
        self.src=None
        self.notice=''
        self.fallback='Source left unchanged. Open the separate Translations workbook in Show results.'
        self.state=folder/'.translations.json'
        self.values=json.loads(self.state.read_text()) if self.state.exists() else {}
        if isinstance(origin,dict):
            src=Path(origin['path'])
            if filehash(src)!=origin['digest']:raise ValueError('The workbook changed. Choose it again.')
            base=Path(origin.get('backup',src))
            self.expected=origin['digest']
            self.original=origin.get('original',self.expected)
            if filehash(base)!=self.original:raise ValueError('The backup changed. Select a clean input file.')
            self.book=load_workbook(base,keep_vba=src.suffix.lower()=='.xlsm')
            self.src=src
            self.backup=base if base!=src else None
            if origin.get('batch',str(folder))!=str(folder) or src.suffix.lower()!='.xlsx' or src.is_symlink():
                self.src=None;self.notice=self.fallback
            self.sheet=self.book[origin['sheet']]
            self.col=origin['column']+1
            self.positions=origin['positions']
            header=origin['header']
            if self.sheet.max_column>self.col and any(self.sheet.cell(i,self.col+1).value is not None for i in range(1,self.sheet.max_row+1)):
                self.src=None;self.notice=self.fallback
                if self.sheet.tables or self.sheet.merged_cells.ranges:
                    raise ValueError('A table or merge prevents safe insertion. Paste the input list instead.')
                self.sheet.insert_cols(self.col+1)
            ext=src.suffix.lower()
        else:
            self.book=Workbook()
            self.sheet=self.book.active
            self.sheet.title='Phrases'
            self.col=1;header=1
            self.positions=list(range(2,2+len(rows)))
            literal(self.sheet['A1'],'Input phrases')
            for pos,text in zip(self.positions,rows):literal(self.sheet.cell(pos,1),text)
            ext='.xlsx'
        self.path=folder/('Translations'+ext)
        self.guard=folder/'.translations-checksum'
        if self.path.exists() and (not self.guard.exists() or self.guard.read_text()!=filehash(self.path)):
            raise ValueError('The results workbook was edited. Move it aside before resuming to preserve your changes.')
        if header:
            c=self.sheet.cell(header,self.col+1)
            literal(c,'Output as displayed')
            c.font=Font(name='Helvetica Neue',size=10,bold=True,color='FFFFFF')
            c.fill=PatternFill('solid',fgColor='233B50')
        for index in [self.col,self.col+1]:
            dim=self.sheet.column_dimensions[get_column_letter(index)]
            dim.width=max(dim.width or 0,54)
        for i,pos in enumerate(self.positions,1):
            if str(i) in self.values:self.put(i,self.values[str(i)])
    def put(self,i,value):
        if not value.strip():raise ValueError('No visible output. This phrase needs review.')
        pos=self.positions[i-1]
        literal(self.sheet.cell(pos,self.col+1),value)
        self.values[str(i)]=value
        height=self.sheet.row_dimensions[pos]
        height.height=max(height.height or 0,min(405,18*(1+max(len(value),len(self.rows[i-1]))//35)))
    def save(self):
        tmp=self.folder/('.'+uuid.uuid4().hex+self.path.suffix)
        self.book.save(tmp)
        if self.path.exists() and (not self.guard.exists() or filehash(self.path)!=self.guard.read_text()):
            tmp.unlink()
            raise ValueError('Results changed outside the recorder. Move your edited copy aside before resuming.')
        tmp.replace(self.path)
        self.guard.write_text(filehash(self.path))
        temp=self.state.with_suffix('.tmp')
        temp.write_text(json.dumps(self.values,ensure_ascii=False))
        temp.replace(self.state)
    def jobs(self,pending,folder,rows,prefix):
        jobs=list(pending(folder,rows,prefix))
        missing={i for i,_,_ in jobs}
        for i in range(1,len(rows)+1):
            if i in missing:
                self.values.pop(str(i),None)
                self.sheet.cell(self.positions[i-1],self.col+1).value=None
            elif str(i) not in self.values:
                jobs.append((i,rows[i-1],folder/f'{prefix}{i:04d}.mp4'))
        jobs.sort()
        self.save()
        return jobs

    def sync_source(self):
        if not self.src:return
        src=self.src
        tmp=src.with_name('.'+uuid.uuid4().hex+'.xlsx')
        try:
            locks=[src.with_name('~$'+src.name),src.with_name('.~lock.'+src.name+'#')]
            if any(q.exists() for q in locks) or filehash(src)!=self.expected:raise OSError
            if self.backup is None:
                directory=self.folder/'Original workbook'
                directory.mkdir(exist_ok=True)
                self.backup=directory/src.name
                if not self.backup.exists():
                    with src.open('rb') as source,self.backup.open('xb') as dest:shutil.copyfileobj(source,dest)
                if filehash(self.backup)!=self.original:raise OSError
            shutil.copy2(self.path,tmp)
            os.chmod(tmp,src.stat().st_mode & 0o777)
            if any(q.exists() for q in locks) or filehash(src)!=self.expected:raise OSError
            next_hash=filehash(tmp)
            tmp.replace(src)
            self.expected=next_hash
            registry(src).write_text(json.dumps(dict(original=self.original,current=self.expected,backup=str(self.backup),batch=str(self.folder),sheet=self.sheet.title,column=self.col-1)))
            self.notice='Saved beside your inputs. The backup and separate MP4s are in Show results.'
        except OSError:
            self.src=None
            self.notice=self.fallback
        finally:
            if tmp.exists():tmp.unlink()
