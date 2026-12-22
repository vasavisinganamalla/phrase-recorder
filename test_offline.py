import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recorder import *
with tempfile.TemporaryDirectory(dir=None) as tmp,sync_playwright() as pw:
    book=openpyxl.Workbook()
    for x in ['Header','Hello',None,'世界']: book.active.append([x])
    book.save(tmp+'/test.xlsx')
    assert list(phrases(openpyxl.load_workbook(tmp+'/test.xlsx').active,1,2))==['Hello','世界']
    browser=pw.chromium.launch(channel='chrome',headless=True,args=['--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling'])
    context=browser.new_context()
    page=context.new_page()
    page.set_content('<textarea></textarea><button onclick="this.innerText=\'Pause\';if(window.reset)setTimeout(()=>this.innerText=\'Play\',600)">Play</button>')
    def teach(kind,tag):
        page.evaluate("tag=>setTimeout(()=>document.querySelector(tag).click(),100)",tag)
        return page.evaluate(TEACH,kind)
    field=teach('phrase field','textarea')
    play=teach('Play button','button')
    c=context.new_page()
    c.set_content(Path(__file__).with_name('share.html').read_text())
    c.evaluate("""async()=>{
      const canvas=document.createElement('canvas'),g=canvas.getContext('2d');
      setInterval(()=>{g.fillStyle='blue';g.fillRect(0,0,300,150);g.fillStyle='white';g.fillText(Date.now(),10,20)},40);
      const s=canvas.captureStream(25),a=new AudioContext(),d=a.createMediaStreamDestination();
      const osc=a.createOscillator(),gain=a.createGain();gain.gain.value=0;osc.connect(gain);gain.connect(d);osc.start();
      window.tone=()=>{gain.gain.value=.2;setTimeout(()=>gain.gain.value=0,450)};
      s.addTrack(d.stream.getAudioTracks()[0]);s.getVideoTracks()[0].getSettings=()=>({displaySurface:'browser'});
      await connect(s)
    }""")
    page.expose_function('sound',lambda: c.evaluate('tone()'))
    page.evaluate("document.querySelector('button').addEventListener('click',()=>sound())")
    for i in range(2):
        page.evaluate('v=>window.reset=v',i==0)
        path=Path(tmp)/f'{i}.mp4'
        record(page,field,play,'世界',c,path)
        assert page.locator(field).input_value()=='世界'
        r=sp.run([FF,'-i',str(path),'-f','null','-'],capture_output=True,text=True,check=True)
        assert 'Video: h264' in r.stderr and 'Audio: aac' in r.stderr
        print(re.search('Duration: [^,]+',r.stderr)[0])
    begin(c)
    try: playback(page,play,c,.25)
    except RuntimeError as e: assert 'timed out' in str(e)
    else: raise AssertionError
    browser.close()
    folder=Path(tmp)
    rows=[str(i) for i in range(1000)]
    for i,_,path in pending(folder,rows):
        path.write_text(str(i))
        checkpoint(folder,i,'OK',digest(path))
    assert not list(pending(folder,rows))
    (folder/'0003.mp4').write_text('changed')
    (folder/'0999.mp4').unlink()
    assert [j[0] for j in pending(folder,rows)]==[3,999]
    assert key('a','hi')!=key('a','fr')!=key('b','fr')
    print('1000 simulated checkpoints, changed and missing clip recovery, timeout passed')
