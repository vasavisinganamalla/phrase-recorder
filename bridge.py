"""One-use, loopback-only connection to a user-invoked Chrome extension."""
import secrets,json,re,time,subprocess as sp,uuid
from http.server import HTTPServer,BaseHTTPRequestHandler
import socketserver,tempfile,select
class LocalServer(HTTPServer):
    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name,self.server_port=self.server_address
from pathlib import Path
import recorder as r
from results import Results,stable

PORT=49783
def run(rows,origin,show,stop,ask,preview=False):
    code=f'{secrets.randbelow(10**8):08d}'
    token=secrets.token_urlsafe(32)
    audio=None
    audio_start=None
    marker=None
    scratch=tempfile.TemporaryDirectory()
    pcm=Path(scratch.name)/'voice.f32'
    owner=None
    finished=False
    attempts=0
    output=None
    jobs=[]
    current=None
    failure=None
    folder=None
    deadline=time.monotonic()+180
    def next_job():
        nonlocal finished,current
        if stop() or not jobs:
            finished=True
            if rows and not jobs:show('All clips saved')
            show(output.notice if output and output.notice else 'Saved. Click Show results to open your videos.')
            return {'done':True}
        current=jobs.pop(0)
        if rows:show(f'Recording {current[0]}/{len(rows)}')
        return {'phrase':current[1],'marker':marker}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def setup(self):
            super().setup()
            self.connection.settimeout(15)
        def respond(self,obj,status=200):
            data=json.dumps(obj).encode()
            self.send_response(status)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            self.wfile.write(data)
        def do_POST(self):
            nonlocal audio,audio_start,marker,owner,finished,attempts,output,jobs,folder,deadline,failure
            source=self.headers.get('Origin','')
            auth=self.headers.get('X-Session','')
            if not re.fullmatch('chrome-extension://[a-p]{32}',source) or self.headers.get('Host')!=f'127.0.0.1:{PORT}':
                return self.respond({},403)
            if self.path=='/claim' and not owner:
                attempts+=1
                if attempts>6:
                    finished=True;failure='Too many wrong codes. Click Start again.'
                    return self.respond({},403)
                if not secrets.compare_digest(auth,code):return self.respond({},403)
                owner=source
                return self.respond({'token':token,'batch':bool(rows)})
            if source!=owner or not secrets.compare_digest(auth,token):return self.respond({},403)
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<=length<=512*1024**2:raise ValueError('Recording exceeds the local size limit.')
                body=self.rfile.read(length)
                if len(body)!=length:raise ValueError('Incomplete transfer.')
                if self.path=='/error':
                    raise RuntimeError(body[:200].decode(errors='replace'))
                if self.path=='/ready' and folder is None:
                    pair=body.decode()
                    if rows and pair.startswith('deepl/'):
                        marker='PhraseRecorder-'+uuid.uuid4().hex
                    folder=Path.home()/'Desktop'/('Chrome recordings '+(r.key(stable(origin),rows,pair)[:16] if rows else uuid.uuid4().hex[:10]))
                    folder.mkdir(exist_ok=True)
                    show('Saving to',folder)
                    if rows:
                        output=Results(folder,rows,origin)
                        jobs=output.jobs(r.pending,folder,rows,'Translation ')
                    else:jobs=[(1,'',folder/'Recording 0001.mp4')]
                    deadline=time.monotonic()+720
                    return self.respond(next_job())
                if self.path=='/audio' and marker and current and audio is None:
                    pcm.write_bytes(b'')
                    audio=sp.Popen([str(Path(__file__).resolve().with_name('ChromeAudio')),marker,str(pcm)],stdout=sp.PIPE,stderr=sp.PIPE,text=True)
                    if not select.select([audio.stdout],[],[],12)[0]:raise RuntimeError('Mac audio not ready. Check Screen & System Audio Recording permission.')
                    stamp=audio.stdout.readline()
                    if not stamp:raise RuntimeError(audio.stderr.read()[:180] or 'Mac audio unavailable.')
                    audio_start=float(stamp)
                    return self.respond({})
                if self.path=='/voice' and audio:
                    if audio.poll() is None:return self.respond({'done':False})
                    if audio.returncode:raise RuntimeError(audio.stderr.read()[:180] or 'Chrome audio failed.')
                    return self.respond({'done':True})
                if self.path=='/started':
                    if not rows:show('Recording this tab. Click Stop recording when finished.')
                    return self.respond({})
                if self.path=='/status':return self.respond({'stop':stop()})
                if self.path!='/clip' or current is None:return self.respond({},400)
                i,phrase,path=current
                meta,raw=body.split(b'\n',1)
                text=json.loads(meta)['text']
                if rows and not text.strip():raise ValueError('No translated text received.')
                if not raw.startswith(bytes.fromhex('1a45dfa3')):raise ValueError('Invalid video stream.')
                show('Saving MP4…')
                tmp=path.with_suffix('.'+uuid.uuid4().hex+'.partial.mp4')
                audio_args=['-map','0:v:0','-map','0:a:0']
                if marker:
                    if audio is None or audio.poll()!=0:raise RuntimeError('Incomplete DeepL speech.')
                    delay=json.loads(meta)['start']/1000-audio_start
                    if not 0<=delay<5:raise RuntimeError('Audio and video started out of sync.')
                    audio_args=['-f','f32le','-ar','48000','-ac','1','-ss',str(delay),'-i',str(pcm),'-map','0:v:0','-map','1:a:0']
                    audio=None
                sp.run([r.FF,'-v','error','-n','-i','pipe:0',*audio_args,'-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','19','-c:a','aac','-movflags','+faststart',str(tmp)],input=raw,check=True,timeout=300)
                try:r.validate(tmp)
                except RuntimeError:
                    if rows:raise
                    tmp.rename(path)
                    finished=True
                    show('Picture saved but no tab audio detected. Click Show results. Mac system speech may be outside this tab.')
                    return self.respond({'done':True})
                if path.exists():path.rename(path.with_suffix('.previous-'+uuid.uuid4().hex+'.mp4'))
                tmp.rename(path)
                if rows:
                    if preview and not getattr(self.server,'reviewed',False):
                        self.server.reviewed=True
                        sp.run(['open',str(path)],check=True)
                        if ask('Check picture and voice')!='GO':
                            finished=True;show('Review pending. Start again to retry.')
                            return self.respond({'done':True})
                    output.put(i,text);output.save();output.sync_source()
                    r.checkpoint(folder,i,'OK',r.digest(path))
                deadline=time.monotonic()+720
                return self.respond(next_job())
            except (Exception,KeyboardInterrupt) as exc:
                finished=True;failure=str(exc)[:200] or 'Stopped.'
                if current and rows:r.checkpoint(folder,current[0],'FAILED',type(exc).__name__)
                self.respond({'done':True},400)
    try:
        with LocalServer(('127.0.0.1',PORT),Handler) as server:
            server.timeout=.3
            show('Code '+code+'  •  Click the Phrase Recorder extension on your chosen Chrome tab.')
            while not finished and time.monotonic()<deadline:
                if stop() and folder is None:
                    show('Connection cancelled. Click Start recording to try again.');return
                server.handle_request()
            if failure:raise RuntimeError(failure)
            if not finished:raise RuntimeError('Chrome connection expired. Click Start again.')
    finally:
        if audio and audio.poll() is None:
            audio.terminate()
            audio.wait(timeout=5)
        scratch.cleanup()
