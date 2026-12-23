document.querySelector('form').onsubmit=async e=>{
 e.preventDefault();
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 const code=document.querySelector('input').value.trim();
 const result=await chrome.runtime.sendMessage({target:'worker',tab:tab.id,code});
 document.getElementById('msg').textContent=result;
 if(result.startsWith('Connected'))window.close();
};
