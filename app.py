import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
import threading,sys,subprocess
import recorder as r
import native,json,queue,bridge

from inputs import candidates
root=tk.Tk()
root.title('Phrase Recorder')
root.geometry('710x700')
root.minsize(680,670)
bg='#f5f7fb'; ink='#172d46'; muted='#52647a'; blue='#1659be'
root.configure(bg=bg)
box=tk.Frame(root,bg=bg,padx=28,pady=16)
box.pack(fill='both',expand=True)
box.columnconfigure(0,weight=1)
box.rowconfigure(5,weight=1)
def line(widget,row,sticky='ew'):
    widget.grid(row=row,column=0,sticky=sticky,pady=4)
    return widget
def label(parent,value,size=14,color=ink,bold=False,**kwargs):
    return tk.Label(parent,text=value,anchor='w',justify='left',fg=color,bg=bg,font=('Helvetica Neue',size,'bold' if bold else 'normal'),**kwargs)
def title(number,name,row):
    frame=line(tk.Frame(box,bg=bg),row)
    badge=tk.Canvas(frame,width=26,height=26,bg=bg,highlightthickness=0)
    badge.create_oval(1,1,25,25,fill=blue,outline='')
    badge.create_text(13,13,text=number,fill='white',font=('Helvetica Neue',14,'bold'))
    badge.pack(side='left')
    label(frame,name,17,ink,True).pack(side='left',padx=8)
    return frame
top=line(tk.Frame(box,bg=bg),0)
label(top,'Phrase Recorder',27,ink,True).pack(side='left')
label(top,'Excel + MP4   /   Desktop',13,muted,True).pack(side='right')
title('1','Add your phrases',1)
file=None
loaded=[]
origin='pasted'
folder=Path.home()/'Desktop'
cancel=threading.Event()
status=tk.StringVar(value='Google Sheets? Copy one column without its header and paste it above.')
def choose_list(options):
    if len(options)==1:return options[0]
    window=tk.Toplevel(root);window.title('Choose your phrases');window.geometry('650x345')
    ttk.Label(window,text='Which list contains the original phrases?',font=('Helvetica Neue',17,'bold')).pack(anchor='w',padx=16,pady=14)
    choices=tk.Listbox(window,selectmode='single',exportselection=False,font=('Helvetica Neue',14))
    for option in options:choices.insert('end',option[0])
    choices.pack(fill='both',expand=True,padx=16)
    result=[]
    def accept():
        if choices.curselection():
            result.append(options[choices.curselection()[0]]);window.destroy()
    ttk.Button(window,text='Use selected list',command=accept).pack(anchor='e',padx=16,pady=12)
    window.transient(root);window.grab_set();root.wait_window(window)
    return result[0] if result else None
def browse():
    global file,loaded,origin
    name=filedialog.askopenfilename(filetypes=[('Excel','*.xlsx *.xlsm')])
    if not name:return
    try:
        options=candidates(name)
        if not options:raise ValueError('No input phrases found in visible sheets.')
        selected=choose_list(options)
        if not selected:return
        _,loaded,where=selected
        file=Path(name)
        origin=identify(file,where)
        filelabel.set(file.name[:29])
        text.configure(state='normal')
        text.delete('1.0','end')
        text.insert('1.0','\n'.join(x.replace('\n',' ') for x in loaded))
        text.configure(state='disabled')
        update_count()
    except Exception as e:messagebox.showerror('Workbook',str(e))
def clear():
    global file,loaded,origin
    file=None;loaded=[];origin='pasted'
    text.configure(state='normal')
    text.delete('1.0','end')
    filelabel.set('or paste one phrase per line below')
    text.focus_set();update_count()
def values():
    return loaded[:] if file else [x.strip() for x in text.get('1.0','end').splitlines() if x.strip()]
def update_count(*args):
    n=len(values())
    count.set(f'{n} phrase'+('' if n==1 else 's'))
    if str(start['state'])!='disabled':status.set('Ready to record.' if n else 'Ready for manual recording. Add phrases for automatic playback.')
    text.edit_modified(False)
