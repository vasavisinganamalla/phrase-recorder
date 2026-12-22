async kind => {
  const note=document.createElement('div');
  note.style.cssText='position:fixed;bottom:12px;left:50%;transform:translateX(-50%);background:#123048;color:white;padding:14px 24px;z-index:2147483647;pointer-events:none;font:16px system-ui;border-radius:10px';
  document.body.append(note);
  note.textContent='Click the '+kind+' to teach it • Esc cancels';
  return await new Promise(resolve=>{
    const stop=e=>{e.stopImmediatePropagation();e.preventDefault()};
    const key=e=>{if(e.key==='Escape')finish(null)};
    const finish=val=>{
      for(const t of ['pointerdown','mousedown','click'])window.removeEventListener(t,handle,true);
      window.removeEventListener('keydown',key,true); note.remove();resolve(val);
    };
    function handle(e){
      stop(e);if(e.type!=='click')return;
      const target=kind==='response text area'?e.target:e.target.closest(kind==='phrase field'?'textarea,input,[contenteditable=true]':'button,[role=button],a') || e.target;
      if(kind==='phrase field'&&!target.matches('textarea,input,[contenteditable=true]')){
        note.textContent='Choose an editable text field';return;
      }
      let path='';
      for(let el=target;el;el=el.parentElement){
        let part=el.id?'#'+CSS.escape(el.id):el.localName+':nth-child('+(Array.from(el.parentNode.children).indexOf(el)+1)+')';
        path=part+(path?' > '+path:'');
        if(el.id&&document.querySelectorAll(path).length===1&&document.querySelector(path)===target)break;
      }
      finish(path);
    }
    for(const t of ['pointerdown','mousedown','click'])window.addEventListener(t,handle,true);
    window.addEventListener('keydown',key,true);
  });
}
