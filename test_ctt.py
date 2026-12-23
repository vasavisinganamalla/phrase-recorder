from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
code=(Path(sys.argv[1] if len(sys.argv)>1 else '.')/'extension/worker.js').read_text()
fn='async function translate('+code.split('async function translate(')[1]
languages='<div data-source-language="English">English</div><div data-target-language="Spanish">Spanish</div>'
speaker='<button aria-label="Play translation" onclick="window.played=true">Play</button>'
row='<li><span data-source-text>Hello</span><span data-target-text>¡Hola!</span>'+speaker+'</li>'
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,channel='chrome',args=['--mute-audio'])
 p=b.new_page()
 p.route('**/*',lambda route:route.fulfill(content_type='text/html',body='<body></body>'))
 p.goto('https://www.caretotranslate.com/learn/try-the-app')
 def run(step,value=None,pair=None):return p.evaluate('args=>('+fn+')(...args)',[step,value,pair])
 for html in [row,'<textarea aria-label="Source text" oninput="document.querySelector(\'output\').innerText=this.value?\'¡Hola!\':\'\'"></textarea><output lang="es">Old</output>'+speaker]:
  p.set_content(languages+html)
  pair=run('pair')['pair']
  assert run('fill','Hello',pair)=={'text':'¡Hola!'}
  assert 'error' in run('play','stale',pair)
  assert run('play','¡Hola!',pair)['ok'] and p.evaluate('window.played')
  assert run('verify','¡Hola!',pair)['ok']
  p.evaluate('window.played=false')
 p.set_content(languages+row)
 pair=run('pair')['pair']
 assert 'error' in run('fill','hello',pair)
 p.set_content(languages+row+row)
 assert 'error' in run('fill','Hello',pair)
 for bad in ['Failed to validate Captcha','<input type=email>','<form><textarea aria-label="Source text"></textarea></form>']:
  p.set_content(languages+row+bad)
  assert 'error' in run('pair')
 p.set_content('<iframe></iframe>')
 p.frames[1].set_content(languages+row)
 assert run('pair')['pair']==pair
 print('CTT custom input, exact preset, translated speaker, stale result, missing and duplicate matches, verification, contact form and same-origin frame passed')
 b.close()
