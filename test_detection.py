from pathlib import Path
from playwright.sync_api import sync_playwright
js=Path(__file__).with_name('detect.js').read_text()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page()
 p.set_content('<textarea></textarea><button aria-label="Listen to source text"></button><button aria-label="Listen to translation"></button><button id="send">Send</button><output>Hi</output>')
 a=p.evaluate(js)
 print(a)
 assert all(a[k] for k in ('field','play','submit','result'))
 assert 'translation' in a['play']
 p.evaluate("""document.body.insertAdjacentHTML('beforeend','<textarea></textarea><button aria-label="Read aloud">Play</button>')""")
 a=p.evaluate(js)
 assert not a['field'] and not a['play']
 print('Ambiguity rejected')
 b.close()

import recorder as recorder
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    p=b.new_page()
    p.set_content("""<textarea></textarea>
        <button id="send" onclick="setTimeout(()=>document.querySelector('output').innerText='fresh',300)">Send</button>
        <output>old</output><button id="read">Read aloud</button>""")
    class Ready(Exception):pass
    def verify_before_capture(_):
        assert p.locator('output').inner_text()=='fresh'
        raise Ready
    recorder.begin=verify_before_capture
    try:recorder.record(p,'textarea','#read','example',None,None,'#send','output')
    except Ready:print('Fresh response verified before capture')
    else:raise AssertionError()
    b.close()
