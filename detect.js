() => {
 const visible=e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden';
 const find=(selector)=>[...document.querySelectorAll(selector)].filter(visible);
 const label=e=>[e.getAttribute('aria-label'),e.title,e.placeholder,e.getAttribute('data-testid'),e.id,e.matches('button,[role=button]')?e.innerText:''].filter(Boolean).join(' ').toLowerCase();
 const identify=e=>{
   if(!e)return null;
   for(let k of ['data-testid','aria-label','id','name','placeholder','title']){
     let v=e.getAttribute(k);if(!v)continue;
     let q=e.localName+'['+k+'='+CSS.escape(v)+']';
     if(document.querySelectorAll(q).length===1)return q;
   }
   if(document.querySelectorAll(e.localName).length===1)return e.localName;
   return null;
 };
 const one=a=>a.length===1?identify(a[0]):null;
 let fields=find('textarea,input[type=text],input:not([type]),[contenteditable=true]').filter(e=>!e.readOnly&&!e.disabled&&!/search|password|email/.test(label(e)));
 const buttons=find('button,[role=button]');
 const listen=buttons.filter(e=>/listen|play\b|read.aloud|speak|hear|text.to.speech/.test(label(e))&&!/source|original|input|stop|pause|replay/.test(label(e)));
 const output=listen.filter(e=>/translation|translated|target|output|response|read.aloud/.test(label(e)));
 const sends=buttons.filter(e=>/\bsend\b|\bsubmit\b|^translate$|send-button/.test(label(e))&&!/feedback|share|email/.test(label(e)));
 const result=find('[data-message-author-role=assistant],[data-testid*=translation-output],[data-testid*=translator-target],[aria-label="Translation result"],[role=region][aria-label*=output i],output');
 return {field:one(fields),play:one(output.length?output:listen),submit:one(sends),ambiguous:sends.length>1,result:one(result)};
}
