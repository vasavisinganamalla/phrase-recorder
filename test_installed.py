import sys,tempfile,os,tkinter as tk,runpy,uuid,subprocess
from pathlib import Path
from unittest.mock import patch
base=Path('/Applications/Phrase Recorder.app/Contents/Resources')
sys.path[:0]=[str(base),str(base/'packages')]
from playwright.sync_api import BrowserType,Page
import recorder as r
from tkinter import messagebox
tag='RecorderFixture'+uuid.uuid4().hex
rootdir=tempfile.TemporaryDirectory()
home=Path(rootdir.name)
(home/'Desktop').mkdir()
patch.object(Path,'home',return_value=home).start()
book=r.openpyxl.Workbook()
for v in ['Header','First',None,'Second']:book.active.append([v])
xlsx=home/'fixture.xlsx';book.save(xlsx)
html="""<title>TITLE</title><style>body{font:32px system-ui}textarea,button{font:inherit}</style>
<textarea></textarea><button id="send">Send</button><output>stale</output>
<button id="src" aria-label="Listen to source text">Source</button><button id="play" aria-label="Listen to translation">Play</button>
<script>
const field=document.querySelector('textarea'),out=document.querySelector('output');
send.onclick=()=>{setTimeout(()=>out.textContent='Result '+field.value,700)};
play.onclick=()=>{
 if(out.textContent!=='Result '+field.value||field.value==='silent')return;
 play.textContent='Pause';
 const a=new AudioContext(),o=a.createOscillator(),g=a.createGain();
 g.gain.value=.08;o.connect(g);g.connect(a.destination);o.start(a.currentTime+.9);o.stop(a.currentTime+1.7);
 o.onended=()=>{play.textContent='Play';a.close()}
}
</script>""".replace('TITLE',tag)
oldlaunch=BrowserType.launch
def launch(self,**kw):
 kw['args']+=['--auto-select-tab-capture-source-by-title='+tag,'--disable-backgrounding-occluded-windows']
 return oldlaunch(self,**kw)
BrowserType.launch=launch
oldgoto=Page.goto
def goto(p,url,**kw):
 if url=='http://127.0.0.1:8765/':
    oldgoto(p,url,**kw);p.locator('#share').click()
    p.wait_for_function('window.ready',polling=100,timeout=15000);return
 assert url=='http://127.0.0.1:59991/'
 p.route(url,lambda route:route.fulfill(content_type='text/html',body=html))
 return oldgoto(p,url,**kw)
Page.goto=goto
oldrun=subprocess.run
previews=[]
def sub(cmd,*a,**kw):
 if isinstance(cmd,list) and cmd[0]=='open':
    p=Path(cmd[1]);r.validate(p);previews.append(p)
    return subprocess.CompletedProcess(cmd,0)
 return oldrun(cmd,*a,**kw)
subprocess.run=sub
with patch.object(tk.Tk,'mainloop',lambda self:None):
 app=runpy.run_path(str(base/'app.py'))['launch'].__globals__
root=app['root']
app['filedialog'].askopenfilename=lambda **kw:str(xlsx)
app['browse']()
app['target'].set('Other website');app['change']()
app['url'].insert(0,'http://127.0.0.1:59991/')
app['simpledialog'].askstring=lambda *a,**kw:'English-Spanish'
messagebox.askokcancel=lambda *a,**kw:True
messagebox.showerror=lambda *a,**kw: (_ for _ in ()).throw(RuntimeError(str(a)))
seen=[]
def yes(title,prompt,**kw):
 if title=='Review first clip':
    assert len(previews)>len(seen)
    seen.append(previews[-1])
    return len(seen)!=1
 return True
messagebox.askyesno=yes
cases=['excel-decline','excel-approve','resume','paste','silent']
index=0
error=[]
def check():
 global index
 try:
    if str(app['start']['state'])!='normal':
        root.after(150,check);return
    folder=app['folder'];log=(folder/'progress.log').read_text() if (folder/'progress.log').exists() else ''
    files=[x for x in folder.glob('*.mp4') if 'unverified' not in x.name]
    print(cases[index],app['status'].get(),len(files),len(previews),log[:20],flush=True)
    assert folder.parent==home/'Desktop'
    if index==0:assert len(files)==1 and 'REVIEW pending' in log and len(previews)==1
    if index in [1,2]:assert len(files)==2 and log.count(' OK ')==2 and len(previews)==2
    if index==3:assert len(files)==1 and len(previews)==3 and ' OK ' in log
    if index==4:assert not files and 'FAILED' in log and 'No shared tab sound' in app['status'].get()
    index+=1
    if index==len(cases):root.quit();return
    if index>=3:
        app['text'].delete('1.0','end');app['text'].insert('1.0','Pasted' if index==3 else 'silent')
    root.after(50,go)
 except BaseException as e:error.append(e);root.quit()
def go():
 app['start'].invoke();root.after(150,check)
root.after(10,go)
root.after(180000,root.quit)
root.mainloop()
root.destroy()
if error:raise error[0]
assert index==len(cases)
print('PASS installed workflow')