bar=line(tk.Frame(box,bg=bg),2)
ttk.Button(bar,text='Choose Excel…',command=browse).pack(side='left')
filelabel=tk.StringVar(value='or paste one phrase per line below')
label(bar,'',14,muted,textvariable=filelabel).pack(side='left',padx=8)
ttk.Button(bar,text='Clear',command=clear).pack(side='right')
count=tk.StringVar(value='0 phrases')
label(bar,'',14,blue,True,textvariable=count).pack(side='right',padx=6)
panel=line(tk.Frame(box,bg='white',highlightbackground='#cad6e6',highlightthickness=1),5,'nsew')
text=tk.Text(panel,height=5,wrap='word',font=('Helvetica Neue',16),padx=14,pady=10,spacing3=5,bg='white',fg=ink,insertbackground=ink,highlightthickness=0,borderwidth=0)
scroll=ttk.Scrollbar(panel,command=text.yview)
scroll.pack(side='right',fill='y');text.configure(yscrollcommand=scroll.set);text.pack(fill='both',expand=True)
text.bind('<<Modified>>',lambda e:update_count() if text.edit_modified() else None)
targets=['Google Translate','ChatGPT','DeepL','Helen','CTT','K2 Translate','Other website','Mac application']
from results import identify
requests=queue.Queue()
selected=tk.StringVar(value='Temporary profile only. For your own profile choose Current Chrome tab.')
available={}
def update_tabs(items):
    global available
    available=items
    tabs['values']=list(items)
    if not items and mode.get()=='Managed Chrome':
        selected.set('No managed tabs. Choose Current Chrome tab for your existing profile.')
        progress['value']=0
        return
    if selected.get() not in items:
        selected.set(next(iter(items)) if len(items)==1 else 'Choose your website tab' if items else 'Open a site in the recorder Chrome window')
def open_target(page,action):
    if action=='Google Translate':
        page.goto('https://translate.google.com/',wait_until='domcontentloaded')
    elif action=='CTT':
        page.goto('https://www.caretotranslate.com/learn/try-the-app',wait_until='domcontentloaded')
    else:
        page.set_content('<title>Phrase Recorder</title><main style="font:24px system-ui;margin:12vh auto;max-width:720px"><h1>Open your website here</h1>Use the address bar, sign in and select the languages. Return to Phrase Recorder when ready.</main>')

def activate_target(context,known,action):
    page=known.get(action)
    if page is None or page.is_closed() or (action=='Google Translate' and r.urlsplit(page.url).hostname!='translate.google.com'):
        page=context.new_page()
        known[action]=page
        open_target(page,action)
    page.bring_to_front()
    return page

