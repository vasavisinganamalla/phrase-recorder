"""Read candidate phrase lists without depending on spreadsheet coordinates."""
from collections import defaultdict
import re
from openpyxl import load_workbook

def norm(value):
    return re.sub(r'[^a-z0-9]+',' ',value.casefold()).strip()

SOURCE={'phrase','phrases','input','inputs','input phrase','input phrases','source','source phrase','source phrases','source text','original','original text','english phrases','input text','text to translate','english source'}
OTHER={'translation','translations','translated text','translated phrases','target','target text','output','output phrases','id','index','number','notes','status','no','serial number','s no','row'}
def candidates(path):
    book=load_workbook(path,read_only=True,data_only=True)
    explicit=[];possible=[]
    try:
        for sheet in book:
            if sheet.sheet_state!='visible':continue
            cols=defaultdict(list)
            for pos,row in enumerate(sheet.iter_rows(values_only=True),1):
                for idx,val in enumerate(row):
                    if val is not None and str(val).strip():
                        cols[idx].append((pos,str(val).strip()))
            for idx,pairs in cols.items():
                positions,values=map(list,zip(*pairs))
                header=norm(values[0])
                if header in OTHER or re.match(r'^(translation|translated|target|output) ',header):continue
                named=header in SOURCE or bool(re.fullmatch(r'(?:input|source)(?: phrases?| text)?\s*\([^()]+\)',values[0],re.I))
                data=values[1:] if named else values
                if not data:continue
                if not named and len(cols)>1 and all(v.isdecimal() for v in data):continue
                label=sheet.title+'   •   '+('  /  '.join(v.replace('\n',' ')[:50] for v in data[:2]))
                (explicit if named else possible).append((label,data,{'sheet':sheet.title,'column':idx,'positions':positions[1:] if named else positions,'header':positions[0] if named else None}))
    finally:book.close()
    return explicit or possible
