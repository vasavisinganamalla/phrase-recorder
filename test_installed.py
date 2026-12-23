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
for v in ['Input phrases','こんにちは',None,'مرحبا']:book.active.append([v])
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
 sound();setTimeout(()=>play.textContent='Play',1800)
}
</script>""".replace('TITLE',tag)
oldlaunch=BrowserType.launch_persistent_context
def launch(self,*args,**kw):
 kw['args']+=['--mute-audio','--auto-select-tab-capture-source-by-title='+tag,'--disable-backgrounding-occluded-windows']
 return oldlaunch(self,*args,**kw)
BrowserType.launch_persistent_context=launch
oldcontent=Page.set_content
def setup(p,html,**kw):
 if 'Open your website here' in html:return p.goto('https://translate.google.com/')
 return oldcontent(p,html,**kw)
Page.set_content=setup
oldgoto=Page.goto
def goto(p,url,**kw):
 if url=='http://127.0.0.1:8765/':
    oldgoto(p,url,**kw);return
 assert url=='https://translate.google.com/'
 url='http://127.0.0.1:59991/'
 p.expose_function('sound',lambda:p.context.pages[-1].evaluate('tone()'))
 p.route(url,lambda route:route.fulfill(content_type='text/html',body=html))
 return oldgoto(p,url,**kw)
Page.goto=goto
wait=Page.wait_for_function
def wait_ready(p,expression,**kwargs):
 if expression=='window.ready===true':
    p.evaluate("""()=>{
     const real=navigator.mediaDevices.getDisplayMedia.bind(navigator.mediaDevices);
     navigator.mediaDevices.getDisplayMedia=async options=>{
        const stream=await real(options);
        const a=new AudioContext(),d=a.createMediaStreamDestination();
        const osc=a.createOscillator(),g=a.createGain();g.gain.value=0;osc.connect(g);g.connect(d);osc.start();
        window.tone=()=>{setTimeout(()=>g.gain.value=.2,900);setTimeout(()=>g.gain.value=0,1700)};
        return new MediaStream([stream.getVideoTracks()[0],d.stream.getAudioTracks()[0]])
     }
    }""")
    p.locator('#share').click()
    p.wait_for_timeout(1200)
    print(p.locator('#statusText').inner_text(),flush=True)
    kwargs['timeout']=18000
 return wait(p,expression,**kwargs)
Page.wait_for_function=wait_ready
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
app['review'].set(True)
app['target'].set('Other website')
app['mode'].set('Managed Chrome');app['change']();app['openButton'].invoke()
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
    results=r.openpyxl.load_workbook(folder/'Translations.xlsx').active
    assert results.max_column==2 and not any(c.hyperlink for row in results for c in row)
    if index in [1,2]: assert results['B2'].value=='Result こんにちは' and results['B3'].value is None and results['B4'].value=='Result مرحبا'
    if index==3:assert results['B2'].value=='Result नमस्ते'
    if index==0:assert len(files)==1 and 'REVIEW pending' in log and len(previews)==1
    if index in [1,2]:assert len(files)==2 and log.count(' OK ')==2 and len(previews)==2
    if index==3:assert len(files)==1 and len(previews)==2 and ' OK ' in log
    if index==4:assert not files and 'FAILED' in log and 'No shared tab sound' in app['status'].get()
    index+=1
    if index==len(cases):root.quit();return
    if index==2:
        assert r.openpyxl.load_workbook(xlsx).active['B4'].value=='Result مرحبا'
        app['browse']()
    if index>=3:
        app['review'].set(False)
        app['clear']();app['text'].insert('1.0','नमस्ते' if index==3 else 'silent')
    root.after(50,go)
 except BaseException as e:error.append(e);root.quit()
def go():
 if not app['available']:
    root.after(100,go);return
 app['start'].invoke();root.after(150,check)
root.after(10,go)
root.after(180000,root.quit)
root.mainloop()
root.destroy()
if error:raise error[0]
assert index==len(cases)
print('PASS installed workflow')