def browser_loop():
    while True:
        action=requests.get()
        if not isinstance(action,str):
            root.after(0,finish,'Selected tab closed. Choose Current Chrome tab for your regular profile.')
            continue
        try:
            with r.sync_playwright() as pw:
                context=pw.chromium.launch_persistent_context('',channel='chrome',headless=False,no_viewport=True,args=['--start-maximized','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
                page=context.pages[0] if context.pages else context.new_page()
                try:open_target(page,action)
                except Exception:root.after(0,finish,'Page unavailable. Select another open tab or use Current Chrome tab.')
                known={action:page}
                last=None
                while context.pages:
                    items={};lookup={}
                    for idx,p in enumerate(context.pages):
                        if p.is_closed() or not p.url.startswith(('https://','http://')) or p.url.startswith('http://127.0.0.1:8765/'):continue
                        try:key=f'{idx+1}. {p.title()[:45]}  ·  {r.urlsplit(p.url).hostname}'
                        except Exception:continue
                        items[key]=id(p);lookup[id(p)]=p
                    if items!=last:
                        root.after(0,update_tabs,items)
                        if last is not None:
                            fresh=[k for k,v in items.items() if v not in last.values()]
                            if len(fresh)==1:root.after(0,selected.set,fresh[0])
                        last=items
                    try:job=requests.get(timeout=.35)
                    except queue.Empty:
                        try:context.pages[0].wait_for_timeout(25)
                        except Exception:pass
                        continue
                    if isinstance(job,str):
                        try:opened=activate_target(context,known,job)
                        except Exception:
                            root.after(0,finish,'Page unavailable. Select another tab or choose Current Chrome tab.')
                            continue
                        for key,value in items.items():
                            if value==id(opened):root.after(0,selected.set,key)
                        continue
                    ident,rows,identity,preview=job
                    root.after(0,status.set,'Checking the selected tab and playback controls…')
                    msg=''
                    try:
                        page=lookup.get(ident)
                        if not page:raise ValueError('Selected tab closed. Select the correct tab again.')
                        page.bring_to_front()
                        r.run_page(context,page,rows,page.evaluate('location.origin+location.pathname'),Path.home()/'Desktop',identity,ask,lambda *a:root.after(0,show,*a),cancel.is_set,preview)
                    except KeyboardInterrupt:msg='Stopped. Start again with the same settings to resume.'
                    except Exception as e:msg='Stopped. '+str(e).split('Call log:')[0][:210]
                    finally:
                        for tab in list(context.pages):
                            if getattr(tab,'_phrase_control',False) and tab.url=='http://127.0.0.1:8765/':
                                try:tab.close()
                                except Exception:pass
                        root.after(0,finish,msg)
        except Exception as exc:
            root.after(0,finish,'Temporary Chrome closed. Choose Current Chrome tab to use your existing profile.')
        finally:root.after(0,update_tabs,{})
threading.Thread(target=browser_loop,daemon=True).start()
sitebar=title('2','Target',6)
mode=ttk.Combobox(sitebar,values=['Current Chrome tab','Managed Chrome','Mac app'],state='readonly',width=19)
mode.current(0);mode.pack(side='left',padx=5)
target=ttk.Combobox(sitebar,values=targets[:-1],state='readonly',width=18)
target.current(0);target.pack(side='left')
appChoice=ttk.Combobox(sitebar,state='readonly',width=24)
choices={}
openButton=ttk.Button(sitebar,text='New profile',command=lambda:requests.put(target.get()))
tabs=line(ttk.Combobox(box,state='readonly',textvariable=selected),7)
def setup_extension():
    path=Path(__file__).resolve().parent/'extension'
    subprocess.Popen(['open',str(path)])
    messagebox.showinfo('One-time Chrome setup','In your chosen Chrome profile, open chrome://extensions. Enable Developer mode, click Load unpacked and choose the extension folder just opened in Finder. Drag that folder into the chooser if needed. Pin Phrase Recorder. Do not enable remote debugging.')
setupButton=ttk.Button(sitebar,text='Extension setup',command=setup_extension)
def change(*args):
    global choices
    if args and str(start['state'])!='disabled':
        progress['value']=0
        status.set('Use the selected profile in your regular Chrome window.' if mode.get()=='Current Chrome tab' else 'Select a target before starting.')
    setupButton.pack_forget()
    if mode.get()=='Current Chrome tab':
        mode.configure(width=19)
        appChoice.pack_forget();target.pack_forget();tabs.grid_remove();openButton.pack_forget()
        setupButton.pack(side='right')
        guide.set('Use your usual Chrome profile. Click Start recording, then connect the extension in that tab. Helen detects the Caregiver and Patient languages automatically. For CTT, unlock the demo first.')
        return
    mode.configure(width=15)
    if mode.get()=='Mac app':
        target.pack_forget();tabs.grid_remove();openButton.pack_forget()
        appChoice.pack(side='left')
        try:choices=native.apps()
        except Exception:choices={}
        appChoice['values']=sorted(choices)
        appChoice.set('Choose an open app')
        guide.set('Experimental. Keep one window open in the selected app. Select its languages, then Start recording. Allow Accessibility and screen recording if asked.')
    else:
        appChoice.pack_forget();target.pack(side='left');openButton.pack(side='right');tabs.grid()
        guide.set('New profile opens a temporary Chrome session with separate sign-in. To keep your tabs and account, choose Current Chrome tab instead.')
        if target.get()=='CTT':
            guide.set('Choose Current Chrome tab for CTT. Unlock the public demo yourself, choose both languages and connect the extension.')
mode.bind('<<ComboboxSelected>>',change)
guide=tk.StringVar()
review=tk.BooleanVar(value=False)
reviewbar=title('3','Record and save',8)
tk.Checkbutton(reviewbar,text='Review first clip before continuing',variable=review,bg=bg,fg=ink,selectcolor='white',activebackground=bg,activeforeground=ink,font=('Helvetica Neue',14)).pack(side='right')
line(label(box,'',15,muted,textvariable=guide,wraplength=585),9)
target.bind('<<ComboboxSelected>>',change)
change()
progress=line(ttk.Progressbar(box,maximum=100),10)
line(label(box,'',14,blue,True,textvariable=status,wraplength=590),11)
buttons=line(tk.Frame(box,bg=bg),12)
def show(*args):
    global folder
    msg=' '.join(map(str,args))
    if args[0]=='Saving to': folder=args[1]
    if msg.startswith('Code '):guide.set('Connect on your chosen translator tab. For manual recording, wait for the Recording message, then play the tab yourself.')
    if msg.startswith('Recording ') and '/' in msg:guide.set('Keep the target window open and avoid other sounds. Stop after clip keeps approved recordings. Show results opens this batch.')
    if msg.startswith('Recording ') and '/' in msg:
        n,total=map(int,msg.split()[1].split('/'))
        progress['value']=100*(n-1)/total
    if msg.startswith('All clips'):
        msg='Complete. Your results are on the Desktop.'
        progress['value']=100
        guide.set('Your workbook contains the input and exact displayed output. Open Show results for the workbook and separate MP4s.')
    if msg.startswith('Review pending'):guide.set('Your video is saved. Start with the same phrases and settings to record it again. Earlier approved clips are kept.')
    status.set(msg)
def dialog(prompt):
    status.set('Waiting for your response. '+prompt[:125])
    root.deiconify();root.lift();root.attributes('-topmost',True)
    root.after(700,lambda:root.attributes('-topmost',False))
    root.update_idletasks()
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
    stop.configure(text='Stop after clip')
    start.configure(state='normal')
    stop.configure(state='disabled')
    if msg:
        progress['value']=0
        if 'TargetClosedError' in msg or 'Target page, context or browser has been closed' in msg:
            msg='The temporary Chrome session closed. Choose Current Chrome tab for your usual profile. Your phrases are still loaded.'
        status.set(msg)
    elif status.get().startswith(('Setting up','Waiting for','Code ')):status.set('Setup ended. Select the tab and click Start recording again.')
def worker(rows,site,identity,preview):
    msg=''
    try:
        if site=='existing':
            bridge.run(rows,identity,lambda *a:root.after(0,show,*a),cancel.is_set,ask,preview)
            root.after(0,finish,'')
            return
        runner=native.run if isinstance(site,tuple) else r.run
        runner(rows,site,Path.home()/'Desktop',identity,ask,lambda *a:root.after(0,show,*a),cancel.is_set,preview)
    except KeyboardInterrupt:msg='Stopped. Start again with the same settings to resume.'
    except Exception as e:msg='Stopped. '+str(e).split('Call log:')[0][:220]
    root.after(0,finish,msg)
def launch():
    try:
        rows=values()
        identity=origin
        if file and r.digest(file)!=origin['digest']:
            updated=identify(file,{k:origin[k] for k in ('sheet','column','positions','header')})
            if 'backup' not in updated:raise ValueError('The workbook changed. Choose it again to refresh the preview.')
            identity=updated
        if not rows and mode.get()!='Current Chrome tab':raise ValueError('Paste one column of phrases from Google Sheets, or download Microsoft Excel (.xlsx) and choose that file.')
        if any('\t' in x for x in rows):raise ValueError('Paste just one column.')
        name=target.get()
        site=None
        if mode.get()=='Current Chrome tab':
            name='Chrome tab';site='existing'
            stop.configure(text='Stop after clip' if rows else 'Stop recording')
        elif mode.get()=='Mac app':
            name=appChoice.get()
            if name not in choices:raise ValueError('Select an open Mac application first.')
            site=(name,choices[name])
        else:
            site=available.get(selected.get())
            if not site:raise ValueError('Click New profile here. Open the translator in that window and select its tab. Your regular Chrome tabs are separate.')
            if selected.get().endswith(' ·  docs.google.com'):raise ValueError('Google Sheets is the input. Copy one column into Phrase Recorder and select the translator as your target.')
            if name=='Google Translate' and not selected.get().endswith(' ·  translate.google.com'):raise ValueError('Select your Google Translate tab or click New profile to open it.')
        cancel.clear()
        guide.set('Confirm the selected target and share tab audio when prompted. Keep the window open. The batch runs automatically after setup.')
        progress['value']=0
        start.configure(state='disabled')
        stop.configure(state='normal')
        status.set(f'Setting up {name} for {len(rows)} phrases…')
        if site=='existing' or isinstance(site,tuple):threading.Thread(target=worker,args=(rows,site,identity,review.get()),daemon=True).start()
        else:requests.put((site,rows,identity,review.get()))
    except Exception as e:messagebox.showerror('Check input',str(e))
start=ttk.Button(buttons,text='Start recording',command=launch,default='active',width=18)
start.pack(side='left')
stop=ttk.Button(buttons,text='Stop after clip',command=cancel.set,state='disabled')
stop.pack(side='left',padx=8)
ttk.Button(buttons,text='Show results',command=lambda:subprocess.Popen(['open',str(folder)])).pack(side='right')
if '--smoke-test' in sys.argv:
    root.after(500,lambda:(print('GUI ready',root.winfo_width(),root.winfo_height(),flush=True),root.destroy()))
root.mainloop()
