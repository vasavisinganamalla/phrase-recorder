from recorder import check_target,controls,record,sync_playwright
from pathlib import Path
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True,args=['--mute-audio'])
    p=browser.new_page()
    html='<form><textarea></textarea><button>Submit</button></form><output>Old</output><button id="play">Play</button>'
    p.route('**/*',lambda route:route.fulfill(content_type='text/html',body=html))
    for path,extra in [('learn/try-the-app/','<form><input type=tel></form>'),('translator','Failed to validate Captcha'),('contact','<form><input type=email></form>'),('verify','<div data-sitekey="fake">Challenge</div>')]:
        p.goto('http://127.0.0.1:59887/'+path)
        p.evaluate("v=>document.body.insertAdjacentHTML('beforeend',v)",extra)
        for fn in [lambda:controls(p,'test'),lambda:record(p,'textarea','#play','synthetic',None,None,'button','output')]:
            try:fn()
            except RuntimeError as e:assert 'Open the working translation screen' in str(e)
            else:raise AssertionError(path)
        assert p.locator('textarea').input_value()==''
    p.goto('http://127.0.0.1:59887/learn/try-the-app/')
    check_target(p,'textarea','#play')
    assert not p.evaluate(Path(__file__).with_name('detect.js').read_text())['submit']
    print('Blocked four unsuitable pages before teaching and entry. Clean page accepted. Generic Submit ignored.')
    browser.close()
