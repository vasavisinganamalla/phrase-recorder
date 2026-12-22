from pathlib import Path
import subprocess as sp, json, uuid, re
import recorder as r
import base64

helper=Path(__file__).with_name('Native')
def call(*args,phrase='',timeout=30):
    proc=sp.run([str(helper),*args],input=phrase,text=True,capture_output=True,timeout=timeout)
    if proc.returncode: raise RuntimeError(proc.stderr.strip()[:400] or 'Native helper stopped. Check permissions.')
    return proc.stdout.strip()

def apps():
    return {v.split('\t')[0]:v.split('\t')[1] for v in call('list').splitlines() if '\t' in v}

def run(rows,target,folder,identity,ask,show,stopped,preview=True):
    name,bundle=target
    label=ask('Set the language and voice in the target app, keep one visible window, then enter the language pair and voice label.').strip()
    if not label:raise ValueError('Language label required.')
    profile=Path.home()/'Library/Application Support/PhraseRecorder'/(r.key(bundle)+'.json')
    profile.parent.mkdir(parents=True,exist_ok=True)
    if profile.exists() and ask('Reuse saved input and output Play positions?')=='y':
        points=json.loads(profile.read_text())
    else:
        points=call('discover',bundle).splitlines()
        if len(points)!=2 or ask('Reuse the one detected editable field and Play button? Choose No to teach manually.')!='y':
            points=[]
        for control in [] if points else ['field','output Play button']:
            ask('Hover over the '+control+' in the target window for five seconds after pressing OK. Do not click.')
            points.append(call('teach',bundle,control))
    if len(points)==2:
        ask('Hover over the displayed output text for five seconds after pressing OK. Use a visible example translation.')
        points.append(call('teach',bundle,'displayed output text'))
    profile.write_text(json.dumps(points))
    prefix=re.sub(r'[^\w -]','_',name+' - '+label)[:72]+' - '
    folder=folder/(prefix+r.key(rows,r.stable(identity),bundle,label,points)[:16])
    folder.mkdir(exist_ok=True)
    show('Saving to',folder)
    first=True
    output=r.Results(folder,rows,identity)
    jobs=output.jobs(r.pending,folder,rows,prefix)
    for i,phrase,path in jobs:
        if stopped():raise KeyboardInterrupt
        if first:ask('Type START to record the selected app window and its audio.')
        show(f'Recording {i}/{len(rows)}')
        raw=path.with_suffix('.'+uuid.uuid4().hex+'.partial.mp4')
        try:
            translated=base64.b64decode(call('record',bundle,*points,str(raw),phrase=phrase,timeout=190),validate=True).decode('utf8')
            r.validate(raw)
            if path.exists():path.rename(path.with_suffix('.unverified-'+uuid.uuid4().hex+'.mp4'))
            raw.rename(path)
            if first and preview:
                sp.run(['open',str(path)],check=True)
                if ask('Check picture and voice before continuing.')!='GO':
                    r.checkpoint(folder,i,'REVIEW','pending')
                    show('Review pending. The batch has stopped.')
                    return
                first=False
            first=False
            output.put(i,translated)
            output.save()
            output.sync_source()
            r.checkpoint(folder,i,'OK',r.digest(path))
        except (Exception,KeyboardInterrupt) as exc:
            r.checkpoint(folder,i,'FAILED',type(exc).__name__)
            raise
    show('All clips verified against the progress log.')
    if output.notice:show(output.notice)
