import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
js=(root/'extension/worker.js').read_text()
fn='async function translate('+js.split('async function translate(')[1]
helen="""<div>Patient</div><div>Marathi</div><textarea id="patient"></textarea><div>Caregiver</div><div>English</div><section></section>
<script>
const area=document.querySelector('section');
function editor(v=''){
 area.innerHTML='<textarea></textarea>';
 const f=area.firstChild;f.value=v;
 f.oninput=()=>{
  if(!f.value){patient.value='';return}
  clearTimeout(window.timer);
  window.timer=setTimeout(()=>{
   const b=document.createElement('button');b.innerText='Translate';area.append(b);
   b.onclick=()=>{patient.value='Output '+f.value;area.innerHTML='<div><span></span></div>';area.firstChild.firstChild.innerText=f.value;area.firstChild.onclick=()=>editor(f.value)};
  },700)
 }
}
editor()
</script>"""
ctt="""<main></main><script>
const el=document.querySelector('main');
function home(){history.replaceState(null,'','/live-translate');el.innerHTML='<button>English</button><button aria-label="Live Translate source language input" onclick="edit()"></button><button>Marathi</button><button aria-label="Live Translate target language input"></button>'}
function edit(){history.replaceState(null,'','/GlobalLiveTranslateInput?inputRole=driver');el.innerHTML='<textarea></textarea><button aria-label="Clear"></button><button onclick="show()"></button>'}
function show(){const v=el.firstChild.value;history.replaceState(null,'','/GlobalLiveTranslateOutput');el.innerHTML='<button onclick="home()">Done</button><button>English</button><div aria-label="Live Translate source language input">'+v+'</div><button aria-label="Play Pause"></button><button>Marathi</button><div aria-label="Live Translate target language input">Output '+v+'</div><button aria-label="Play Pause"></button>'}
home()
</script>"""
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,channel='chrome',args=['--mute-audio'])
 for site,html in [('helen.uae.caregiver.worldish.se/navigation',helen),('demo.app.caretotranslate.com/live-translate',ctt)]:
  p=b.new_page()
  p.route('**/*',lambda r:r.fulfill(content_type='text/html',body=html))
  p.goto('https://'+site);p.reload()
  def run(step,v=None,pair=None):
   result=p.evaluate('args=>('+fn+')(...args)',[step,v,pair])
   assert 'error' not in result,(step,result)
   return result
  key=run('pair')['pair']
  for v in ['Good morning.','Thank you.','Thank you.']:
   if html==helen:run('prepare',None,key)
   run('fill',v,key);run('play',v,key)
   assert run('verify',v,key)['text']=='Output '+v
  print(site,'3 consecutive rows including repeat passed',flush=True)
  p.close()
 b.close()
