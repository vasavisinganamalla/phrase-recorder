import threading,queue,tempfile,http.client,json,subprocess as sp
from pathlib import Path
from unittest.mock import patch
import bridge,recorder as r
q=queue.Queue()
def show(*a):q.put(a)
def post(action,body=b'',status=200):
    c=http.client.HTTPConnection('127.0.0.1',bridge.PORT,timeout=15)
    c.request('POST','/'+action,body,{'Origin':'chrome-extension://'+'a'*32,'X-Session':token})
    res=c.getresponse()
    assert res.status==status,(action,res.status)
    return json.loads(res.read())
with tempfile.TemporaryDirectory() as d,patch.object(Path,'home',return_value=Path(d)):
    (Path(d)/'Desktop').mkdir()
    raw=sp.check_output([r.FF,'-v','error','-f','lavfi','-i','color=blue:size=320x240:rate=10','-f','lavfi','-i','sine=frequency=500','-t','1','-c:v','libvpx','-c:a','libopus','-f','webm','pipe:1'])
    for rows in [[],['one','two']]:
        stop=threading.Event()
        t=threading.Thread(target=bridge.run,args=(rows,'pasted',show,stop.is_set,None),daemon=True);t.start()
        while True:
            msg=q.get(timeout=25)[0]
            if msg.startswith('Code '):break
        token='incorrect';post('claim',status=403)
        token=msg.split()[1];token=post('claim')['token']
        job=post('ready',b'en/es')
        while not job.get('done'):
            post('started')
            if not rows:stop.set();assert post('status')['stop']
            job=post('clip',json.dumps({'text':'result '+job['phrase']}).encode()+b'\n'+raw)
        t.join(4);assert not t.is_alive()
    files=list(Path(d).rglob('*.mp4'));assert len(files)==3
    for path in files:r.validate(path)
    assert r.openpyxl.load_workbook(next(Path(d).rglob('*.xlsx'))).active['B3'].value=='result two'
    print('Wrong code rejected, manual stop, two results and three MP4s verified')
