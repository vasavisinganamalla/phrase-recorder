import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
import threading,sys,subprocess
import recorder as r
import native,json

root=tk.Tk()
root.title('Phrase Recorder')
root.geometry('730x760')
root.minsize(650,660)
box=ttk.Frame(root,padding=24)
box.pack(fill='both',expand=True)
box.columnconfigure(0,weight=1)
box.rowconfigure(5,weight=1)
def line(widget,row,sticky='ew'):
    widget.grid(row=row,column=0,sticky=sticky,pady=5)
    return widget
line(ttk.Label(box,text='Phrase Recorder',font=('Helvetica Neue',25,'bold')),0)
line(ttk.Label(box,text='1   Choose Excel or paste one phrase per line. Skip the header.'),1)
file=None
folder=Path.home()/'Desktop'
cancel=threading.Event()
status=tk.StringVar(value='Ready')
def browse():
    global file
    name=filedialog.askopenfilename(filetypes=[('Excel','*.xlsx *.xlsm')])
    if not name:return
    try:
        book=r.openpyxl.load_workbook(name,read_only=True,data_only=True)
        sheet['values']=book.sheetnames
        sheet.current(0)
        book.close()
        file=Path(name)
        filelabel.set(file.name)
        text.delete('1.0','end')
    except Exception as e: messagebox.showerror('Workbook',str(e))
bar=line(ttk.Frame(box),2)
ttk.Button(bar,text='Choose Excel…',command=browse).pack(side='left')
filelabel=tk.StringVar(value='No workbook selected')
ttk.Label(bar,textvariable=filelabel).pack(side='left',padx=8)
opts=line(ttk.Frame(box),3)
def option(label,width,value):
    ttk.Label(opts,text=label).pack(side='left')
    item=ttk.Entry(opts,width=width)
    item.insert(0,value)
    item.pack(side='left',padx=6)
    return item
sheet=ttk.Combobox(opts,state='readonly',width=18)
sheet.pack(side='left',padx=4)
column=option('Column',4,'A')
startrow=option('First row',5,'2')
line(ttk.Label(box,text='Pasted phrases take priority over Excel. Omit the header.'),4)
text=line(tk.Text(box,height=7,wrap='word',font=('Helvetica Neue',15),padx=8,pady=8),5,'nsew')
targets=['Google Translate','ChatGPT','DeepL','Helen','CTT','K2 Translate','Other website','Mac application']
profiles=Path.home()/'Library/Application Support/PhraseRecorder/sites.json'
links=json.loads(profiles.read_text()) if profiles.exists() else {}
google='https://translate.google.com/?sl=en&tl=es&op=translate'
links.setdefault('Google Translate',google)
sitebar=line(ttk.Frame(box),6)
ttk.Label(sitebar,text='2   Target   ').pack(side='left')
target=ttk.Combobox(sitebar,values=targets,state='readonly',width=21)
target.current(0)
target.pack(side='left')
hint=tk.StringVar(value='Google Translate • tested in English')
ttk.Label(sitebar,textvariable=hint).pack(side='left',padx=8)
def change(*args):
    name=target.get()
    url.configure(state='normal')
    url.delete(0,'end')
    url.insert(0,links.get(name,''))
    if name=='Mac application':
        url.configure(state='disabled')
        hint.set('Experimental • one open window')
        guide.set('3   Open one app window. Choose Start, then select the app. Allow Accessibility and Screen & System Audio Recording if requested. Teach the field and Play by hovering. Only standard controls work.')
    else:
        hint.set('Tested • English interface' if name==targets[0] else 'Needs setup • enter website URL below')
        guide.set('3   Click Start, then log in and choose languages in Chrome. Return here to confirm controls. Share only that Chrome tab with audio. Review the first video before continuing. Use the same settings to resume.')

url=line(ttk.Entry(box),7)
guide=tk.StringVar()
line(ttk.Label(box,textvariable=guide,wraplength=620,justify='left'),11)
target.bind('<<ComboboxSelected>>',change)
change()
progress=line(ttk.Progressbar(box,maximum=100),8)
line(ttk.Label(box,textvariable=status,wraplength=535),9)
buttons=line(ttk.Frame(box),10)
def show(*args):
    global folder
    msg=' '.join(map(str,args))
    if args[0]=='Saving to': folder=args[1]
    if msg.startswith('Recording '):guide.set('Keep the target window open and avoid other sounds. Review the first video when it opens. Stop after clip keeps approved recordings. Show videos opens this batch.')
    if msg.startswith('Recording '):
        n,total=map(int,msg.split()[1].split('/'))
        progress['value']=100*(n-1)/total
    if msg.startswith('All clips'):progress['value']=100
    if msg.startswith('Review pending'):guide.set('Your video is saved. Start with the same phrases and settings to record it again. Earlier approved clips are kept.')
    status.set(msg)
