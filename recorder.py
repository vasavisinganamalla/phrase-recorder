from results import Results,stable
import re, subprocess as sp, base64
import hashlib, json, uuid
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from time import monotonic as now
import imageio_ffmpeg, openpyxl
from openpyxl.utils import column_index_from_string
from playwright.sync_api import sync_playwright,TimeoutError

FF = imageio_ffmpeg.get_ffmpeg_exe()
TEACH = Path(__file__).with_name('teach.js').read_text()
WATCH = """() => {
 window.clipState={active:new Set(), ended:false};
 if(!window.clipInstalled){
   window.clipInstalled=true;
   document.addEventListener('playing', e=>{
     window.clipState.active.add(e.target);window.clipState.ended=false;
   },true);
   document.addEventListener('ended', e=>{
     if(window.clipState.active.delete(e.target))window.clipState.ended=true;
   },true);
 }
}"""
STATE = """sel=>{
 const b=document.querySelector(sel), s=window.clipState;
 return [s.active.size,s.ended,b?[b.innerText,b.title,b.getAttribute('aria-label'),b.getAttribute('data-state'),b.getAttribute('aria-pressed')].join(' ').trim():null];
}"""

def choose(items, prompt,input=input,print=print):
    if not items:
        raise RuntimeError('No available '+prompt+'. Check device installation and macOS permissions.')
    for i, item in enumerate(items,1):
        print(i, item)
    while True:
        val=input('Choose '+prompt+' number [1] ').strip() or '1'
        if val.isdigit() and 1<=int(val)<=len(items):
            return items[int(val)-1]

def controller(context,page):
    token=uuid.uuid4().hex
    page.evaluate("""token=>{
        if(!navigator.mediaDevices?.setCaptureHandleConfig)throw Error('Chrome tab verification is unavailable. Use an HTTPS website in Chrome.');
        navigator.mediaDevices.setCaptureHandleConfig({handle:token,permittedOrigins:['http://127.0.0.1:8765']})
    }""",token)
    control=context.new_page()
    control._phrase_control=True
    html=Path(__file__).with_name('share.html').read_text()
    control.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=html))
    control.goto('http://127.0.0.1:8765/')
    control.evaluate('t=>window.expectedTab=t',token)
    control.bring_to_front()
    control.wait_for_function('window.ready===true',polling=150,timeout=180000)
    return control

def begin(control):
    control.evaluate('begin()')
    deadline=now()+12
    while now()<deadline:
        ok,quiet,count=control.evaluate('sample()')
        if ok and count and (quiet is None or quiet>.6):
            control.evaluate('lastSound=-Infinity; void 0')
            return
        control.wait_for_timeout(80)
    raise RuntimeError('Tab recording did not become ready. Check sharing and stop other tab sounds.')

