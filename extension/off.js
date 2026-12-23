let busy=false;
chrome.runtime.onMessage.addListener((m,s,reply)=>{
 if(m.target!=='off'||s.id!==chrome.runtime.id)return;
 if(busy){reply('Already recording. Stop in the Mac app first.');return}
 busy=true;
 run(m,reply).finally(()=>busy=false);
 return true;
});
async function run({job,id,tab},reply){
 const sleep=n=>new Promise(r=>setTimeout(r,n));
 const send=async(path,body='')=>{
  const r=await fetch('http://127.0.0.1:49783/'+path,{method:'POST',headers:{'X-Session':job.token},body});
  if(!r.ok)throw Error('Mac app unavailable or session expired.');
  return r.json();
 };
 let marker,stream,ctx,rec,last=0,pair,connected=false;
 const page=async(step,value)=>{
  const r=await chrome.runtime.sendMessage({target:'page',tab,step,value,pair});
  if(!r||r.error)throw Error(r?.error||'Tab unavailable.');
  return r;
 };
 try{
  if(job.deepTextOnly&&job.batch&&job.native){
   pair=(await page('pair')).pair;
   if(!pair.startsWith('deepl/'))throw Error('Select DeepL.');
   let row=await send('ready',pair);
   reply('Connected');connected=true;
   while(!row.done){
    const {text}=await page('translateOnly',row.phrase);
    if(!text?.trim())throw Error('Empty translation');
    row=await send('textonly',text);
   }
   return;
  }
  const mandatory={chromeMediaSource:'tab',chromeMediaSourceId:id};
  stream=await navigator.mediaDevices.getUserMedia({audio:job.native?false:{mandatory},video:{mandatory}});
  if((!job.native&&!stream.getAudioTracks().length)||!stream.getVideoTracks().length)throw Error('Tab audio or picture missing.');
  let meter,data;
  if(!job.native){
  ctx=new AudioContext();await ctx.resume();
  const src=ctx.createMediaStreamSource(stream);meter=ctx.createAnalyser();
  src.connect(ctx.destination);src.connect(meter);
  data=new Float32Array(meter.fftSize);
  }
  if(job.batch)pair=(await page('pair')).pair;
  let item=await send('ready',pair||'');
  reply('Connected');connected=true;
  let retried=false;
  while(!item.done){
   try{
   let text='';
   const helen=job.batch&&pair.startsWith('["HelenLive",');
   if(helen)await page('prepare');
   else if(job.batch)text=(await page('fill',item.phrase)).text;
   marker=item.marker;
   if(Boolean(marker)!==Boolean(job.native))throw Error('Unexpected recording mode. Reconnect.');
   if(marker){await page('mark',marker);await send('audio')}
   let parts=[];
   rec=new MediaRecorder(stream,{mimeType:marker?'video/webm;codecs=vp8':'video/webm;codecs=vp8,opus',videoBitsPerSecond:6000000});
   rec.ondataavailable=e=>{if(e.data.size)parts.push(e.data)};
   const finished=new Promise(resolve=>rec.onstop=resolve);
   const videoStart=Date.now();rec.start(250);
   for(let i=0;i<100&&!parts.length;i++)await sleep(50);
   if(!parts.length)throw Error('Video encoder did not start.');
   await send('started');
   if(helen)text=(await page('fill',item.phrase)).text;
   if(job.batch)await page('play',text);
   const start=Date.now();last=0;
   for(let n=0;;n++){
    await sleep(50);
    if(rec.state!=='recording'||stream.getTracks().some(t=>t.readyState!=='live'))throw Error('Tab sharing ended.');
    meter?.getFloatTimeDomainData(data);
    const now=Date.now();
    if(data?.some(v=>Math.abs(v)>.003))last=now;
    if(marker){
     if(n%5===0&&(await send('voice')).done)break;
     if(now-start>126000)throw Error('Mac voice timeout.');
    }else if(!job.batch){
     if(n%5===0&&(await send('status')).stop)break;
     if(now-start>600000)break;
    }else{
     if(!last&&now-start>15000)throw Error('No speech reached Chrome tab audio. DeepL may use a Mac system voice outside the tab. This row was not saved. Check the output speaker or try a different site.');
     if(last&&now-last>4000)break;
     if(now-start>120000)throw Error('Playback timed out.');
    }
   }
   rec.stop();await finished;
   if(job.batch){const verification=await page('verify',text);if(verification.text)text=verification.text;}
   if(marker){await page('restore',marker);marker=null}
   const metadata=new TextEncoder().encode(JSON.stringify({text,start:videoStart})+'\n');
   item=await send('clip',new Blob([metadata,...parts]));
   retried=false;
   }catch(error){
    if(!pair?.startsWith('["CTT Live",')||retried||!stream.getTracks().every(t=>t.readyState==='live'))throw error;
    if(rec?.state==='recording')rec.stop();
    if(!(await page('renewCTT','probe')).expired)throw error;
    retried=true;
    let stage='more',ready=false;
    for(let n=0;n<80;n++){
     if(n%4===0&&(await send('status')).stop)return;
     if(stage!=='more'){
      const result=await chrome.runtime.sendMessage({target:'page',tab,step:'pair'}).catch(()=>null);
      if(result?.pair){
       if(result.pair!==pair)throw Error('Restore the original CTT languages and restart to resume.');
       ready=true;break;
      }
     }
     if(stage!=='wait'){
      const check=await page('renewCTT',stage).catch(()=>({}));
      if(check.blocked)throw Error('CTT needs attention. Restore the demo and restart to resume.');
      if(check.clicked)stage=({more:'emergency',emergency:'start',start:'live',live:'wait'})[stage];
     }
     await sleep(300);
    }
    if(!ready)throw Error('CTT renewal stopped at '+stage+'. Open Live Translate with the same languages and restart to resume.');
   }
  }
 }catch(e){
  if(!connected)reply(e.message);
  try{await send('error',e.message)}catch{}
 }finally{
  if(marker)try{await page('restore',marker)}catch{}
  if(rec?.state==='recording')rec.stop();
  stream?.getTracks().forEach(t=>t.stop());await ctx?.close();
  chrome.runtime.sendMessage({target:'finished'}).catch(()=>{});
 }
}
