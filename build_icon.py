from pathlib import Path
import tempfile,struct,subprocess as sp,sys
def chunk(kind,data):
    return kind.encode()+struct.pack('>I',8+len(data))+data
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    sp.run(['clang','-fobjc-arc','-framework','Cocoa',str(Path(__file__).with_name('icon.m')),'-o',str(root/'draw')],check=True)
    sp.run([str(root/'draw'),tmp],check=True)
    parts=[]
    for size,one,two in [(16,'icp4','ic11'),(32,'icp5','ic12'),(128,'ic07','ic13'),(256,'ic08','ic14'),(512,'ic09','ic10')]:
        for suffix,code in [('',one),('@2x',two)]:
            parts.append(chunk(code,(root/f'icon_{size}x{size}{suffix}.png').read_bytes()))
    Path(sys.argv[1]).write_bytes(chunk('icns',b''.join(parts)))