def save(control,path):
    size=control.evaluate('finish()')
    raw=path.with_suffix('.'+uuid.uuid4().hex+'.webm')
    partial=raw.with_suffix('.partial.mp4')
    with raw.open('xb') as out:
        for offset in range(0,size,524288):
            out.write(base64.b64decode(control.evaluate('piece',offset)))
    control.evaluate('blob=null')
    sp.run([FF,'-v','error','-n','-i',str(raw),'-map','0:v:0','-map','0:a:0',
            '-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-preset','veryfast',
            '-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(partial)],
           check=True,timeout=600)
    validate(partial)
    partial.rename(path)
    raw.unlink()

def validate(partial):
    report=sp.run([FF,'-xerror','-i',str(partial),'-map','0:v:0','-map','0:a:0','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True,timeout=180).stderr
    peak=re.search(r'max_volume: ([-.0-9]+)',report)
    if not peak or float(peak[1])<-50 or not re.search(r'frame= *[1-9]',report):
        raise RuntimeError('Missing frames or silent export.')

def playback(page,selector,cap,limit=120):
    page.evaluate(WATCH)
    button=page.locator(selector)
    initial=page.evaluate(STATE,selector)[2]
    start=now()
    check_target(page,None,selector)
    button.click(timeout=5000)
    page.mouse.move(2,2)
    paused=False
    while now()-start<limit:
        ok,quiet,_=cap.evaluate('sample()')
        if not ok:
            raise RuntimeError('Recording stalled.')
        active,ended,label=page.evaluate(STATE,selector)
        if label and re.search(r'\bpause\b',label,re.I):
            paused=True
        if quiet is not None:
            if ended and not active and quiet>.2:
                return 'media ended'
            if not active and paused and label==initial and quiet>.5:
                return 'button reset'
            if not active and quiet>=3:
                return 'three seconds of silence'
        elif now()-start>15:
            raise RuntimeError('No shared tab sound within 15 seconds. Check routing and playback.')
        page.wait_for_timeout(80)
    raise RuntimeError('Playback timed out. Batch stopped.')

def check_target(page, field=None, action=None):
    """Reject lead forms and verification screens before teaching or entering text."""
    if urlsplit(page.url).hostname=='docs.google.com':
        raise RuntimeError('Select the translator tab. Copy phrases from Google Sheets or choose a downloaded .xlsx file.')
    problem=page.evaluate(r"""([field,action])=>{
        const visible=e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden';
        const any=(sel,scope=document)=>[...scope.querySelectorAll(sel)].some(visible);
        const path=decodeURIComponent(location.pathname).toLowerCase();
        if(/failed to validate captcha|verify you are human|captcha verification failed|for testing purposes only.*captcha/i.test(document.body.innerText)||
           any('iframe[src*="recaptcha" i],iframe[src*="hcaptcha" i],iframe[title*="captcha" i],.g-recaptcha,.h-captcha,[data-sitekey]'))
            return 'This page shows a CAPTCHA or verification step.';
        if(any('input[type=password]') || [...document.forms].some(f=>any('input[type=email],input[type=tel],input[autocomplete=email]',f)))
            return 'This page contains a sign-in or contact form.';
        for(const sel of [field,action]){
            if(!sel)continue;
            const e=document.querySelector(sel);
            if(!e)continue;
            const label=[e.name,e.placeholder,e.title,e.getAttribute('aria-label'),e.innerText].filter(Boolean).join(' ');
            if(/request (a )?(demo|trial)|book (a )?demo|try the app|sign (up|in)|contact us|subscribe|full name|email address|phone number/i.test(label))
                return 'This control belongs to a registration or contact form.';
        }
        return '';
    }""",[None if field=='textarea:visible' else field,action])
    if problem:
        raise RuntimeError(problem+' Open the working translation screen with a phrase field, translated text and Play, then select its tab.')

def record(page,field,play,phrase,source,path,submit=None,result=None):
    page.bring_to_front()
    check_target(page,field,submit or play)
    entry=page.locator(field)
    before=page.locator(result).last.inner_text() if result and page.locator(result).count() else ''
    if not entry.is_editable(): raise RuntimeError('Input is no longer editable. Teach controls again.')
    if play==DEEP:
        entry.fill('')
        page.wait_for_function("""sel=>!document.querySelector(sel)?.innerText.trim()""",arg=result,timeout=8000)
        before=''
    if play==GOOGLE:
        clear=page.locator('button[aria-label="Clear source text"]')
        if clear.is_visible():
            clear.click()
        else:
            entry.fill('')
        page.locator(play).wait_for(state='hidden')
        page.locator(result).wait_for(state='hidden')
        before=''
    check_target(page,field,submit or play)
    entry.fill(phrase)
    page.wait_for_timeout(1500)
    if entry.evaluate("e=>e.value??e.innerText").strip()!=phrase:
        raise RuntimeError('Phrase field changed unexpectedly.')
    if result:
        page.evaluate("""sel=>{
            window.fresh=false;
            window.responseObserver?.disconnect();
            const el=[...document.querySelectorAll(sel)].at(-1);
            if(el){
              window.responseObserver=new MutationObserver(()=>window.fresh=true);
              window.responseObserver.observe(el,{childList:true,characterData:true,subtree:true});
            }
        }""",result)
    if submit:
        check_target(page,field,submit)
        page.locator(submit).click(timeout=8000)
    current=None
    if result:
        try:page.wait_for_function("""([sel,old])=>{
            const el=[...document.querySelectorAll(sel)].at(-1);
            return el && el.getClientRects().length && el.innerText.trim() && (el.innerText!==old || window.fresh)
        }""",arg=[result,before],timeout=45000)
        except TimeoutError:raise RuntimeError('No fresh output was found. Check the language and output area before retrying.')
        for _ in range(45):
            current=page.locator(result).last.inner_text()
            page.wait_for_timeout(1200)
            if current==page.locator(result).last.inner_text() and current.strip():break
        else: raise RuntimeError('Response did not settle.')
    if play==GOOGLE:
        page.locator(play).wait_for(state='visible',timeout=15000)
        page.wait_for_timeout(600)
    check_target(page,field,play)
    page.locator(play).click(trial=True)
    page.mouse.move(2,2)
    begin(source)
    reason=playback(page,play,source)
    page.wait_for_timeout(1000)
    ok,quiet,_=source.evaluate('sample()')
    if not ok or quiet is None or quiet<.95:
        raise RuntimeError('Sharing stopped or sound resumed during the tail.')
    if result and (not page.locator(result).last.is_visible() or page.locator(result).last.inner_text()!=current):
        raise RuntimeError('The displayed output changed during playback. Retry this phrase.')
    save(source,path)
    print(path.name, reason)
    return current

def phrases(sheet,col,row):
    for (value,) in sheet.iter_rows(min_row=row,min_col=col,max_col=col,values_only=True):
        if value is not None and str(value).strip():
            yield str(value).strip()

DEEP='button[data-testid="translator-speaker-target"]'
DEEP_FIELD='d-textarea[name="source"] [contenteditable="true"]'
DEEP_RESULT='d-textarea[name="target"]'
GOOGLE='button[aria-label="Listen to translation"]'

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def key(*values):
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()

def pending(folder,rows,prefix=""):
    done={}
    log=folder/'progress.log'
    if log.exists():
        for line in log.read_text().splitlines():
            parts=line.split()
            if len(parts)==3 and parts[1]=='OK':
                done[parts[0]]=parts[2]
    for i,phrase in enumerate(rows,1):
        path=folder/f'{prefix}{i:04d}.mp4'
        if path.exists() and done.get(str(i))==digest(path):
            continue
        yield i,phrase,path

def checkpoint(folder,i,state,value):
    with (folder/'progress.log').open('a') as f:
        print(i,state,value,file=f)

def languages(page):
    if urlsplit(page.url).hostname in ('deepl.com','www.deepl.com'):
        return page.evaluate("""()=>['source','target'].map(side=>document.querySelector('[data-testid="translator-'+side+'-lang-btn"]')?.innerText?.trim()||document.querySelector('d-textarea[name="'+side+'"]')?.getAttribute('lang')||'')""")
    q=parse_qs(urlsplit(page.url).query)
    return [q.get(k,[''])[0] for k in ('sl','tl')]

def controls(page,site,input=input,print=print):
    check_target(page)
    if urlsplit(page.url).hostname in ('deepl.com','www.deepl.com'):
        if page.locator(DEEP_FIELD).count()!=1 or page.locator(DEEP_RESULT).count()!=1:
            raise RuntimeError('Choose DeepL Translate text. Close any sign-in or cookie prompt and retry.')
        print('DeepL text controls found. Share this translator tab with audio.')
        return DEEP_FIELD,DEEP,None,DEEP_RESULT
    if urlsplit(page.url).hostname=='translate.google.com' and page.locator('textarea:visible').count()==1:
        print('Google Translate uses the translated Listen button (English interface).')
        return 'textarea:visible',GOOGLE,None,'span[jsname="jqKxS"][lang]'
    directory=Path.home()/'Library/Application Support/PhraseRecorder'
    directory.mkdir(parents=True,exist_ok=True)
    profile=directory/(key(site)+'.json')
    detected=page.evaluate(Path(__file__).with_name('detect.js').read_text())
    if profile.exists():
        saved=json.loads(profile.read_text())
        if len(saved)==4 and saved[3] and all(not q or (page.locator(q).count()==1 and page.locator(q).is_visible()) for q in saved):
            if input('Reuse confirmed controls for this site?')=='y':return saved
    field,play,submit,result=[detected[k] for k in ('field','play','submit','result')]
    if field and play and not detected['ambiguous'] and result:
        if input(f'Reuse detected controls? Input {field}, output Play {play}, submit {submit or "none"}, response {result or "none"}.')=='y':
            profile.write_text(json.dumps([field,play,submit,result]))
            return field,play,submit,result
    input('Prepare a harmless example so the output and playback control are visible. Click OK to teach missing controls.')
    page.bring_to_front()
    def teach(kind):
        q=page.evaluate(TEACH,kind)
        if not q:raise KeyboardInterrupt
        return q
    field=teach('phrase field')
    play=teach('translated output Play button')
    submit=teach('Send or Translate button') if input('Reuse a Send or Translate step? Choose Yes to teach that button.')=='y' else None
    result=teach('response text area')
    profile.write_text(json.dumps([field,play,submit,result]))
    return field,play,submit,result

def main():
    selected=sp.check_output(['osascript','-e','POSIX path of (choose file with prompt "Choose the Excel workbook")'],text=True).strip()
    book=openpyxl.load_workbook(selected,read_only=True,data_only=True)
    try:
        sheet=book[choose(book.sheetnames,'worksheet')]
        col=column_index_from_string(input('Phrase column [A] ').strip().upper() or 'A')
        row=int(input('First data row [2] ').strip() or '2')
        if row<1: raise ValueError('Row must be positive')
        rows=list(phrases(sheet,col,row))
    finally:
        book.close()
    if not rows: raise ValueError('No phrases found.')
    print(len(rows),'nonblank phrases. Hidden rows are included.')
    folder=Path.home()/'Desktop'
    if input('Save to Desktop? [Y/n] ').strip().lower()=='n':
        folder=Path(sp.check_output(['osascript','-e','POSIX path of (choose folder with prompt "Where should videos go?")'],text=True).strip())
    url=input('Site URL including https:// ').strip()
    run(rows,url,folder,[digest(Path(selected)),sheet.title,col,row])

def run(rows,url,folder,workbook,input=input,print=print,stopped=lambda:False,preview=True):
    if not url.startswith(('https://','http://')): raise ValueError('Expected a web URL.')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=False,args=['--start-maximized','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
        context=browser.new_context(no_viewport=True)
        page=context.new_page()
        page.goto(url,wait_until='domcontentloaded')
        input('Log in, select the language and open the phrase screen. Return here and press Return. ')
        pages=[p for p in context.pages if not p.is_closed()]
        titles=[f"{i+1} {p.title()}" for i,p in enumerate(pages)]
        page=pages[0] if len(pages)==1 else pages[titles.index(choose(titles,"tab",input,print))]
        run_page(context,page,rows,url,folder,workbook,input,print,stopped,preview)
        browser.close()

def run_page(context,page,rows,url,folder,workbook,input,print,stopped,preview):
    page.set_default_timeout(8000)
    page.bring_to_front()
    site=page.evaluate('location.origin+location.pathname')
    check_target(page)
    codes=languages(page)
    lang='-'.join(codes) if all(codes) and urlsplit(page.url).hostname in ('translate.google.com','www.deepl.com','deepl.com') else input('Enter the selected language pair and voice for resume.').strip()
    if not lang: raise ValueError('A language label is required.')
    page.bring_to_front()
    field,play,submit,result=controls(page,site,input,print)
    pair=languages(page)
    identity=key(stable(workbook),rows,url,site,lang,pair,field,play,submit,result)
    label=re.sub(r'[^\w -]','_',lang)[:40]
    name='Google Translate' if play==GOOGLE else urlsplit(site).hostname
    prefix=f'{name} - {label} - '
    folder=folder/(prefix+identity[:16])
    folder.mkdir(exist_ok=True)
    print('Saving to',folder)
    output=Results(folder,rows,workbook)
    jobs=output.jobs(pending,folder,rows,prefix)
    first=True
    source=None
    for i,phrase,path in jobs:
        if stopped(): raise KeyboardInterrupt
        if first:
            print('In Chrome, choose the website tab and share tab audio.')
            source=controller(context,page)
            print('Verify that the preview shows the phrase tab.')
            if input(f'Type START to record clip {i} of {len(rows)}. {page.title()}')!='START': return
        try:
            if page.evaluate('location.origin')!=urlsplit(site).scheme+'://'+urlsplit(site).netloc or languages(page)!=pair:
                raise RuntimeError('Site or language changed.')
            if path.exists():
                path.rename(path.with_suffix('.unverified-'+uuid.uuid4().hex+'.mp4'))
            print(f'Recording {i}/{len(rows)}')
            translated=record(page,field,play,phrase,source,path,submit,result)
            if languages(page)!=pair: raise RuntimeError('Language changed during recording.')
            if first and preview:
                sp.run(['open',str(path)],check=True)
                if input('Check picture, language, voice and ending. Close player. Type GO to accept and continue. ')!='GO':
                    checkpoint(folder,i,'REVIEW','pending')
                    print('Review pending. The batch has stopped.')
                    return
                first=False
            first=False
            output.put(i,translated)
            output.save()
            output.sync_source()
            checkpoint(folder,i,'OK',digest(path))
        except (Exception,KeyboardInterrupt) as exc:
            checkpoint(folder,i,'FAILED',type(exc).__name__)
            print('Stopped at clip',i,'Run again with the same settings to retry.')
            raise
    print('All clips verified against the progress log.')
    if output.notice: print(output.notice)


if __name__=='__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped.')
    except Exception as exc:
        print('Stopped.',str(exc).split('Call log:')[0])
