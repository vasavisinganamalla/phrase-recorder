chrome.runtime.onMessage.addListener((m,s,respond)=>{
 if(s.id!==chrome.runtime.id)return;
 if(m.target==='worker' && s.url===chrome.runtime.getURL('popup.html')){
  let job;
  (async()=>{
   if(!/^\d{8}$/.test(m.code))throw Error('Enter the eight digits shown in the Mac app.');
   const [{result:warning}]=await chrome.scripting.executeScript({target:{tabId:m.tab},func:()=>{
    if(!/(^|\.)caretotranslate\.com$/.test(location.hostname))return '';
    const visible=sel=>[...document.querySelectorAll(sel)].some(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden');
    if(/failed to validate captcha|captcha verification failed|for testing purposes only/i.test(document.body.innerText))return 'CTT rejected verification. Stop retrying and report the error to CTT support. Recording has not started.';
    if(visible('input[type=password],input[type=email],input[type=tel],input[autocomplete=email],iframe[src*="captcha"],.g-recaptcha,[data-sitekey],iframe[src*="hsforms"]')||/verify you are human/i.test(document.body.innerText))return 'Paused before capture. Complete the public demo form yourself. Connect again only when the phrase player is visible.';
    if(location.hostname==='demo.app.caretotranslate.com'&&['/live-translate','/GlobalLiveTranslateOutput'].includes(location.pathname))return '';
    if(!visible('textarea,[contenteditable=true],audio,video,iframe,button[data-testid="target-speaker"],button[aria-label*="play" i],button[aria-label*="listen" i],[aria-label*="speaker" i]')&&!/\b(play|listen)\b/i.test(document.body.innerText))return 'Wait until the CTT demo shows a playable phrase, then connect again.';
    return '';
   }});
   if(warning)throw Error(warning);
   const res=await fetch('http://127.0.0.1:49783/claim',{method:'POST',headers:{'X-Session':m.code}});
   if(!res.ok)throw Error('Check the code or restart recording in the app.');
   job=await res.json();
   if(job.batch){
    const tab=await chrome.tabs.get(m.tab);
    if(!tab.active)throw Error('Selected tab is no longer active.');
    await chrome.windows.update(tab.windowId,{focused:true});
    await new Promise(resolve=>setTimeout(resolve,600));
    const [{result}]=await chrome.scripting.executeScript({target:{tabId:m.tab},func:translate,args:['pair']});
    job.native=result?.pair?.startsWith('deepl/');
    if(!result?.pair)throw Error(result?.error||'Open DeepL or Google Translate in text mode.');
   }
   if(!await chrome.offscreen.hasDocument())await chrome.offscreen.createDocument({url:'off.html',reasons:['USER_MEDIA'],justification:'Record only the selected tab with tab audio.'});
   const id=await chrome.tabCapture.getMediaStreamId({targetTabId:m.tab});
   const reply=await chrome.runtime.sendMessage({target:'off',id,tab:m.tab,job});
   respond(reply);
  })().catch(async e=>{
   respond(e.message+' Check the Mac app and try again.');
   if(job)await fetch('http://127.0.0.1:49783/error',{method:'POST',headers:{'X-Session':job.token},body:e.message}).catch(()=>{});
  });
  return true;
 }
 if(m.target==='page'&&s.url===chrome.runtime.getURL('off.html')){
  chrome.scripting.executeScript({target:{tabId:m.tab},func:translate,args:[m.step,m.value??null,m.pair??null]}).then(v=>respond(v[0].result)).catch(()=>respond({error:'Selected page is unavailable.'}));
  return true;
 }
});
async function translate(step,value,pair){
 const sleep=n=>new Promise(r=>setTimeout(r,n));
 if(step==='renewCTT'){
  if(location.hostname!=='demo.app.caretotranslate.com'||document.hidden||
     document.querySelector('input[type=password],input[type=email],iframe[src*="captcha"]')||
     /verify you are human|failed to validate captcha/i.test(document.body.innerText))return {blocked:true};
  const visible=e=>e.getClientRects().length&&getComputedStyle(e).visibility==='visible';
  const controls=[...document.querySelectorAll('button,[role=button],[role=radio],label,[role=option]')].filter(visible);
  const match=re=>controls.filter(e=>[e.innerText,e.getAttribute('aria-label')].some(t=>t&&re.test(t.trim())));
  const more=match(/^(?:i )?need more time[?]?$/i);
  if(value==='probe')return {expired:!!more.length||/demo session ended/i.test(document.body.innerText)};
  if(value!=='more'&&more.length)return {};
  const choices=value==='more'?more:value==='emergency'?match(/^emergency$/i):value==='start'?match(/^start$/i):value==='live'?match(/^live translate$/i):[];
  if(choices.length!==1||choices[0].disabled||choices[0].getAttribute('aria-disabled')==='true')return {};
  choices[0].click();return {clicked:true};
 }
 if(location.hostname==='demo.app.caretotranslate.com'&&['/live-translate','/GlobalLiveTranslateInput','/GlobalLiveTranslateOutput'].includes(location.pathname)){
  const vis=e=>e.getClientRects().length&&getComputedStyle(e).visibility==='visible';
  const buttons=()=>[...document.querySelectorAll('button,[role=button]')].filter(vis);
  const label=e=>(e.getAttribute('aria-label')||e.innerText||'').trim();
  const find=name=>buttons().find(e=>label(e)===name);
  const lines=()=>document.body.innerText.split('\n').map(v=>v.trim()).filter(Boolean);
  const source='Live Translate source language input',target='Live Translate target language input';
  const langs=()=>[source,target].map(n=>{let b=buttons(),i=b.indexOf(find(n));return i>0?label(b[i-1]):''});
  const id=()=>JSON.stringify(['CTT Live',...langs()]);
  const safe=()=>!document.hidden&&![...document.querySelectorAll('input[type=password],input[type=email],iframe[src*="captcha"]')].some(vis)&&!/demo session ended|verify you are human/i.test(document.body.innerText);
  if(step==='pair'&&document.hidden)for(let i=0;i<25&&document.hidden;i++)await sleep(100);
  if(!safe())return {error:document.hidden?'CTT tab hidden. Bring Chrome forward.':/demo session ended/i.test(document.body.innerText)?'CTT demo expired.':'CTT verification or login visible.'};
  if(location.pathname==='/GlobalLiveTranslateOutput'){
   const get=n=>[...document.querySelectorAll('[aria-label]')].filter(e=>vis(e)&&e.getAttribute('aria-label')===n).at(-1)?.innerText;
   const text=get(target),input=get(source);
   const players=buttons().filter(e=>label(e)==='Play Pause').slice(-2);
   if(!text?.trim()||!input||players.length!==2)return {error:'CTT expected two speakers.'};
   const languages=players.map(b=>buttons().slice(0,buttons().indexOf(b)).map(label).filter(Boolean).at(-1));
   const k=JSON.stringify(['CTT Live',...languages]);
   if(step==='pair')return {pair:k};
   if(pair!==k)return {error:'CTT languages changed on the result screen.'};
   if(step==='verify'){
    if(window.__ctsource!==input||window.__ctpair!==pair)return {error:'CTT input changed.'};
    await sleep(400);
    if(!safe()||get(target)!==text)return {error:'CTT result changed.'};
    window.__ctfinished=true;
    return {text};
   }
   if(step!=='fill')return {error:'Unexpected CTT screen.'};
   const done=find('Done');
   if(!done)return {error:'Return to CTT Live Translate to continue.'};
   done.click();
   for(let i=0;i<80&&(location.pathname!=='/live-translate'||!find(source)||!find(target));i++)await sleep(100);
   if(!safe()||location.pathname!=='/live-translate'||!find(source)||!find(target))return {error:'CTT did not return to both languages.'};
  }
  if(step==='play'){
   if(pair!==window.__ctpair||location.pathname!=='/GlobalLiveTranslateInput'||document.querySelector('textarea')?.value!==value)return {error:'CTT input changed.'};
   const btns=buttons(),clear=btns.findIndex(e=>label(e)==='Clear');
   const send=btns.slice(clear+1,clear+2);
   if(clear<0||!send.length||send[0].disabled||send[0].getAttribute('aria-label'))return {error:'CTT controls '+btns.slice(-5).map(e=>e.getAttribute('aria-label')||'icon').join(',')};
   send[0].click();return {ok:true};
  }
  if(!langs().every(Boolean)||pair&&pair!==id())return {error:'CTT language controls changed or session expired.'};
  if(step==='pair')return {pair:id()};
  if(step==='fill'){
   if(value.length>500)return {error:'CTT allows 500 characters.'};
   window.__ctpair=pair;window.__ctsource=value;
   find(source).click();
   for(let i=0;i<45&&!document.querySelector('textarea');i++)await sleep(100);
   const f=document.querySelector('textarea');
   if(!safe()||!f||f.value||location.pathname!=='/GlobalLiveTranslateInput'||new URL(location.href).searchParams.get('inputRole')!=='driver')return {error:'No empty CTT source field.'};
   f.focus();Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(f,value);
   f.dispatchEvent(new Event('input',{bubbles:true}));await sleep(400);
   return {text:value};
  }
  if(step==='verify'){
   return {error:'CTT did not open a fresh result screen.'};
  }
 }
 if(location.hostname==='helen.uae.caregiver.worldish.se'&&location.pathname==='/navigation'){
  const visible=e=>e.getClientRects().length&&getComputedStyle(e).visibility==='visible';
  const fields=()=>[...document.querySelectorAll('textarea')].filter(visible);
  const labels=()=>document.body.innerText.split('\n').map(x=>x.trim()).filter(Boolean);
  const langs=()=>['Caregiver','Patient'].map(k=>{const lines=labels(),i=lines.indexOf(k);return i<0?'':lines[i+1]});
  const key=()=>JSON.stringify(['HelenLive',location.origin,...langs()]);
  const normalizeInput=s=>s.replace(/,/g,'').replace(/\s+/g,' ').trim().replace(/\bany more\b/gi,m=>m.replace(' ',''));
  const sameInput=(a,b)=>!!b&&!!normalizeInput(b)&&normalizeInput(a)===normalizeInput(b);
  if(step==='prepare'&&!document.hidden&&fields().length===1&&window.__previousInput&&pair===key()){
   let prior=[...document.querySelectorAll('div,span,p,label,pre')].filter(e=>visible(e)&&!e.closest('button,a,[role=button]')&&e.innerText.trim()===window.__previousInput.trim()&&![...e.children].some(child=>child.innerText?.trim()===window.__previousInput.trim()));
   if(!prior.length)prior=[...document.querySelectorAll('#doctor-translate .display-text')].filter(e=>visible(e)&&sameInput(e.innerText,window.__previousInput));
         if(prior.length===1){prior[0].click();for(let i=0;i<60&&fields().length!==2;i++)await sleep(100)}
  }
  const valid=()=>!document.hidden&&(fields().length===2||['pair','verify'].includes(step)&&fields().length===1)&&langs().every(v=>v&&v.length<45)&&langs()[0]!==langs()[1]&&(!pair||key()===pair)&&!document.querySelector('input[type=password]');
  const result=()=>fields()[0]?.value||'';
  if(!valid())return {error:'Helen needs both Patient and Caregiver text areas and distinct languages visible.'};
  if(step==='pair')return {pair:key()};
  const f=fields()[1];
  if(step==='verify'){
   const text=result();await sleep(500);
   if(!text.trim()||!valid()||text!==result()||text===window.__before)return {error:'No fresh Helen Patient output. Check the result and retry.'};
   return {text};
  }
  const translateButton=()=>[...document.querySelectorAll('button,[role=button]')].filter(e=>visible(e)&&!e.disabled&&[e.title,e.getAttribute('aria-label'),e.innerText].some(t=>t?.trim()==='Translate'));
  if(step==='prepare'){
   if(f.value.trim()&&!sameInput(f.value,window.__previousInput))return {error:'Clear existing caregiver text first.'};
      if(f.value.trim()){
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(f,'');
    f.dispatchEvent(new Event('input',{bubbles:true}));for(let i=0;i<60&&result().trim();i++)await sleep(100);
   }
   if(!valid()||result().trim()||fields()[1].value.trim())return {error:'Helen has existing content. Start with a blank translator.'};
   window.__before=result();
   return {ok:true};
  }
  if(step==='fill'){
   if(f.value.trim()||result().trim())return {error:'Helen content changed.'};
   f.focus();
   const chars=Array.from(value),stride=Math.max(1,Math.ceil(chars.length/65));
   for(let i=0;i<chars.length;i+=stride){
    if(!valid()||fields()[1]!==f||f.value!==chars.slice(0,i).join(''))return {error:'Helen input changed during typing.'};
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(f,chars.slice(0,i+stride).join(''));
    f.dispatchEvent(new Event('input',{bubbles:true}));
    await sleep(40);
   }
   for(let i=0;i<80&&translateButton().length!==1;i++)await sleep(100);
   await sleep(250);
   if(!valid()||f.value!==value||translateButton().length!==1)return {error:'Helen Translate button unavailable. Check caregiver input.'};
   window.__previousInput=value;
   return {text:value};
  }
  if(step==='play'){
   const buttons=translateButton();
   if(buttons.length!==1||f.value!==value)return {error:'Helen input changed.'};
   buttons[0].click();return {ok:true};
  }

 }
 if(/(^|\.)caretotranslate\.com$/.test(location.hostname)){
  const fail=error=>({error});
  if(document.hidden)return fail('Keep the CTT tab visible.');
  const visible=e=>e.getClientRects().length&&e.ownerDocument.defaultView.getComputedStyle(e).visibility==='visible';
  const all=(root,sel)=>[...root.querySelectorAll(sel)].filter(visible);
  const one=(root,sel)=>{const a=all(root,sel);return a.length===1?a[0]:null};
  const docs=[document];
  for(const frame of all(document,'iframe')){
   try{if(frame.contentDocument?.body)docs.push(frame.contentDocument)}catch{}
  }
  const blocked=d=>all(d,'input[type=email],input[type=tel],input[type=password],input[autocomplete=email],.g-recaptcha,[data-sitekey],iframe[src*="captcha" i],iframe[src*="hsforms" i]').length||/failed to validate captcha|verify you are human|captcha verification failed|for testing purposes only/i.test(d.body.innerText);
  if(docs.some(blocked))return fail('CTT contact form or verification visible. No phrase entered.');
  const source='textarea[aria-label*="source text" i],textarea[aria-label*="text to translate" i],textarea[data-testid="translation-input"],[contenteditable=true][aria-label="Source text" i]';
  const rows='[data-phrase-id], [data-testid="phrase-row"], [role=listitem], li, tr';
  const src='[data-source-text],[data-testid="source-text"],.source-text,[aria-label="Source text" i]';
  const dst='[data-target-text],[data-testid="translated-text"],.translated-text,[aria-label="Translation" i],[aria-label="Translated text" i],output[lang]';
  const speaker='button[aria-label*="play translation" i],button[aria-label*="listen to translation" i],button[data-testid="target-speaker"],button[aria-label="Play translated audio" i]';
  const read=e=>e?.innerText||'';
  const candidates=docs.filter(d=>all(d,source).length||all(d,rows).some(r=>one(r,src)&&one(r,dst)));
  if(candidates.length!==1)return fail('No unique CTT translator or phrase list. If the demo is embedded, open its own page when available. No Excel text entered.');
  const d=candidates[0],fields=all(d,source),field=fields[0];
  if(fields.length>1||field?.closest('form'))return fail('Ambiguous CTT input or form. No phrase entered.');
  const lang=side=>{
   const e=one(d,'[data-testid="'+side+'-language"],[data-'+side+'-language],select[aria-label="'+side+' language" i]');
   return (e?.getAttribute('data-'+side+'-language')||e?.value||read(e)).trim();
  };
  const codes=()=>[lang('source'),lang('target')];
  const key=()=>JSON.stringify(['ctt',location.origin,location.pathname,field?'custom':'library',...codes()]);
  if(!codes().every(Boolean)||codes()[0]===codes()[1]||pair&&pair!==key())return fail('Select two distinct CTT languages. The recorder must be able to read both.');
  if(step==='pair')return {pair:key()};
  const valid=()=>!document.hidden&&d.body.isConnected&&!docs.some(blocked)&&key()===pair;
  const readField=()=>field?.value??read(field);
  const locate=phrase=>{
   if(field)return readField()===phrase?d:null;
   const matches=all(d,rows).filter(row=>read(one(row,src))===phrase&&one(row,dst));
   return matches.length===1?matches[0]:null;
  };
  const getPlay=root=>{
   const btn=one(root,speaker);
   return btn&&!btn.disabled&&!btn.closest('form')&&btn.getAttribute('aria-disabled')!=='true'?btn:null;
  };
  if(step==='play'||step==='verify'){
   const root=locate(window.__cttPhrase);
   if(!root||!valid()||!value||read(one(root,dst))!==value)return fail('CTT result changed. Clip discarded.');
   if(step==='play'){
    const btn=getPlay(root);
    if(!btn)return fail('No unique translated speaker.');
    btn.click();
   }else delete window.__cttPhrase;
   return {ok:true};
  }
  if(step!=='fill'||!value)return fail('Invalid CTT action.');
  delete window.__cttPhrase;
  if(field){
   const set=text=>{
    if(!valid()||!field.isConnected||field.closest('form')||field.disabled||field.readOnly)throw Error('CTT input unavailable.');
    field.focus();
    if(field.isContentEditable){
     const range=d.createRange();range.selectNodeContents(field);
     const sel=d.getSelection();sel.removeAllRanges();sel.addRange(range);
     d.execCommand(text?'insertText':'delete',false,text);
    }else{
     Object.getOwnPropertyDescriptor(d.defaultView.HTMLTextAreaElement.prototype,'value').set.call(field,text);
     field.dispatchEvent(new d.defaultView.Event('input',{bubbles:true}));
    }
   };
   if(readField()||all(d,dst).length)set('');
   for(let i=0;i<40&&all(d,dst).some(e=>read(e).trim());i++)await sleep(100);
   if(readField().trim()||all(d,dst).some(e=>read(e).trim()))return fail('Previous CTT output did not clear.');
   set(value);
   const submit=all(d,'button').filter(b=>/^translate$/i.test(b.innerText.trim())&&!b.closest('form'));
   if(submit.length===1&&valid()&&readField()===value&&!submit[0].disabled)submit[0].click();
  }else if(!locate(value))return fail('No unique exact match in the visible CTT phrase library. This row was not submitted or saved.');
  for(let i=0;i<75;i++){
   await sleep(200);
   if(!valid())return fail('CTT page, languages or verification changed.');
   const root=locate(value);
   if(!root)continue;
   const el=one(root,dst),text=read(el);
   if(!text.trim()||!getPlay(root))continue;
   el.scrollIntoView({block:'center'});
   await sleep(1100);
   if(valid()&&locate(value)===root&&read(one(root,dst))===text&&getPlay(root)){
    window.__cttPhrase=value;return {text};
   }
  }
  return fail('CTT did not show a stable translation and translated speaker.');
 }
 const deep=['www.deepl.com','deepl.com'].includes(location.hostname);
 const langs=()=>['source','target'].map(side=>document.querySelector('[data-testid="translator-'+side+'-lang"]')?.innerText.trim()||'');
 const codes=()=>deep?'deepl/'+langs().join('/'):['sl','tl'].map(k=>new URL(location.href).searchParams.get(k)||'').join('/');
 const good=()=>(deep?location.pathname.endsWith('/translator')&&langs().every(Boolean):location.hostname==='translate.google.com'&&location.pathname==='/')&&!document.querySelector('input[type=password],.g-recaptcha')&&(!pair||codes()===pair);
 const output=()=>document.querySelector(deep?'d-textarea[name="target"]':'span[jsname="jqKxS"][lang]')?.innerText||'';
 const play=()=>document.querySelector(deep?'button[data-testid="translator-speaker-target"]':'button[aria-label="Listen to translation"]');
 if(step==='restore'){
  if(document.title===value&&window.__phraseTitle!==undefined)document.title=window.__phraseTitle;
  delete window.__phraseTitle;
  return {ok:true};
 }
 if(step==='mark'&&deep&&good()&&!document.hidden){
  window.__phraseTitle=document.title;document.title=value;return {ok:true};
 }
 if(step==='mark'||!good())return {error:'Open DeepL or Google Translate text mode. Select both languages and keep them fixed.'};
 if(step==='pair')return {pair:codes()};
 if(deep&&document.hidden)return {error:'Keep the selected DeepL tab visible.'};
 if(step==='play'||step==='verify'){
  if(output()!==value||!value||document.hidden)return {error:'Output changed. Check the tab.'};
  if(step==='play'){
   if(!play()||play().disabled)return {error:'Translated Listen button unavailable. Use the English interface.'};
   play().click();
  }
  return {ok:true};
 }
 const fields=[...document.querySelectorAll(deep?'d-textarea[name="source"] [contenteditable="true"]':'textarea')].filter(e=>e.getClientRects().length&&!e.disabled);
 if(fields.length!==1)return {error:'Select translator text mode.'};
 const field=fields[0];
 const read=()=>deep?field.innerText:field.value;
 const set=v=>{
  if(deep){
   field.focus();
   const range=document.createRange();range.selectNodeContents(field);
   const selection=getSelection();selection.removeAllRanges();selection.addRange(range);
   document.execCommand(v?'insertText':'delete',false,v);
   return;
  }
  Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(field,v);field.dispatchEvent(new Event('input',{bubbles:true}))};
 const textOnly=deep&&step==='translateOnly';
 if(read()||output()){
  const clear=!deep&&document.querySelector('button[aria-label="Clear source text"]');
  if(clear)clear.click();else set('');
  for(let i=0;i<50&&output().trim();i++)await sleep(100);
 }
 if(output().trim()||(!good()&&!(deep&&location.pathname.endsWith('/translator')&&codes().split('/').pop()===pair.split('/').pop()&&!document.hidden)))return {error:'Previous output did not clear.'};
 set(value);
 for(let i=0;i<100;i++){
  await sleep(200);
  const text=output();
  if(text.trim()&&(textOnly||play())){
   await sleep(1200);
   if(good()&&read()===value&&output()===text&&(textOnly||(play()&&!play().disabled)))return {text};
  }
 }
 if(deep&&output().trim()&&!play())return {error:'DeepL returned text without a target Listen button. Voice recording unavailable for this target.'};
 return {error:'No fresh translation. Check the selected languages and page.'};
}