def dialog(prompt):
    root.lift()
    if prompt.startswith(('Hover','Prepare')):
        if messagebox.askokcancel('Teach controls',prompt):return ''
    elif prompt.startswith('Log in'):
        if messagebox.askokcancel('Set up Chrome','Log in and select your languages and voice in Chrome. Click OK here when ready.'):return ''
    elif prompt.startswith('Type START'):
        if messagebox.askokcancel('Start recording','Record the selected app window and app audio? Close other windows and silence other sounds in this app.' if 'selected app' in prompt else 'Check that the preview shows the correct website tab with audio. Start recording?'):return 'START'
    elif prompt.startswith('Check picture'):
        if messagebox.askyesno('Review first clip','Watch the first video. Is the voice, picture and ending correct? Close the player and choose Yes to continue.'):return 'GO'
        return 'REVIEW'
    elif prompt.startswith('Reuse'):
        return 'y' if messagebox.askyesno('Confirm controls',prompt) else 'n'
    else:
        result=simpledialog.askstring('Phrase Recorder',prompt,parent=root)
        if result is not None:return result
    raise KeyboardInterrupt
def ask(prompt):
    ready=threading.Event()
    answer=[]
    def handle():
        try:answer.append(dialog(prompt))
        except KeyboardInterrupt:pass
        finally:ready.set()
    root.after(0,handle)
    ready.wait()
    if not answer or cancel.is_set():raise KeyboardInterrupt
    return answer[0]
def finish(msg):
    start.configure(state='normal')
    stop.configure(state='disabled')
    if msg:status.set(msg)
def worker(rows,site,identity):
    msg=''
    try:
        runner=native.run if isinstance(site,tuple) else r.run
        runner(rows,site,Path.home()/'Desktop',identity,ask,lambda *a:root.after(0,show,*a),cancel.is_set)
    except KeyboardInterrupt:msg='Stopped. Start again with the same settings to resume.'
    except Exception as e:msg='Stopped. '+str(e).split('Call log:')[0][:220]
    root.after(0,finish,msg)
def launch():
    try:
        rows=[v.strip() for v in text.get('1.0','end').splitlines() if v.strip()]
        identity='pasted'
        if not rows:
            if not file:raise ValueError('Choose Excel or paste some phrases.')
            col=r.column_index_from_string(column.get().strip().upper())
            row=int(startrow.get())
            if row<1:raise ValueError('First row must be positive.')
            book=r.openpyxl.load_workbook(file,read_only=True,data_only=True)
            try:rows=list(r.phrases(book[sheet.get()],col,row))
            finally:book.close()
            identity=[r.digest(file),sheet.get(),col,row]
        if not rows:raise ValueError('No phrases found.')
        if any('\t' in x for x in rows):raise ValueError('Paste just one column.')
        name=target.get()
        site=url.get().strip()
        if name=='Mac application':
            choices=native.apps()
            if not choices:raise ValueError('Open a supported app first.')
            names=sorted(choices)
            n=simpledialog.askinteger('Choose the open app','Enter its number. Only this application will be targeted.\n'+'\n'.join(f'{i+1}. {v}' for i,v in enumerate(names)),minvalue=1,maxvalue=len(names))
            if not n:return
            site=(names[n-1],choices[names[n-1]])
        else:
            parsed=r.urlsplit(site)
            if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError('Enter the full website address without credentials.')
            if name=='Google Translate' and parsed.hostname!='translate.google.com':
                raise ValueError('Choose Other website for a custom URL.')
            profiles.parent.mkdir(parents=True,exist_ok=True)
            links[name]=site
            profiles.write_text(json.dumps({k:v for k,v in links.items() if '?' not in v and '#' not in v}))
        cancel.clear()
        progress['value']=0
        start.configure(state='disabled')
        stop.configure(state='normal')
        status.set(f'Setting up {name} for {len(rows)} phrases…')
        threading.Thread(target=worker,args=(rows,site,identity),daemon=True).start()
    except Exception as e:messagebox.showerror('Check input',str(e))
start=ttk.Button(buttons,text='Start',command=launch)
start.pack(side='left')
stop=ttk.Button(buttons,text='Stop after clip',command=cancel.set,state='disabled')
stop.pack(side='left',padx=8)
ttk.Button(buttons,text='Show videos',command=lambda:subprocess.Popen(['open',str(folder)])).pack(side='right')
if '--smoke-test' in sys.argv:
    root.after(500,lambda:(print('GUI ready',root.winfo_width(),root.winfo_height(),flush=True),root.destroy()))
root.mainloop()
