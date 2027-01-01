'use strict';
const $=(s)=>document.querySelector(s), $$=(s)=>[...document.querySelectorAll(s)];
const esc=(v)=>String(v==null?'':v).replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let csrf='',me=null,guest=false,categories=[],guides=[],templates=[],helplines=[],centres=null,activeCat='all',savedOnly=false,bookmarked=new Set();
let lang=localStorage.getItem('dhsk-lang')||'en';
const I18N={
en:{authSub:'Free help for everyday problems — government services, money, cyber safety, education, health and daily life. Hindi interface, English guides.',authPoint1:'Admin protected',authPoint1d:'Fake and fraudulent users can be blocked and removed.',authPoint2:'Your data stays private',authPoint2d:'Your email and phone are never shown to other users.',authPoint3:'AI assistant and guides',authPoint3d:'Ask in Hindi or English, or follow step-by-step guides.',login:'Log in',register:'Create account',loginSub:'Administrator and users log in here.',guest:'Browse as guest (no account needed)',forgot:'Forgot password?',createAccount:'Create your free account',regSub:'Your email and phone are never shown to other users.',fullName:'Full name',phoneOpt:'Phone (optional)',forgotSub:'Enter your email. The administrator will be notified and can give you a one-time reset code after verifying your identity.',resetCode:'Reset code (if admin gave you one)',newPassword:'New password',requestReset:'Request reset',resetPassword:'Reset password',back:'Back',home:'Home',guides:'Guides',centres:'Centres',ai:'AI Assistant',tools:'Tools',quiz:'Quiz',community:'Community',dashboard:'My Dashboard',actionPlan:'My Action Plan',addToPlan:'Add to My Action Plan',listenGuide:'Guide Suniye / Listen',pause:'Pause',resume:'Resume',stop:'Stop',speed:'Speed',speaking:'Speaking…',paused:'Paused',listenReady:'Tap Listen to hear this guide.',listenDone:'Finished listening.',listenUnsupported:'Listening is not supported in this browser. Please read the guide, or try Chrome.',listenChecking:'Checking voice…',listenNoVoice:'No voice is available in this browser/device, so the guide cannot be read aloud here. Try Chrome on your phone.',listenFailed:'Sorry, the guide could not be read aloud in this browser/device. Please read the guide, or try Chrome on your phone.',listenNote:'Guide text is in English; Hindi mode uses a Hindi voice for the same text.',admin:'Admin',install:'Install App',footerNote:'Free for everyone. Personal data is never shared publicly. Emergency 112. Online money fraud 1930. This site is not affiliated with any government department.',privacy:'Privacy Policy',terms:'Terms of Use',search:'Search a problem, for example UPI fraud, PAN card, EMI...',findSolution:'Find a Solution',askAI:'Ask AI Assistant',checkScam:'Check a Scam Message',reportIssue:'Report an Issue',chooseArea:'Choose Your Area',templates:'Free Templates',helplines:'Emergency & Helplines',announcements:'Announcements',saved:'Saved',logout:'Log out',loading:'Loading...',noResults:'No results. Try another word.'},
hi:{authSub:'रोज़ की समस्याओं के लिए मुफ़्त मदद — सरकारी सेवाएँ, पैसा, साइबर सुरक्षा, शिक्षा, स्वास्थ्य और दैनिक जीवन। Hindi interface, English guides.',authPoint1:'Admin सुरक्षा',authPoint1d:'फ़र्ज़ी और धोखाधड़ी वाले उपयोगकर्ता ब्लॉक और हटाए जा सकते हैं।',authPoint2:'आपका डेटा निजी है',authPoint2d:'आपका email और phone दूसरे उपयोगकर्ताओं को कभी नहीं दिखाया जाता।',authPoint3:'AI सहायक और गाइड',authPoint3d:'हिंदी या English में पूछें, या चरण-दर-चरण गाइड देखें।',login:'लॉग इन',register:'खाता बनाएँ',loginSub:'Administrator और उपयोगकर्ता यहाँ लॉग इन करें।',guest:'मेहमान के रूप में देखें (खाता ज़रूरी नहीं)',forgot:'पासवर्ड भूल गए?',createAccount:'अपना मुफ़्त खाता बनाएँ',regSub:'आपका email और phone दूसरे उपयोगकर्ताओं को कभी नहीं दिखाया जाता।',fullName:'पूरा नाम',phoneOpt:'Phone (वैकल्पिक)',forgotSub:'अपना email लिखें। Administrator को सूचना मिलेगी और पहचान सत्यापित करके वे एक बार का reset code दे सकते हैं।',resetCode:'Reset code (अगर admin ने दिया हो)',newPassword:'नया पासवर्ड',requestReset:'Reset माँगें',resetPassword:'पासवर्ड बदलें',back:'वापस',home:'होम',guides:'गाइड',centres:'केंद्र',ai:'AI सहायक',tools:'टूल',quiz:'क्विज़',community:'समुदाय',dashboard:'मेरा डैशबोर्ड',actionPlan:'मेरा एक्शन प्लान',addToPlan:'मेरे एक्शन प्लान में जोड़ें',listenGuide:'Guide Suniye / सुनें',pause:'रोकें (Pause)',resume:'फिर शुरू करें',stop:'बंद करें',speed:'गति',speaking:'बोल रहा है…',paused:'रुका हुआ है',listenReady:'गाइड सुनने के लिए Listen दबाएँ।',listenDone:'सुनना पूरा हुआ।',listenUnsupported:'इस browser में सुनने की सुविधा नहीं है। कृपया गाइड पढ़ें, या Chrome आज़माएँ।',listenChecking:'आवाज़ जाँच रहे हैं…',listenNoVoice:'इस browser/device में कोई आवाज़ उपलब्ध नहीं है, इसलिए यहाँ गाइड सुनाई नहीं जा सकती। कृपया अपने phone पर Chrome आज़माएँ।',listenFailed:'माफ़ करें, इस browser/device में गाइड सुनाई नहीं जा सकी। कृपया गाइड पढ़ें, या अपने phone पर Chrome आज़माएँ।',listenNote:'गाइड का text English में है; Hindi mode में उसी text को Hindi आवाज़ में सुनाया जाता है।',admin:'Admin',install:'ऐप इंस्टॉल करें',footerNote:'सभी के लिए मुफ़्त। निजी डेटा कभी सार्वजनिक नहीं किया जाता। आपातकाल 112। ऑनलाइन धोखाधड़ी 1930। यह साइट किसी सरकारी विभाग से जुड़ी नहीं है।',privacy:'गोपनीयता नीति',terms:'उपयोग की शर्तें',search:'समस्या खोजें, जैसे UPI fraud, PAN card, EMI...',findSolution:'समाधान खोजें',askAI:'AI सहायक से पूछें',checkScam:'संदिग्ध संदेश जाँचें',reportIssue:'समस्या रिपोर्ट करें',chooseArea:'अपना क्षेत्र चुनें',templates:'मुफ़्त टेम्पलेट',helplines:'आपातकाल और हेल्पलाइन',announcements:'घोषणाएँ',saved:'सहेजे हुए',logout:'लॉग आउट',loading:'लोड हो रहा है...',noResults:'कोई परिणाम नहीं। दूसरा शब्द आज़माएँ।'}};
const t=(k)=>(I18N[lang]&&I18N[lang][k])||I18N.en[k]||k;
function applyI18n(){document.documentElement.lang=lang==='hi'?'hi':'en';$$('[data-i18n]').forEach(el=>{el.textContent=t(el.dataset.i18n);});}
function toast(msg){const el=$('#toast');el.textContent=msg;el.hidden=false;setTimeout(()=>el.hidden=true,3400);}
// F-10: debounce fast-typing search inputs (~300 ms) so a slow earlier
// response cannot overwrite newer results.
function debounce(fn,ms){let t;return(...a)=>{clearTimeout(t);t=setTimeout(()=>fn(...a),ms);};}
async function api(method,url,body){
  if(method!=='GET'&&!csrf){const r=await fetch('/api/csrf');csrf=(await r.json()).csrfToken;}
  const r=await fetch(url,{method,headers:{'Content-Type':'application/json',...(method!=='GET'?{'x-csrf-token':csrf}:{})},body:body?JSON.stringify(body):undefined});
  const text=await r.text();let data={};try{data=JSON.parse(text);}catch(_){data={text};}
  if(!r.ok)throw new Error(data.error||'Something went wrong. Please try again.');
  return data;
}
const get=(u)=>api('GET',u),post=(u,b)=>api('POST',u,b||{}),patch=(u,b)=>api('PATCH',u,b||{}),del=(u)=>api('DELETE',u);
function highlight(text,q){const e=esc(text);if(!q)return e;try{return e.replace(new RegExp('('+q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','ig'),'<mark>$1</mark>');}catch(_){return e;}}
let currentPage='home';
let pendingCentreTab='gov'; // F-01: home card / search deep-link target for Centres
const PAGE_TITLES={home:'Home',guides:'Guides',centres:'Centres',ai:'AI Assistant',tools:'Tools',quiz:'Quiz',community:'Community',plans:'My Action Plan',dashboard:'My Dashboard',admin:'Admin',privacy:'Privacy Policy',terms:'Terms of Use',feedback:'Feedback',report:'Report an Issue'};
function nav(page){stopGuideSpeech();
  // F-08: leaving the quiz page stops its timer so an abandoned quiz can
  // never submit itself against a detached DOM.
  if(quizState&&quizState.timer){clearInterval(quizState.timer);quizState.timer=null;}
  currentPage=page;$$('.nav button').forEach(b=>b.classList.toggle('active',b.dataset.nav===page));
  document.title=(PAGE_TITLES[page]||'Home')+' — Dukh Harta, Sukh Karta';
  const render={home:renderHome,guides:renderGuides,centres:renderCentres,ai:renderAI,tools:renderTools,quiz:renderQuiz,community:renderCommunity,plans:renderActionPlans,dashboard:renderDashboard,admin:renderAdmin,privacy:renderPrivacy,terms:renderTerms,feedback:renderFeedback,report:renderReport};
  $('#main').innerHTML='<p class="muted">'+esc(t('loading'))+'</p>';
  (render[page]||renderHome)().then(()=>{const h1=$('#main h1');if(h1){h1.setAttribute('tabindex','-1');h1.focus({preventScroll:true});}}).catch(e=>{$('#main').innerHTML='<div class="card"><p class="error">'+esc(e.message)+'</p><button class="btn primary" onclick="location.reload()">Reload</button></div>';});
  window.scrollTo(0,0);}
document.addEventListener('click',(e)=>{
  const n=e.target.closest('[data-nav]');if(n){e.preventDefault();if(n.dataset.nav==='plans')currentPlanId=null;
    if(n.dataset.centreTarget)pendingCentreTab=n.dataset.centreTarget;
    nav(n.dataset.nav);}
  const lt=e.target.closest('[data-lang-toggle]');if(lt){stopGuideSpeech();lang=lang==='hi'?'en':'hi';localStorage.setItem('dhsk-lang',lang);applyI18n();if(!$('#appView').hidden)nav(currentPage);}
  const th=e.target.closest('[data-theme-toggle]');if(th){document.body.classList.toggle('dark');localStorage.setItem('dhsk-theme',document.body.classList.contains('dark')?'dark':'light');}
});
if(localStorage.getItem('dhsk-theme')==='dark')document.body.classList.add('dark');
let fontStep=Number(localStorage.getItem('dhsk-font')||0);
function applyFont(){document.documentElement.style.setProperty('--font',(16+fontStep*2)+'px');}
applyFont();
$('#fontBtn').onclick=()=>{fontStep=(fontStep+1)%3;localStorage.setItem('dhsk-font',fontStep);applyFont();toast('Font size '+(fontStep+1)+'/3');};
$('#contrastBtn').onclick=()=>{document.body.classList.toggle('contrast');toast(document.body.classList.contains('contrast')?'High contrast on':'High contrast off');};
window.addEventListener('online',()=>$('#offlineBar').hidden=true);
window.addEventListener('offline',()=>$('#offlineBar').hidden=false);
if(!navigator.onLine)$('#offlineBar').hidden=false;
let installPrompt=null;
window.addEventListener('beforeinstallprompt',(e)=>{e.preventDefault();installPrompt=e;$('#installBtn').hidden=false;});
$('#installBtn').onclick=async()=>{if(!installPrompt)return toast('Use your browser menu: Add to Home screen / Install app.');installPrompt.prompt();await installPrompt.userChoice;installPrompt=null;$('#installBtn').hidden=true;};
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(()=>{});}
// ---- auth ----
function showAuth(which){
  $('#loginForm').hidden=which!=='login';$('#registerForm').hidden=which!=='register';$('#forgotForm').hidden=which!=='forgot';
  $('#tabLogin').classList.toggle('active',which==='login');$('#tabRegister').classList.toggle('active',which==='register');
  $('#tabLogin').setAttribute('aria-selected',which==='login'?'true':'false');
  $('#tabRegister').setAttribute('aria-selected',which==='register'?'true':'false');
}
$('#tabLogin').onclick=()=>showAuth('login');$('#tabRegister').onclick=()=>showAuth('register');
$('#forgotBtn').onclick=()=>showAuth('forgot');$('#backLoginBtn').onclick=()=>showAuth('login');
$$('.pw-toggle').forEach(b=>b.onclick=()=>{const i=document.getElementById(b.dataset.target);i.type=i.type==='password'?'text':'password';b.textContent=i.type==='password'?'Show':'Hide';});
async function afterLogin(user){me=user;guest=false;await enterApp();}
$('#loginForm').onsubmit=async(e)=>{e.preventDefault();$('#loginError').hidden=true;$('#loginBtn').disabled=true;
  try{const d=await post('/api/auth/login',{email:$('#loginEmail').value,password:$('#loginPassword').value});await afterLogin(d.user);}
  catch(err){$('#loginError').textContent=err.message;$('#loginError').hidden=false;}finally{$('#loginBtn').disabled=false;}};
$('#registerForm').onsubmit=async(e)=>{e.preventDefault();$('#regError').hidden=true;$('#regBtn').disabled=true;
  try{const d=await post('/api/auth/register',{name:$('#regName').value,email:$('#regEmail').value,phone:$('#regPhone').value,password:$('#regPassword').value});await afterLogin(d.user);}
  catch(err){$('#regError').textContent=err.message;$('#regError').hidden=false;}finally{$('#regBtn').disabled=false;}};
$('#guestBtn').onclick=async()=>{me=null;guest=true;await enterApp();};
$('#forgotForm').onsubmit=async(e)=>{e.preventDefault();
  try{const d=await post('/api/auth/forgot',{email:$('#forgotEmail').value});$('#forgotMsg').textContent=d.message;}
  catch(err){$('#forgotMsg').textContent=err.message;}};
$('#doResetBtn').onclick=async()=>{
  try{await post('/api/auth/reset',{email:$('#forgotEmail').value,code:$('#resetCode').value,newPassword:$('#resetPassword').value});
    toast('Password changed. Please log in.');showAuth('login');}
  catch(err){$('#forgotMsg').textContent=err.message;}};
$('#authBtn').onclick=async()=>{
  if(guest||!me){location.reload();return;}
  try{await post('/api/auth/logout');}catch(_){} location.reload();};
$('#notifBtn').onclick=()=>nav('dashboard');
async function enterApp(){
  $('#authView').hidden=true;$('#appView').hidden=false;
  $('#whoami').textContent=me?('👤 '+me.firstName+' ('+me.role+')'):'👤 Guest';
  $('#authBtn').textContent=me?t('logout'):'Log in';
  $('#navAdmin').hidden=!(me&&['admin','moderator'].includes(me.role));
  const [cats,g,tmpl,help,cen]=await Promise.all([get('/api/categories'),get('/api/guides'),get('/api/templates'),get('/api/helplines'),get('/api/centres')]);
  categories=cats.categories;guides=g.guides;templates=tmpl.templates;helplines=help.helplines;centres=cen;
  if(me){try{const bm=await get('/api/bookmarks');bookmarked=new Set(bm.bookmarks.map(x=>x.id));}catch(_){}}
  else{try{bookmarked=new Set(JSON.parse(localStorage.getItem('dhsk-saved')||'[]'));}catch(_){bookmarked=new Set();}}
  await refreshNotifCount();
  nav(me&&me.role==='admin'?'admin':'home');
}
async function refreshNotifCount(){
  if(!me){$('#notifCount').textContent='';return;}
  try{const d=await get('/api/dashboard');$('#notifCount').textContent=d.unreadNotifications?('('+d.unreadNotifications+')'):'';}catch(_){}
}
function guideCard(g,q){
  const saved=bookmarked.has(g.id);
  return `<article class="card"><span class="badge">${esc((categories.find(c=>c.id===g.category)||{}).name||g.category)}</span>
  <h3>${highlight(g.title,q||'')}</h3><p>${highlight(g.summary,q||'')}</p>
  <div class="row"><button class="btn primary small-btn" data-guide="${esc(g.id)}">View Solution</button>
  <button class="btn ghost small-btn" data-save="${esc(g.id)}">${saved?'⭐ Saved':'☆ Save'}</button>
  <button class="btn green small-btn" data-plan="${esc(g.id)}">✅ ${esc(t('addToPlan'))}</button>
  <button class="btn orange small-btn" data-listen-card="${esc(g.id)}" aria-label="${esc(t('listenGuide'))}: ${esc(g.title)}">🔊 ${esc(t('listenGuide'))}</button>
  <a class="btn ghost small-btn" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(g.title+' — '+g.summary)}">WhatsApp Share</a></div></article>`;
}
function bindGuideButtons(root){
  (root||document).querySelectorAll('[data-guide]').forEach(b=>b.onclick=()=>openGuide(b.dataset.guide));
  (root||document).querySelectorAll('[data-save]').forEach(b=>b.onclick=()=>toggleSave(b.dataset.save,b));
  (root||document).querySelectorAll('[data-plan]').forEach(b=>b.onclick=()=>addToActionPlan(b.dataset.plan,b));
  (root||document).querySelectorAll('[data-listen-card]').forEach(b=>b.onclick=async()=>{await openGuide(b.dataset.listenCard);const g=guides.find(x=>x.id===b.dataset.listenCard);if(g)startGuideSpeech(g);});
}
async function toggleSave(id,btn){
  if(bookmarked.has(id)){
    bookmarked.delete(id);
    if(me){try{await del('/api/bookmarks/'+encodeURIComponent(id));}catch(e){toast(e.message);}}
    else localStorage.setItem('dhsk-saved',JSON.stringify([...bookmarked]));
    toast('Removed from saved guides.');
  }else{
    bookmarked.add(id);
    if(me){try{await post('/api/bookmarks',{guideId:id});}catch(e){toast(e.message);}}
    else localStorage.setItem('dhsk-saved',JSON.stringify([...bookmarked]));
    // cache saved guide for offline reading (public guide data only)
    const g=guides.find(x=>x.id===id);if(g){try{const c=JSON.parse(localStorage.getItem('dhsk-offline-guides')||'{}');c[id]=g;localStorage.setItem('dhsk-offline-guides',JSON.stringify(c));}catch(_){}}
    toast('Guide saved.');
  }
  if(btn)btn.textContent=bookmarked.has(id)?'⭐ Saved':'☆ Save';
}
async function openGuide(id){
  let g=guides.find(x=>x.id===id);
  if(!g){try{g=(await get('/api/guides/'+encodeURIComponent(id))).guide;}catch(_){
    try{g=JSON.parse(localStorage.getItem('dhsk-offline-guides')||'{}')[id];}catch(__){}}}
  if(!g)return toast('Guide not found.');
  post('/api/guides/'+encodeURIComponent(id)+'/view').catch(()=>{});
  if(!openModal(`<span class="badge">${esc((categories.find(c=>c.id===g.category)||{}).name||g.category)}</span>
  <h2>${esc(g.title)}</h2><p>${esc(g.summary)}</p>
  ${listenBoxHtml(g)}
  <h3>Step by step</h3><ol>${g.steps.map(s=>'<li>'+esc(s)+'</li>').join('')}</ol>
  <div class="warn"><strong>Do not:</strong> ${esc(g.dont||'')}</div>
  <p><strong>Report / help:</strong> ${esc(g.report||'')}</p>
  ${g.disclaimer?`<div class="warn">${esc(g.disclaimer)}</div>`:''}
  <p class="muted small">Last reviewed: ${esc(g.lastReviewed||'—')}. Guidance only — verify important details on the official website.</p>
  <div class="row"><button class="btn primary small-btn" id="copyGuideBtn">Copy Guide</button>
  <button class="btn ghost small-btn" data-save="${esc(g.id)}">${bookmarked.has(g.id)?'⭐ Saved':'☆ Save'}</button>
  <button class="btn green small-btn" data-plan="${esc(g.id)}">✅ ${esc(t('addToPlan'))}</button>
  <a class="btn ghost small-btn" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(g.title+' — '+g.summary)}">WhatsApp Share</a></div>
  <div id="guideComments"><p class="muted">${esc(t('loading'))}</p></div>`))return;
  $('#copyGuideBtn').onclick=async()=>{
    const text=g.title+'\n'+g.summary+'\n'+g.steps.map((s,i)=>(i+1)+'. '+s).join('\n')+'\nDo not: '+g.dont+'\nReport/help: '+g.report+'\n— Dukh Harta, Sukh Karta';
    try{await navigator.clipboard.writeText(text);toast('Guide copied.');}catch(_){toast('Copy failed. Select and copy manually.');}};
  bindGuideButtons($('#modalBody'));
  bindListenControls(g);
  loadGuideComments(id);
}
async function loadGuideComments(id){
  const box=$('#guideComments');if(!box)return;
  try{
    const d=await get('/api/guides/'+encodeURIComponent(id)+'/comments');
    box.innerHTML=`<h3>Rating ${d.rating.average?('⭐ '+d.rating.average+' ('+d.rating.count+')'):'— not rated yet'}</h3>
    ${me?`<div class="row"><select id="rateSel" style="width:auto" aria-label="Rate this guide from 1 to 5"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select>
    <button class="btn green small-btn" id="rateBtn">Rate this guide</button></div>
    <label>Your comment<textarea id="commentText" rows="2" placeholder="Helpful comment, no personal data"></textarea></label>
    <button class="btn primary small-btn" id="commentBtn">Post Comment</button>`
    :'<p class="muted">Log in to rate and comment.</p>'}
    <div>${d.comments.length?d.comments.map(c=>`<div class="list-item"><strong>${esc(c.author)}</strong> <span class="muted small">${esc((c.createdAt||'').slice(0,10))}</span><p>${esc(c.body)}</p>
    ${me?`<button class="btn ghost small-btn" data-report-content="comment:${c.id}">Report</button>`:''}</div>`).join(''):'<p class="muted">No comments yet.</p>'}</div>`;
    const rb=$('#rateBtn');if(rb)rb.onclick=async()=>{try{await post('/api/guides/'+encodeURIComponent(id)+'/review',{rating:Number($('#rateSel').value)});toast('Thanks for rating.');loadGuideComments(id);}catch(e){toast(e.message);}};
    const cb=$('#commentBtn');if(cb)cb.onclick=async()=>{try{await post('/api/guides/'+encodeURIComponent(id)+'/comments',{body:$('#commentText').value});toast('Comment posted.');loadGuideComments(id);}catch(e){toast(e.message);}};
    box.querySelectorAll('[data-report-content]').forEach(b=>b.onclick=async()=>{
      const reason=prompt('Why is this content wrong or abusive?');if(!reason)return;
      const [type,tid]=b.dataset.reportContent.split(':');
      try{await post('/api/content/report',{targetType:type,targetId:tid,reason});toast('Reported to moderator. Thank you.');}catch(e){toast(e.message);}});
  }catch(e){box.innerHTML='<p class="error">'+esc(e.message)+'</p>';}
}
let lastModalOpener=null;
function openModal(html){
  if(!html||!String(html).trim()){toast('Nothing to show yet. Please try again.');return false;}
  lastModalOpener=document.activeElement;
  $('#modalBody').innerHTML=html;$('#guideModal').hidden=false;$('#modalClose').focus();return true;
}
function closeModal(){stopGuideSpeech();$('#guideModal').hidden=true;$('#modalBody').innerHTML='';
  // F-04: return focus to whatever opened the modal.
  if(lastModalOpener&&document.contains(lastModalOpener)){lastModalOpener.focus();lastModalOpener=null;}}
// F-04: keep Tab inside the modal while it is open.
$('#guideModal').addEventListener('keydown',(e)=>{
  if(e.key!=='Tab'||$('#guideModal').hidden)return;
  const els=[...$('#guideModal').querySelectorAll('button,a[href],input,select,textarea,[tabindex]:not([tabindex="-1"])')].filter(el=>!el.disabled&&el.offsetParent!==null);
  if(!els.length)return;
  const first=els[0],last=els[els.length-1];
  if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
  else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
});
$('#guideModal').hidden=true;$('#modalBody').innerHTML='';
$('#modalClose').onclick=closeModal;
$('#guideModal').addEventListener('click',(e)=>{if(e.target.id==='guideModal')closeModal();});
document.addEventListener('keydown',(e)=>{if(e.key==='Escape'&&!$('#guideModal').hidden)closeModal();});

// ---- Guide Suniye (Read Aloud, Week 2) ----
// Browser built-in speechSynthesis only: no external API, no cost,
// no personal data collected or sent. Reads only the guide's own text.
// === Guide Suniye pure helpers (start) ===
const GUIDE_SPEECH_RATES=[0.75,1,1.25];
function speechLangFor(language){return language==='hi'?'hi-IN':'en-IN';}
function guideSpeechParts(guide,language){
  if(!guide)return [];
  const hi=language==='hi',parts=[];
  const clean=(v)=>String(v==null?'':v).trim();
  if(clean(guide.title))parts.push((hi?'Guide suniye. ':'Listen to the guide. ')+clean(guide.title)+'.');
  if(clean(guide.summary))parts.push(clean(guide.summary));
  const steps=Array.isArray(guide.steps)?guide.steps:[];
  steps.forEach((step,i)=>{if(clean(step))parts.push((hi?'चरण ':'Step ')+(i+1)+': '+clean(step));});
  if(clean(guide.dont))parts.push((hi?'ध्यान दें: ':'Warning: ')+clean(guide.dont));
  if(clean(guide.report))parts.push((hi?'Report या मदद: ':'Report or help: ')+clean(guide.report));
  return parts;
}
function chunkSpeechParts(parts,maxLen){
  const limit=maxLen||180,chunks=[];
  (parts||[]).forEach((part)=>{
    let rest=String(part||'').trim();
    while(rest.length>limit){
      let cut=rest.lastIndexOf('. ',limit);
      if(cut<40)cut=rest.lastIndexOf(' ',limit);
      if(cut<40)cut=limit;
      chunks.push(rest.slice(0,cut+1).trim());
      rest=rest.slice(cut+1).trim();
    }
    if(rest)chunks.push(rest);
  });
  return chunks.filter(Boolean);
}
function buildGuideSpeechChunks(guide,language){
  return chunkSpeechParts(guideSpeechParts(guide,language),180);
}
// === Guide Suniye pure helpers (end) ===
let speechState={guideId:null,status:'idle',rate:1,chunks:[],index:0,token:0,voiceAvailable:false,failed:false};
function speechSupported(){return typeof window!=='undefined'&&'speechSynthesis' in window&&typeof SpeechSynthesisUtterance!=='undefined';}
function pickSpeechVoice(language){
  if(!speechSupported())return null;
  const want=speechLangFor(language),prefix=want.slice(0,2);
  const voices=speechSynthesis.getVoices()||[];
  return voices.find(v=>v.lang===want)||voices.find(v=>String(v.lang||'').toLowerCase().startsWith(prefix))||null;
}
function availableSpeechVoices(){
  if(!speechSupported())return [];
  try{return speechSynthesis.getVoices()||[];}catch(_){return [];}
}
// Some browsers load voices asynchronously; wait briefly for
// voiceschanged before deciding no voice exists. Never claim speech
// happened when getVoices() is empty (truthfulness fix, 2026-12-28).
function waitForSpeechVoices(callback){
  if(availableSpeechVoices().length){callback(true);return;}
  let settled=false;
  const finish=(force)=>{if(settled)return;
    // A voiceschanged event with still-empty voices is not final;
    // keep waiting until voices appear or the timeout forces a result.
    if(!force&&!availableSpeechVoices().length)return;
    settled=true;
    if(typeof speechSynthesis.removeEventListener==='function'){
      try{speechSynthesis.removeEventListener('voiceschanged',onVoices);}catch(_){}}
    callback(availableSpeechVoices().length>0);};
  const onVoices=()=>finish(false);
  if(typeof speechSynthesis.addEventListener==='function'){
    speechSynthesis.addEventListener('voiceschanged',onVoices);
  }
  setTimeout(()=>finish(true),1000);
}
if(speechSupported()&&typeof speechSynthesis.addEventListener==='function'){
  speechSynthesis.addEventListener('voiceschanged',()=>{updateSpeechUI();});
}
function listenBoxHtml(g){
  if(!speechSupported()){
    return `<div class="listen-box" role="note"><strong>🔊 ${esc(t('listenGuide'))}</strong>
    <p class="muted">${esc(t('listenUnsupported'))}</p></div>`;
  }
  return `<div class="listen-box">
  <strong>🔊 ${esc(t('listenGuide'))}</strong>
  <p class="muted small">${esc(t('listenNote'))}</p>
  <div class="row listen-controls">
    <button type="button" class="btn primary listen-btn" data-speech-play aria-label="${esc(t('listenGuide'))}">▶ ${esc(t('listenGuide'))}</button>
    <button type="button" class="btn ghost listen-btn" data-speech-pause aria-label="${esc(t('pause'))}">⏸ ${esc(t('pause'))}</button>
    <button type="button" class="btn ghost listen-btn" data-speech-resume aria-label="${esc(t('resume'))}">▶ ${esc(t('resume'))}</button>
    <button type="button" class="btn orange listen-btn" data-speech-stop aria-label="${esc(t('stop'))}">⏹ ${esc(t('stop'))}</button>
    <label class="listen-speed">${esc(t('speed'))}
      <select data-speech-rate aria-label="${esc(t('speed'))}">
        ${GUIDE_SPEECH_RATES.map(r=>`<option value="${r}"${r===speechState.rate?' selected':''}>${r}x</option>`).join('')}
      </select></label>
  </div>
  <p class="muted small" data-speech-status aria-live="polite">${esc(t('listenReady'))}</p>
  </div>`;
}
function updateSpeechUI(){
  const st=speechState.status;
  $$('[data-speech-status]').forEach(el=>{
    el.textContent=st==='speaking'?('🔊 '+t('speaking')+' '+(speechState.index+1)+'/'+speechState.chunks.length)
      :st==='paused'?('⏸ '+t('paused'))
      :st==='checking'?('🔊 '+t('listenChecking'))
      :st==='noVoice'?('⚠️ '+t('listenNoVoice'))
      :st==='failed'?('⚠️ '+t('listenFailed'))
      :st==='done'?('✅ '+t('listenDone')):t('listenReady');});
  $$('[data-speech-play]').forEach(b=>{b.disabled=(st==='speaking'||st==='checking');});
  $$('[data-speech-pause]').forEach(b=>{b.disabled=(st!=='speaking');});
  $$('[data-speech-resume]').forEach(b=>{b.disabled=(st!=='paused');});
  $$('[data-speech-stop]').forEach(b=>{b.disabled=!(st==='speaking'||st==='paused');});
  $$('[data-speech-rate]').forEach(sel=>{sel.value=String(speechState.rate);});
}
function speakNextChunk(token){
  if(token!==speechState.token)return;
  if(speechState.index>=speechState.chunks.length){
    // Finished only on clean completion: every chunk ended without
    // error AND a real voice was available. Anything else is a
    // truthful warning, never a misleading success message.
    speechState.status=(!speechState.failed&&speechState.voiceAvailable)?'done':'failed';
    speechState.guideId=null;updateSpeechUI();return;
  }
  const u=new SpeechSynthesisUtterance(speechState.chunks[speechState.index]);
  u.lang=speechLangFor(lang);u.rate=speechState.rate;
  const voice=pickSpeechVoice(lang);if(voice)u.voice=voice;
  u.onend=()=>{if(token!==speechState.token)return;speechState.index+=1;speakNextChunk(token);};
  u.onerror=(e)=>{if(token!==speechState.token)return;
    // 'interrupted'/'canceled' come from our own stop/cancel/restart.
    if(e&&(e.error==='canceled'||e.error==='interrupted'))return;
    // Real speech failure: stop the queue cleanly and warn truthfully
    // instead of skipping ahead and claiming Finished listening.
    speechState.failed=true;speechState.token+=1;
    try{speechSynthesis.cancel();}catch(_){}
    speechState.status='failed';speechState.guideId=null;updateSpeechUI();};
  speechState.status='speaking';updateSpeechUI();
  speechSynthesis.speak(u);
}
function startGuideSpeech(guide){
  if(!speechSupported()){toast(t('listenUnsupported'));return false;}
  const chunks=buildGuideSpeechChunks(guide,lang);
  if(!chunks.length){toast(t('noResults'));return false;}
  speechState.token+=1;const token=speechState.token;
  speechSynthesis.cancel();
  speechState.guideId=guide.id;speechState.chunks=chunks;speechState.index=0;
  speechState.failed=false;speechState.voiceAvailable=false;
  speechState.status='checking';updateSpeechUI();
  waitForSpeechVoices((hasVoice)=>{
    if(token!==speechState.token)return;
    if(!hasVoice){
      // No usable voice: say so clearly, reset controls truthfully
      // (Listen enabled, Pause/Resume/Stop disabled), no Finished.
      speechState.voiceAvailable=false;speechState.status='noVoice';
      speechState.guideId=null;speechState.index=0;updateSpeechUI();return;
    }
    speechState.voiceAvailable=true;
    // Small delay lets cancel() settle in Chrome before speaking again.
    setTimeout(()=>speakNextChunk(token),60);
  });
  return true;
}
function pauseGuideSpeech(){
  if(speechSupported()&&speechState.status==='speaking'){
    speechSynthesis.pause();speechState.status='paused';updateSpeechUI();}
}
function resumeGuideSpeech(){
  if(speechSupported()&&speechState.status==='paused'){
    speechSynthesis.resume();speechState.status='speaking';updateSpeechUI();}
}
function stopGuideSpeech(){
  speechState.token+=1;
  if(speechSupported()){try{speechSynthesis.cancel();}catch(_){}}
  if(speechState.status==='speaking'||speechState.status==='paused'
      ||speechState.status==='checking'||speechState.status==='noVoice'
      ||speechState.status==='failed'){
    speechState.status='idle';speechState.guideId=null;speechState.index=0;
    speechState.failed=false;
  }
  updateSpeechUI();
}
function bindListenControls(guide){
  const box=$('#modalBody .listen-box');if(!box)return;
  const play=box.querySelector('[data-speech-play]');
  if(play)play.onclick=()=>startGuideSpeech(guide);
  const pause=box.querySelector('[data-speech-pause]');
  if(pause)pause.onclick=pauseGuideSpeech;
  const resume=box.querySelector('[data-speech-resume]');
  if(resume)resume.onclick=resumeGuideSpeech;
  const stop=box.querySelector('[data-speech-stop]');
  if(stop)stop.onclick=stopGuideSpeech;
  const rate=box.querySelector('[data-speech-rate]');
  if(rate)rate.onchange=()=>{
    const r=Number(rate.value);
    if(GUIDE_SPEECH_RATES.includes(r))speechState.rate=r;
    // Utterance rate cannot change mid-speech: restart the current chunk
    // only while speaking. While paused, keep the paused state — the new
    // rate applies to the next chunk on resume (F-15).
    if(speechState.status==='speaking'){
      speechState.token+=1;const token=speechState.token;
      speechSynthesis.cancel();
      setTimeout(()=>speakNextChunk(token),60);
    }
    updateSpeechUI();
  };
  updateSpeechUI();
}
window.addEventListener('beforeunload',()=>{if(speechSupported())speechSynthesis.cancel();});

// ---- pages: home / guides / centres / tools ----
async function renderHome(){
  const ann=await get('/api/announcements').catch(()=>({announcements:[]}));
  $('#main').innerHTML=`
  <section class="hero card"><img src="/logo.svg" alt="Dukh Harta, Sukh Karta logo" class="hero-logo">
  <h1>Dukh Harta, Sukh Karta</h1><p class="tagline">Removes Sorrow • Brings Happiness</p>
  <p>${lang==='hi'?'हर समस्या का समाधान — गाइड खोजें, AI से पूछें, संदिग्ध संदेश जाँचें, कैलकुलेटर उपयोग करें या admin को रिपोर्ट करें। सब मुफ़्त।':'Every problem has a solution. Search a guide, ask the AI assistant, check a suspicious message, use calculators, download templates, or report an issue — all free.'}</p>
  <div class="toolbar" style="max-width:640px;margin:auto"><input id="homeSearch" type="search" aria-label="Search a problem" placeholder="${esc(t('search'))}" list="searchSuggest"><datalist id="searchSuggest"></datalist>
  <button class="btn primary" id="homeSearchBtn">${esc(t('findSolution'))}</button></div>
  <div id="homeSearchMeta" class="muted small"></div>
  <div class="hero-actions"><button class="btn primary" data-nav="ai">🤖 ${esc(t('askAI'))}</button>
  <button class="btn green" data-nav="tools">🕵️ ${esc(t('checkScam'))}</button>
  <button class="btn orange" data-nav="report">🚨 ${esc(t('reportIssue'))}</button></div>
  <p class="muted">${guides.length} guides • ${categories.length} areas • ${templates.length} templates • Hindi interface, English guides</p></section>
  ${ann.announcements.length?`<h2 class="section-title">📢 ${esc(t('announcements'))}</h2>`+ann.announcements.map(a=>`<div class="list-item"><span class="badge">${esc(a.kind)}</span> <strong>${esc(a.title)}</strong><p>${esc(a.body)}</p></div>`).join(''):''}
  <h2 class="section-title">${esc(t('chooseArea'))}</h2>
  <div class="grid">${categories.map(c=>`<article class="card"><h3>${esc(c.icon)} ${esc(c.name)}</h3><p>${esc(c.desc)}</p>
    <button class="btn ghost small-btn" data-cat="${esc(c.id)}">View Guides</button></article>`).join('')}</div>
  <h2 class="section-title">🏛️ Centres</h2>
  <div class="grid">
    ${[['centres','gov','🏛️ Government Services'],['centres','finance','💰 Financial Centre'],['centres','cyber','🛡️ Cybersecurity Centre'],['centres','education','🎓 Education & Career'],['centres','health','❤️ Health & Emergency'],['centres','daily','🏠 Daily-Life Centre'],['quiz','','🧠 Quiz Centre'],['community','','👥 Community & Support']].map(([p,tab,label])=>`<article class="card"><h3>${label}</h3><button class="btn primary small-btn" data-nav="${p}"${tab?` data-centre-target="${tab}"`:''}>Open</button></article>`).join('')}
  </div>
  <h2 class="section-title">${esc(t('templates'))}</h2><div class="grid" id="templateGrid">${templateCards()}</div>
  <h2 class="section-title">${esc(t('helplines'))}</h2>
  <div class="grid">${helplines.map(h=>`<article class="card"><h3>${esc(h.name)}</h3><p>${esc(h.desc)}</p><a class="btn green" href="tel:${esc(h.number)}">📞 ${esc(h.number)}</a>${h.lastVerified?`<p class="muted small">Last verified: ${esc(h.lastVerified)}</p>`:''}</article>`).join('')}</div>`;
  $$('#main [data-cat]').forEach(b=>b.onclick=()=>{activeCat=b.dataset.cat;savedOnly=false;nav('guides');});
  const doSearch=async()=>{
    const q=$('#homeSearch').value.trim();if(!q)return nav('guides');
    sessionStorage.setItem('dhsk-q',q);nav('guides');};
  $('#homeSearchBtn').onclick=doSearch;
  $('#homeSearch').addEventListener('keydown',e=>{if(e.key==='Enter')doSearch();});
  $('#homeSearch').addEventListener('input',debounce(async(e)=>{
    const q=e.target.value.trim();if(q.length<2)return;
    try{const d=await get('/api/search?q='+encodeURIComponent(q));
      const box=$('#searchSuggest');
      if(box&&$('#homeSearch')&&$('#homeSearch').value.trim()===q)
        box.innerHTML=d.suggestions.map(s=>`<option value="${esc(s)}">`).join('');
    }catch(_){}},300));
  try{
    const pop=me?await get('/api/search/popular'):{popular:[]};
    const recent=me?(await get('/api/search/history')).history.slice(0,5).map(h=>h.query):JSON.parse(localStorage.getItem('dhsk-recent')||'[]');
    const bits=[];
    if(pop.popular.length)bits.push('Popular: '+pop.popular.map(esc).join(', '));
    if(recent.length)bits.push('Recent: '+recent.map(esc).join(', '));
    $('#homeSearchMeta').textContent=bits.join(' • ');
  }catch(_){}
}
function templateCards(){
  return templates.map(x=>`<article class="card"><h3>${esc(x.name)}</h3><p>${esc(x.desc)}</p>
  <div class="row"><button class="btn ghost small-btn" data-preview-template="${esc(x.id)}">Preview</button>
  <a class="btn primary small-btn" href="/api/templates/${encodeURIComponent(x.id)}/download">Download</a></div></article>`).join('');
}
document.addEventListener('click',async(e)=>{
  const pv=e.target.closest('[data-preview-template]');if(!pv)return;
  try{const r=await fetch('/api/templates/'+encodeURIComponent(pv.dataset.previewTemplate)+'/download');
    const text=await r.text();
    if(!r.ok||!text.trim())throw new Error('Template preview could not be loaded. Please try Download instead.');
    openModal('<h2>Template Preview</h2><pre style="white-space:pre-wrap">'+esc(text)+'</pre>'+
    `<a class="btn primary" href="/api/templates/${encodeURIComponent(pv.dataset.previewTemplate)}/download">Download</a>`);
  }catch(err){toast(err.message);}
});
async function renderGuides(){
  const q0=sessionStorage.getItem('dhsk-q')||'';sessionStorage.removeItem('dhsk-q');
  $('#main').innerHTML=`<h1>${esc(t('guides'))}</h1>
  <div class="toolbar"><input id="guideSearch" type="search" aria-label="Search guides" placeholder="${esc(t('search'))}" value="${esc(q0)}">
  <button id="savedFilter" class="btn ${savedOnly?'primary':'ghost'}" type="button">⭐ ${esc(t('saved'))}</button></div>
  <div class="chips" id="guideFilters">
    <button class="chip ${activeCat==='all'?'active':''}" data-filter="all">All</button>
    ${categories.map(c=>`<button class="chip ${activeCat===c.id?'active':''}" data-filter="${esc(c.id)}">${esc(c.icon)} ${esc(c.name)}</button>`).join('')}
  </div><div id="guideResults"></div>`;
  const draw=async()=>{
    const input=$('#guideSearch');if(!input)return;
    const q=input.value.trim();
    let list=guides,extra='';
    if(q){
      const d=await get('/api/search?q='+encodeURIComponent(q)+(activeCat!=='all'?'&category='+activeCat:''));
      // F-10: a superseded search must not overwrite newer results.
      if(!$('#guideSearch')||$('#guideSearch').value.trim()!==q)return;
      list=d.guides;
      if(!me&&q){const rec=JSON.parse(localStorage.getItem('dhsk-recent')||'[]');localStorage.setItem('dhsk-recent',JSON.stringify([q,...rec.filter(x=>x!==q)].slice(0,5)));}
      const bits=[];
      if(d.government.length)bits.push('<h3>🏛️ Government</h3>'+d.government.map(s=>`<div class="list-item"><strong>${esc(s.name)}</strong><p>${esc(s.desc)}</p><button class="btn ghost small-btn" data-nav="centres" data-centre-target="gov">Open Centre</button></div>`).join(''));
      if(d.education.length)bits.push('<h3>🎓 Education</h3>'+d.education.map(s=>`<div class="list-item"><strong>${esc(s.title)}</strong> <span class="badge">${esc(s.level)}</span><p>${esc(s.desc)}</p></div>`).join(''));
      if(d.templates.length)bits.push('<h3>📄 Templates</h3><div class="grid">'+d.templates.map(x=>`<article class="card"><h3>${esc(x.name)}</h3><p>${esc(x.desc)}</p><a class="btn primary small-btn" href="/api/templates/${encodeURIComponent(x.id)}/download">Download</a></article>`).join('')+'</div>');
      if(d.related.length)bits.push('<p class="muted">Related: '+d.related.map(r=>esc(r.title)).join(' • ')+'</p>');
      extra=bits.join('');
    }else if(activeCat!=='all'){list=guides.filter(g=>g.category===activeCat);}
    if(savedOnly)list=list.filter(g=>bookmarked.has(g.id));
    $('#guideResults').innerHTML=(list.length?'<div class="grid">'+list.map(g=>guideCard(g,q)).join('')+'</div>'
      :'<p class="muted">'+esc(t('noResults'))+'</p>')+extra;
    bindGuideButtons($('#guideResults'));
  };
  $('#guideSearch').addEventListener('input',debounce(()=>draw().catch(e=>toast(e.message)),300));
  $$('#guideFilters [data-filter]').forEach(b=>b.onclick=()=>{activeCat=b.dataset.filter;renderGuides();});
  $('#savedFilter').onclick=()=>{savedOnly=!savedOnly;renderGuides();};
  await draw();
}
async function renderCentres(){
  // F-01: open the tab requested by a home card / search result when set,
  // otherwise the gov tab. The pending target is consumed once.
  const startTab=pendingCentreTab||'gov';pendingCentreTab='gov';
  if(!centres)centres=await get('/api/centres');
  const gov=await get('/api/centres/government');
  $('#main').innerHTML=`<h1>${esc(t('centres'))}</h1>
  <div class="tabs" id="centreTabs" role="tablist" aria-label="Centres">
    ${[['gov','🏛️ Government'],['finance','💰 Finance'],['cyber','🛡️ Cybersecurity'],['education','🎓 Education'],['health','❤️ Health'],['daily','🏠 Daily Life'],['documents','📄 Documents']].map(([id,label])=>`<button class="tab" data-centre="${id}" type="button" role="tab" aria-selected="false">${label}</button>`).join('')}
  </div><div id="centreBody"></div>`;
  const bodies={
    gov:()=>`<div class="warn">${esc(gov.disclaimer)}</div><div class="grid">${gov.services.map(s=>`
      <article class="card"><h3>${esc(s.name)}</h3><p>${esc(s.desc)}</p>
      <p><strong>Eligibility:</strong> ${esc(s.eligibility)}</p>
      <p><strong>Documents:</strong></p><ul>${s.documents.map(d=>'<li>'+esc(d)+'</li>').join('')}</ul>
      <p><strong>Steps:</strong></p><ol>${s.steps.map(d=>'<li>'+esc(d)+'</li>').join('')}</ol>
      <div class="warn">⚠️ ${esc(s.warnings)}</div>
      <p class="muted small">Guidance last checked: ${esc(s.lastVerified)}. Verify on the official website.</p>
      <a class="btn primary small-btn" target="_blank" rel="noopener" href="${esc(s.official)}">Official Website ↗</a></article>`).join('')}</div>`,
    finance:()=>`<p class="muted">Financial education and calculators. Estimates only — not financial advice or guaranteed returns.</p>
      <div id="financeCalcs"></div>
      <h3>Learn</h3><div class="grid">${guides.filter(g=>g.category==='money').map(g=>guideCard(g)).join('')}</div>`,
    cyber:()=>`<div class="warn">Scam Checker result is an assessment, not a guarantee that a message or website is safe. Never enter passwords, OTPs, PINs or full payment details here. Report fraud: <a href="tel:1930">1930</a> and <a target="_blank" rel="noopener" href="https://cybercrime.gov.in">cybercrime.gov.in</a>.</div>
      <div id="cyberTool"></div>
      <h3>Fraud Prevention Checklist</h3><div class="card"><ul>
      <li>Never share OTP, PIN, CVV or password.</li><li>Verify sender and website domain spelling.</li>
      <li>Urgency + link + payment demand = stop and verify.</li><li>Confirm UPI payment in your own app, not a screenshot.</li>
      <li>Use strong unique passwords and two-step verification.</li></ul>
      <button class="btn green" data-nav="quiz">Take Cyber Safety Quiz</button></div>
      <h3>Guides</h3><div class="grid">${guides.filter(g=>g.category==='tech').map(g=>guideCard(g)).join('')}</div>`,
    education:()=>`<div class="toolbar"><input id="eduSearch" type="search" aria-label="Search subjects" placeholder="Search subjects, for example Python, DBMS, interview...">
      <select id="eduLevel" style="width:auto"><option value="">All levels</option><option>Beginner</option><option>Intermediate</option><option>All levels</option></select></div>
      <div class="grid" id="eduGrid"></div>
      <div class="row"><button class="btn primary" data-nav="quiz">Practice MCQs in Quiz Centre</button>
      <a class="btn ghost" href="/api/templates/study-notes/download">Download Study Notes Template</a></div>`,
    health:()=>`<div class="warn"><strong>Medical disclaimer:</strong> General awareness only. This site does not diagnose or prescribe. In an emergency call <a href="tel:112">112</a> / Ambulance <a href="tel:108">108</a>. Mental health support: Tele-MANAS <a href="tel:14416">14416</a>.</div>
      <div class="grid">${centres.health.map(h=>`<article class="card"><h3>${esc(h.title)}</h3><p>${esc(h.desc)}</p></article>`).join('')}</div>
      <h3>Health Guides</h3><div class="grid">${guides.filter(g=>g.category==='health').map(g=>guideCard(g)).join('')}</div>`,
    daily:()=>`<div class="grid">${centres.daily.map(h=>`<article class="card"><h3>${esc(h.title)}</h3><p>${esc(h.desc)}</p></article>`).join('')}</div>
      <h3>Letter, Application and Email Generator</h3><div id="generatorBox"></div>
      <h3>Hindi–English Common Phrases (limited helper)</h3>
      <div class="card">${centres.phrases.map(p=>`<p><strong>${esc(p.en)}</strong> — ${esc(p.hi)}</p>`).join('')}
      <p class="muted small">Limited phrase helper only, not full translation.</p></div>
      <h3>Daily-Life Guides</h3><div class="grid">${guides.filter(g=>g.category==='daily').map(g=>guideCard(g)).join('')}</div>`,
    documents:()=>`<div class="toolbar"><input id="tmplSearch" type="search" aria-label="Search templates and checklists" placeholder="Search templates and checklists..."></div>
      <div class="grid" id="tmplGrid">${templateCards()}</div>`
  };
  const show=(id)=>{
    $$('#centreTabs [data-centre]').forEach(b=>{b.classList.toggle('active',b.dataset.centre===id);b.setAttribute('aria-selected',b.dataset.centre===id?'true':'false');});
    $('#centreBody').innerHTML=bodies[id]();
    bindGuideButtons($('#centreBody'));
    if(id==='finance')renderCalculatorSet($('#financeCalcs'),FINANCE_CALCS);
    if(id==='cyber')renderScamChecker($('#cyberTool'));
    if(id==='daily')renderGenerator($('#generatorBox'));
    if(id==='education'){
      const draw=()=>{
        const q=$('#eduSearch').value.toLowerCase(),lv=$('#eduLevel').value;
        const list=centres.education.filter(x=>(!q||(x.title+' '+x.desc).toLowerCase().includes(q))&&(!lv||x.level===lv));
        $('#eduGrid').innerHTML=list.length?list.map(x=>`<article class="card"><span class="badge">${esc(x.level)}</span><h3>${esc(x.title)}</h3><p>${esc(x.desc)}</p>
        <ul>${x.topics.map(tp=>'<li>'+esc(tp)+'</li>').join('')}</ul><p><strong>Project idea:</strong> ${esc(x.project)}</p>
        <div class="row"><button class="btn ghost small-btn" data-ask-ai="${esc(x.title)}">Ask AI</button>
        <a class="btn ghost small-btn" href="/api/templates/study-notes/download">Study Notes</a></div></article>`).join('')
        :'<p class="muted">'+esc(t('noResults'))+'</p>';
        $$('#eduGrid [data-ask-ai]').forEach(b=>b.onclick=()=>{sessionStorage.setItem('dhsk-ai-q','Explain '+b.dataset.askAi+' in simple words with an example.');nav('ai');});
      };
      $('#eduSearch').addEventListener('input',draw);$('#eduLevel').addEventListener('change',draw);draw();
    }
    if(id==='documents'){
      $('#tmplSearch').addEventListener('input',debounce((e)=>{
        const q=e.target.value.toLowerCase();
        const shown=templates.filter(x=>(x.name+' '+x.desc).toLowerCase().includes(q));
        $('#tmplGrid').innerHTML=shown.length?shown.map(x=>`<article class="card"><h3>${esc(x.name)}</h3><p>${esc(x.desc)}</p>
  <div class="row"><button class="btn ghost small-btn" data-preview-template="${esc(x.id)}">Preview</button>
  <a class="btn primary small-btn" href="/api/templates/${encodeURIComponent(x.id)}/download">Download</a></div></article>`).join('')
          :'<p class="muted">'+esc(t('noResults'))+'</p>';},300));
    }
  };
  $$('#centreTabs [data-centre]').forEach(b=>b.onclick=()=>show(b.dataset.centre));
  show(['gov','finance','cyber','education','health','daily','documents'].includes(startTab)?startTab:'gov');
}
const FINANCE_CALCS=[
 ['emi','🏦 Loan EMI',[['principal','Loan amount (₹)',100000],['annualRate','Annual interest rate (%)',12],['months','Months',24]]],
 ['simple-interest','Simple Interest',[['principal','Principal (₹)',10000],['annualRate','Annual rate (%)',8],['years','Years',2]]],
 ['compound-interest','Compound Interest',[['principal','Principal (₹)',10000],['annualRate','Annual rate (%)',8],['years','Years',5],['compoundsPerYear','Compounds per year (1/2/4/12)',1]]],
 ['savings','Savings / RD Calculator',[['monthly','Monthly saving (₹)',2000],['annualRate','Expected annual return (%)',8],['years','Years',5]]],
 ['budget','50-30-20 Budget',[['income','Monthly income (₹)',20000]]],
 ['monthly-budget','Monthly Budget Planner',[['income','Monthly income (₹)',30000],['rent','Rent',6000],['food','Food',6000],['travel','Travel',2000],['bills','Bills',2000],['education','Education',3000],['other','Other',2000]]],
 ['loan-comparison','Loan Comparison',[['principal','Loan amount (₹)',200000],['rateA','Rate A (%)',10],['rateB','Rate B (%)',12],['months','Months',36]]],
 ['debt-repayment','Debt Repayment Planner',[['balance','Debt balance (₹)',50000],['annualRate','Annual rate (%)',18],['monthlyPayment','Monthly payment (₹)',3000]]],
 ['fd','Fixed Deposit (FD)',[['principal','Deposit (₹)',100000],['annualRate','Annual rate (%)',7],['years','Years',3]]],
 ['inflation','Inflation Calculator',[['amount','Amount today (₹)',10000],['inflationRate','Inflation rate (%)',6],['years','Years',10]]],
 ['goal-savings','Goal-Based Savings',[['goal','Goal amount (₹)',500000],['annualRate','Expected annual return (%)',8],['years','Years',5]]]
];
function renderCalculatorSet(box,defs){
  box.innerHTML='<div class="grid two">'+defs.map(([name,title,fields])=>`
  <div class="card"><h3>${esc(title)}</h3>
  ${fields.map(([k,label,val])=>`<label>${esc(label)}<input type="number" step="any" id="calc-${name}-${k}" value="${val}"></label>`).join('')}
  <button class="btn primary" data-calc="${name}">Calculate</button>
  <div class="result" id="calc-result-${name}" hidden></div></div>`).join('')+'</div>';
  box.querySelectorAll('[data-calc]').forEach(btn=>btn.onclick=async()=>{
    const name=btn.dataset.calc,def=defs.find(d=>d[0]===name),body={};
    def[2].forEach(([k])=>body[k]=Number(document.getElementById('calc-'+name+'-'+k).value));
    const out=document.getElementById('calc-result-'+name);out.hidden=false;out.textContent=t('loading');
    try{const d=await post('/api/tools/calc/'+name,body);
      out.textContent=Object.entries(d.result).filter(([k])=>k!=='note').map(([k,v])=>k+': '+(typeof v==='object'?JSON.stringify(v):Number(v).toLocaleString('en-IN'))).join('\n')+
      '\n'+(d.result.note||'')+'\n'+d.disclaimer;
    }catch(e){out.textContent=e.message;}
  });
}
function renderScamChecker(box){
  box.innerHTML=`<div class="card"><h3>🕵️ Scam Checker</h3>
  <p class="muted">Paste a suspicious SMS, WhatsApp or email. Checked on this server against 30 red-flag patterns. Your message is not saved. Result is an assessment, not a guarantee of safety.</p>
  <div class="warn">⚠️ Never enter passwords, OTPs, PINs, CVV or full payment details here — remove them from the message before pasting.</div>
  <textarea id="scamText" rows="6" aria-label="Paste the suspicious message here" placeholder="Paste the message here..."></textarea>
  <button id="scamBtn" class="btn primary" type="button">Check Message</button><div id="scamResult"></div></div>`;
  $('#scamBtn').onclick=async()=>{
    try{const d=await post('/api/tools/scam-check',{message:$('#scamText').value});
      $('#scamResult').innerHTML=`<div class="result"><strong>${esc(d.verdict)}</strong> (red flags: ${d.score})<ul>${d.reasons.map(r=>'<li>'+esc(r)+'</li>').join('')}</ul><p>${esc(d.advice)}</p>
      <p>Report fraud: <a href="tel:1930">1930</a> • <a target="_blank" rel="noopener" href="https://cybercrime.gov.in">cybercrime.gov.in</a></p></div>`;
    }catch(e){toast(e.message);}};
}
function renderGenerator(box){
  box.innerHTML=`<div class="card">
  <label>Type<select id="genKind"><option value="complaint">Complaint letter</option><option value="leave">Leave application</option>
  <option value="general">General application</option><option value="email">Email draft</option></select></label>
  <label>Your name<input id="genName" value="${me?esc(me.name):''}"></label>
  <label>To (authority/company/person)<input id="genTo"></label>
  <label>Subject<input id="genSubject"></label>
  <label>Details<textarea id="genDetail" rows="5" placeholder="Write facts, dates and what you request. Do not write OTP or passwords."></textarea></label>
  <button class="btn primary" id="genBtn">Generate</button>
  <label>Generated text (edit before downloading)<textarea id="genOut" rows="10"></textarea></label>
  <div class="row"><button class="btn green" id="genDownload">Download .txt</button><button class="btn ghost" id="genCopy">Copy</button></div></div>`;
  $('#genBtn').onclick=async()=>{try{const d=await post('/api/tools/generate-letter',{kind:$('#genKind').value,name:$('#genName').value,to:$('#genTo').value,subject:$('#genSubject').value,detail:$('#genDetail').value});
    $('#genOut').value=d.text;toast(d.note);}catch(e){toast(e.message);}};
  $('#genDownload').onclick=()=>{
    const blob=new Blob([$('#genOut').value],{type:'text/plain'});const a=document.createElement('a');
    a.href=URL.createObjectURL(blob);a.download='letter.txt';a.click();URL.revokeObjectURL(a.href);};
  $('#genCopy').onclick=async()=>{try{await navigator.clipboard.writeText($('#genOut').value);toast('Copied.');}catch(_){toast('Copy failed.');}};
}
async function renderTools(){
  $('#main').innerHTML=`<h1>${esc(t('tools'))}</h1><div id="toolScam"></div>
  <h2 class="section-title">💰 Financial Calculators</h2><div id="toolCalcs"></div>
  <h2 class="section-title">✉️ Letter & Application Generator</h2><div id="toolGen"></div>`;
  renderScamChecker($('#toolScam'));renderCalculatorSet($('#toolCalcs'),FINANCE_CALCS);renderGenerator($('#toolGen'));
}
// ---- AI / quiz / community ----
let aiConversationId=null,aiMessages=[];
async function renderAI(){
  const suggested=lang==='hi'
    ?['UPI fraud हो जाए तो क्या करूँ?','PAN card कैसे बनवाऊँ?','Python कैसे सीखूँ?','EMI कैसे calculate होता है?','Fake job कैसे पहचानूँ?']
    :['What should I do after UPI fraud?','How do I apply for a PAN card?','How can I learn Python?','How is loan EMI calculated?','How do I identify a fake job offer?'];
  $('#main').innerHTML=`<h1>🤖 ${esc(t('ai'))}</h1>
  <p class="muted">${lang==='hi'?'हिंदी या English में सवाल पूछें।':'Ask in Hindi or English.'}
  ${me?'Your conversation history is saved in your account.':'Guest conversations are not saved. Log in to keep history.'}
  General educational information only — not medical, legal or financial advice. Never share OTP, PIN or passwords.</p>
  <div class="chips">${suggested.map(s=>`<button class="chip" data-suggest="${esc(s)}">${esc(s)}</button>`).join('')}</div>
  <div class="card"><div class="chat" id="aiChat">${aiMessages.length?aiMessages.map((m,i)=>aiMsgHtml(m,i)).join(''):'<p class="muted">👋 '+(lang==='hi'?'नमस्ते! मैं आपकी कैसे मदद करूँ?':'Hello! How can I help you today?')+'</p>'}</div>
  <div id="aiLoading" class="muted" hidden>⏳ ${lang==='hi'?'जवाब तैयार हो रहा है...':'Thinking...'}</div>
  <label>Your question<textarea id="aiInput" rows="3" placeholder="${lang==='hi'?'अपना सवाल लिखें...':'Write your question...'}"></textarea></label>
  <div class="row"><button class="btn primary" id="aiSend">Send</button>
  <button class="btn ghost" id="aiVoice">🎤 Voice Input</button>
  <button class="btn ghost" id="aiClear">Clear Conversation</button></div>
  <p id="aiVoiceNote" class="muted small"></p></div>
  ${me?'<h2 class="section-title">Conversation History</h2><div id="aiHistory"></div>':''}`;
  bindAiButtons();
  $$('#main [data-suggest]').forEach(b=>b.onclick=()=>{$('#aiInput').value=b.dataset.suggest;sendAI();});
  $('#aiSend').onclick=sendAI;
  $('#aiInput').addEventListener('keydown',e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey))sendAI();});
  $('#aiClear').onclick=async()=>{
    if(me&&aiConversationId){try{await del('/api/ai/conversations/'+aiConversationId);}catch(_){}}
    aiConversationId=null;aiMessages=[];renderAI();toast('Conversation cleared.');};
  $('#aiVoice').onclick=()=>{
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR){$('#aiVoiceNote').textContent='Voice input is not supported in this browser. Please type your question.';return;}
    const rec=new SR();rec.lang=lang==='hi'?'hi-IN':'en-IN';
    rec.onresult=(e)=>{$('#aiInput').value=e.results[0][0].transcript;};
    rec.onerror=()=>{$('#aiVoiceNote').textContent='Voice input failed. Please type your question.';};
    rec.start();$('#aiVoiceNote').textContent='Listening... speak now.';};
  if(me){
    const d=await get('/api/ai/conversations');
    $('#aiHistory').innerHTML=d.conversations.length?d.conversations.map(c=>`<div class="list-item"><strong>${esc(c.title||'Conversation')}</strong>
    <span class="muted small">${esc(String(c.updated_at).slice(0,10))}</span>
    <div class="row"><button class="btn ghost small-btn" data-open-conv="${c.id}">Open</button>
    <button class="btn ghost small-btn" data-del-conv="${c.id}">Delete</button></div></div>`).join('')
    :'<p class="muted">No saved conversations yet.</p>';
    $$('#aiHistory [data-open-conv]').forEach(b=>b.onclick=async()=>{
      const dd=await get('/api/ai/conversations/'+b.dataset.openConv);
      aiConversationId=dd.conversation.id;
      aiMessages=dd.messages.map(m=>({role:m.role,content:m.content,messageId:m.id,mode:m.mode}));
      renderAI();});
    $$('#aiHistory [data-del-conv]').forEach(b=>b.onclick=async()=>{
      await del('/api/ai/conversations/'+b.dataset.delConv);toast('Conversation deleted.');renderAI();});
  }
  const pre=sessionStorage.getItem('dhsk-ai-q');
  if(pre){sessionStorage.removeItem('dhsk-ai-q');$('#aiInput').value=pre;sendAI();}
}
function aiModeBadge(mode){
  if(mode==='ai')return `<span class="badge">🤖 Live AI model</span>`;
  if(mode==='guide-based')return `<span class="badge">📖 Guide-based answer</span>`;
  return '';
}
function aiMsgHtml(m,idx){
  if(m.role==='user')return `<div class="msg user">${esc(m.content)}</div>`;
  return `<div class="msg assistant">${aiModeBadge(m.mode)}${m.mode==='ai'?'<p class="muted small">Answered by the live AI model — verify important details from official sources.</p>':''}${esc(m.content)}
  ${m.related&&m.related.length?'<div class="row">'+m.related.map(g=>`<button class="btn ghost small-btn" data-guide="${esc(g.id)}">📖 ${esc(g.title)}</button>`).join('')+'</div>':''}
  <div class="row"><button class="btn ghost small-btn" data-ai-copy>Copy Answer</button>
  <button class="btn ghost small-btn" data-ai-speak data-ai-idx="${idx==null?'':idx}">🔊 Listen</button>
  <button class="btn ghost small-btn" data-ai-helpful="1" data-mid="${m.messageId||''}">👍 Helpful</button>
  <button class="btn ghost small-btn" data-ai-helpful="0" data-mid="${m.messageId||''}">👎 Not Helpful</button>
  ${me&&m.messageId?`<button class="btn ghost small-btn" data-ai-report="${m.messageId}">Report Answer</button>`:''}</div></div>`;
}
// F-02: AI "Listen" uses the same Guide Suniye safeguards as guides —
// voice check first, speak the answer text only (never button labels),
// stop via the shared stop control, and state the 1200-char truncation.
function aiSpeakAnswer(btn){
  const idx=Number(btn.dataset.aiIdx);
  const msg=aiMessages[idx];
  if(!msg||!msg.content)return toast('Nothing to read aloud.');
  if(speechState.status==='speaking'&&speechState.guideId==='ai-answer'){
    stopGuideSpeech();toast('Stopped.');return;
  }
  if(!speechSupported()){toast(t('listenUnsupported'));return;}
  let text=String(msg.content);
  const truncated=text.length>1200;
  if(truncated)text=text.slice(0,1200);
  if(truncated)toast('Reading the first 1,200 characters of this answer.');
  // Reuse the guide speech pipeline with an answer-only pseudo-guide.
  startGuideSpeech({id:'ai-answer',title:'AI answer',summary:text,steps:[],dont:'',report:''});
}
function bindAiButtons(){
  bindGuideButtons($('#aiChat'));
  $$('#aiChat [data-ai-copy]').forEach(b=>b.onclick=async()=>{
    const text=b.closest('.msg').innerText;
    try{await navigator.clipboard.writeText(text);toast('Answer copied.');}catch(_){toast('Copy failed.');}});
  $$('#aiChat [data-ai-speak]').forEach(b=>b.onclick=()=>aiSpeakAnswer(b));
  $$('#aiChat [data-ai-helpful]').forEach(b=>b.onclick=async()=>{
    try{await post('/api/ai/feedback',{messageId:Number(b.dataset.mid)||null,helpful:b.dataset.aiHelpful==='1'});
      toast('Thanks for your feedback.');}catch(e){toast(e.message);}});
  $$('#aiChat [data-ai-report]').forEach(b=>b.onclick=async()=>{
    const reason=prompt('Why is this answer wrong or unsafe?');if(!reason)return;
    try{await post('/api/ai/report-answer',{messageId:Number(b.dataset.aiReport),reason});
      toast('Reported. Administrator will review.');}catch(e){toast(e.message);}});
}
async function sendAI(){
  const input=$('#aiInput');if(!input)return;
  const message=input.value.trim();if(!message)return;
  aiMessages.push({role:'user',content:message});input.value='';
  const chat=$('#aiChat');if(!chat)return;
  chat.innerHTML=aiMessages.map((m,i)=>aiMsgHtml(m,i)).join('');bindAiButtons();
  const loading=$('#aiLoading');if(loading)loading.hidden=false;
  const sendBtn=$('#aiSend');if(sendBtn)sendBtn.disabled=true;
  try{
    const d=await post('/api/ai/chat',{message,conversationId:aiConversationId,language:lang});
    aiConversationId=d.conversationId;
    aiMessages.push({role:'assistant',content:d.answer,messageId:d.messageId,related:d.relatedGuides,mode:d.mode});
    const chat2=$('#aiChat');if(!chat2)return;
    chat2.innerHTML=aiMessages.map((m,i)=>aiMsgHtml(m,i)).join('');bindAiButtons();
    chat2.scrollTop=chat2.scrollHeight;
    if(d.note)toast(d.note);
  }catch(e){toast(e.message);}
  finally{const l=$('#aiLoading');if(l)l.hidden=true;const b=$('#aiSend');if(b)b.disabled=false;}
}
let quizState=null;
async function renderQuiz(){
  const cats=await get('/api/quiz/categories');
  const names=[...new Set(cats.categories.map(c=>c.category))];
  $('#main').innerHTML=`<h1>🧠 ${esc(t('quiz'))}</h1>
  <p class="muted">Practice MCQs with explanations. ${me?'Your scores are saved in your account.':'Log in to save your scores.'}</p>
  <div class="card"><label>Category<select id="quizCat"><option value="">Mixed (all)</option>${names.map(n=>`<option>${esc(n)}</option>`).join('')}</select></label>
  <label>Difficulty<select id="quizDiff"><option value="">All</option><option>easy</option><option>medium</option><option>hard</option></select></label>
  <label><input type="checkbox" id="quizTimer" style="width:auto"> Timer (60 seconds per question)</label>
  <button class="btn primary" id="quizStart">Start Quiz</button></div>
  <div id="quizBody"></div>
  ${me?'<h2 class="section-title">My Quiz History</h2><div id="quizHistory"></div>':''}`;
  if(me){
    const h=await get('/api/quiz/history');
    $('#quizHistory').innerHTML=h.history.length?`<p>Attempts: ${h.progress.attempts} • Best score: ${h.progress.best}</p>`+
      h.history.map(r=>`<div class="list-item"><strong>${esc(r.category)}</strong> — ${r.score}/${r.total} <span class="muted small">${esc(String(r.created_at).slice(0,10))}</span></div>`).join('')
      :'<p class="muted">No quiz attempts yet.</p>';
  }
  $('#quizStart').onclick=async()=>{
    const cat=$('#quizCat').value,diff=$('#quizDiff').value;
    const d=await get('/api/quiz/questions?category='+encodeURIComponent(cat)+'&difficulty='+encodeURIComponent(diff));
    if(!d.questions.length)return toast('No questions in this selection yet.');
    quizState={questions:d.questions,answers:{},category:cat||'mixed',timerOn:$('#quizTimer').checked,seconds:d.questions.length*60,timer:null};
    drawQuiz();
    if(quizState.timerOn){
      quizState.timer=setInterval(()=>{
        quizState.seconds--;
        const el=$('#quizClock');if(el)el.textContent='⏱️ '+Math.floor(quizState.seconds/60)+':'+String(quizState.seconds%60).padStart(2,'0');
        if(quizState.seconds<=0){clearInterval(quizState.timer);submitQuiz();}
      },1000);
    }
  };
}
function drawQuiz(){
  $('#quizBody').innerHTML=`<p id="quizClock" class="badge">${quizState.timerOn?'⏱️ starting...':''}</p>`+
  quizState.questions.map((q,qi)=>`<div class="card" style="margin:.8rem 0"><span class="badge">${esc(q.category)} • ${esc(q.difficulty)}</span>
  <h3>${qi+1}. ${esc(q.question)}</h3>
  ${q.options.map((o,oi)=>`<label style="font-weight:400"><input type="radio" name="q-${q.id}" value="${oi}" style="width:auto"> ${esc(o)}</label>`).join('')}
  <div class="result" id="quiz-exp-${q.id}" hidden></div></div>`).join('')+
  '<button class="btn primary big" id="quizSubmit">Submit Answers</button><div id="quizResult"></div>';
  $('#quizSubmit').onclick=submitQuiz;
}
async function submitQuiz(){
  if(!quizState)return;
  if(quizState.timer)clearInterval(quizState.timer);
  const answers=quizState.questions.map(q=>{
    const sel=document.querySelector('input[name="q-'+q.id+'"]:checked');
    return {id:q.id,choice:sel?Number(sel.value):-1};});
  try{
    const d=await post('/api/quiz/submit',{category:quizState.category,answers});
    d.details.forEach(det=>{
      const box=document.getElementById('quiz-exp-'+det.id);if(!box)return;
      const q=quizState.questions.find(x=>x.id===det.id);
      box.hidden=false;box.textContent=(det.correct?'✅ Correct. ':'❌ Correct answer: '+q.options[det.correctAnswer]+'. ')+(det.explanation||'');});
    const resEl=$('#quizResult');if(!resEl)return;
    resEl.innerHTML=`<div class="result"><strong>Your score: ${d.score}/${d.total}</strong>${d.saved?' Saved to your account.':' Log in to save scores.'}</div>`;
    quizState=null;
  }catch(e){toast(e.message);}
}
async function renderCommunity(){
  const d=await get('/api/community/questions');
  const stories=await get('/api/success-stories').catch(()=>({stories:[]}));
  $('#main').innerHTML=`<h1>👥 ${esc(t('community'))}</h1>
  <p class="muted">Ask questions, help others, and never share personal data, OTP or passwords. Admin/moderator can hide spam.</p>
  <div class="row"><button class="btn ghost" data-nav="feedback">💬 Feedback</button>
  <button class="btn ghost" data-nav="report">🚨 Report / Support Ticket</button></div>
  ${me?`<form id="askForm" class="card"><h2>Ask a Question</h2>
  <label>Title<input id="askTitle" required placeholder="Your question in short"></label>
  <label>Category<select id="askCat">${categories.map(c=>`<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></label>
  <label>Details<textarea id="askBody" rows="4" required placeholder="Describe your problem. No personal data."></textarea></label>
  <button class="btn primary" type="submit">Post Question</button></form>`
  :'<div class="card"><p>Log in to ask and answer questions.</p><button class="btn primary" onclick="location.reload()">Log in</button></div>'}
  <h2 class="section-title">Questions</h2><div id="questionList">
  ${d.questions.length?d.questions.map(q=>`<div class="list-item"><strong>${esc(q.title)}</strong>
    <span class="badge">${esc(q.category||'general')}</span><p>${esc(q.body)}</p>
    <p class="muted small">by ${esc(q.author)} • ${q.answers} answer(s) • ${esc(String(q.createdAt).slice(0,10))}</p>
    <div class="row"><button class="btn ghost small-btn" data-open-q="${q.id}">View / Answer</button>
    <a class="btn ghost small-btn" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(q.title)}">WhatsApp Share</a>
    ${me?`<button class="btn ghost small-btn" data-report-q="${q.id}">Report</button>`:''}</div>
    <div id="answers-${q.id}"></div></div>`).join(''):'<p class="muted">No questions yet. Be the first to ask.</p>'}
  </div>
  <h2 class="section-title">🌟 Success Stories</h2>
  ${stories.stories.length?stories.stories.map(s=>`<div class="list-item"><strong>${esc(s.title)}</strong><p>${esc(s.body)}</p><p class="muted small">— ${esc(s.author)}</p></div>`).join(''):'<p class="muted">No approved stories yet.</p>'}
  ${me?`<form id="storyForm" class="card"><h3>Share Your Success Story</h3>
  <label>Title<input id="storyTitle" required></label>
  <label>Story<textarea id="storyBody" rows="4" required></textarea></label>
  <label style="font-weight:400"><input type="checkbox" id="storyPermission" style="width:auto"> I give explicit permission to publish this story after admin approval.</label>
  <button class="btn green" type="submit">Submit for Approval</button></form>`:''}
  <h2 class="section-title">FAQ</h2>
  ${[['Is this website free?','Yes. Guides, tools, quiz, community and AI guide-based help are free.'],
     ['Is this a government website?','No. We give guidance and link to official websites. Always verify there.'],
     ['Will my email or phone be shown?','No. Other users never see your email or phone.'],
     ['What if I lost money in fraud?','Call your bank and 1930 immediately, then report at cybercrime.gov.in.'],
     ['How do I contact the administrator?','Use Feedback or Report / Support Ticket after logging in.']]
     .map(([q,a])=>`<div class="list-item"><strong>${esc(q)}</strong><p>${esc(a)}</p></div>`).join('')}`;
  const ask=$('#askForm');
  if(ask)ask.onsubmit=async(e)=>{e.preventDefault();
    try{await post('/api/community/questions',{title:$('#askTitle').value,body:$('#askBody').value,category:$('#askCat').value});
      toast('Question posted.');renderCommunity();}catch(err){toast(err.message);}};
  const story=$('#storyForm');
  if(story)story.onsubmit=async(e)=>{e.preventDefault();
    try{const r=await post('/api/success-stories',{title:$('#storyTitle').value,body:$('#storyBody').value,permission:$('#storyPermission').checked});
      toast(r.note);story.reset();}catch(err){toast(err.message);}};
  $$('#main [data-open-q]').forEach(b=>b.onclick=async()=>{
    const box=document.getElementById('answers-'+b.dataset.openQ);
    const dd=await get('/api/community/questions/'+b.dataset.openQ);
    box.innerHTML=dd.answers.map(a=>`<div class="list-item"><strong>${esc(a.author)}</strong>${a.role==='admin'?' <span class="badge">Admin</span>':''}<p>${esc(a.body)}</p></div>`).join('')+
    (me?`<label>Your answer<textarea id="ans-${b.dataset.openQ}" rows="3"></textarea></label>
    <button class="btn primary small-btn" data-send-answer="${b.dataset.openQ}">Post Answer</button>`
    :'<p class="muted">Log in to answer.</p>');
    const send=box.querySelector('[data-send-answer]');
    if(send)send.onclick=async()=>{try{await post('/api/community/questions/'+b.dataset.openQ+'/answers',{body:document.getElementById('ans-'+b.dataset.openQ).value});
      toast('Answer posted.');renderCommunity();}catch(err){toast(err.message);}};
  });
  $$('#main [data-report-q]').forEach(b=>b.onclick=async()=>{
    const reason=prompt('Why is this question incorrect or abusive?');if(!reason)return;
    try{await post('/api/content/report',{targetType:'question',targetId:b.dataset.reportQ,reason});toast('Reported to moderator.');}
    catch(err){toast(err.message);}});
}

// ---- My Action Plan (Mera Action Plan) ----
let currentPlanId=null;
function planCard(pl){
  return `<article class="card"><span class="badge ${pl.status==='completed'?'plan-done-badge':''}">${pl.status==='completed'?(lang==='hi'?'✅ पूरा हुआ':'✅ Completed'):(lang==='hi'?'▶️ चल रहा है':'▶️ Active')}</span>
  <h3>${esc(pl.title)}</h3>
  <div class="progress" role="progressbar" aria-valuenow="${pl.progress}" aria-valuemin="0" aria-valuemax="100"><div style="width:${pl.progress}%"></div></div>
  <p class="muted">${pl.doneSteps}/${pl.totalSteps} ${lang==='hi'?'चरण पूरे':'steps done'} • <strong>${pl.progress}%</strong></p>
  <div class="row"><button class="btn primary small-btn" data-open-plan="${pl.id}">${lang==='hi'?'प्लान खोलें':'Open Plan'}</button>
  <button class="btn ghost small-btn" data-guide="${esc(pl.guideId)}">${lang==='hi'?'गाइड देखें':'View Guide'}</button></div></article>`;
}
function bindPlanButtons(root){
  (root||document).querySelectorAll('[data-open-plan]').forEach(b=>b.onclick=()=>{currentPlanId=Number(b.dataset.openPlan);nav('plans');});
}
async function addToActionPlan(guideId,btn){
  if(!me){
    const msg=lang==='hi'?'एक्शन प्लान बनाने के लिए कृपया पहले लॉग इन करें। आपकी प्रगति आपके खाते में सुरक्षित रहेगी।':'Please log in first to create an action plan. Your progress will be saved safely to your account.';
    toast(msg);
    openModal(`<h2>✅ ${esc(t('actionPlan'))}</h2><p>${esc(msg)}</p>
      <div class="row"><button class="btn primary" onclick="location.reload()">${esc(t('login'))}</button>
      <button class="btn ghost" id="planGuestClose">${lang==='hi'?'बंद करें':'Close'}</button></div>`);
    const c=$('#planGuestClose');if(c)c.onclick=closeModal;
    return;
  }
  if(btn)btn.disabled=true;
  try{
    const d=await post('/api/action-plans',{guideId});
    toast(d.existing?(lang==='hi'?'इस गाइड का आपका एक्शन प्लान पहले से चल रहा है।':'You already have an active plan for this guide.')
                    :(lang==='hi'?'एक्शन प्लान बन गया! चरण पूरे करते हुए टिक करें।':'Action plan created! Tick off each step as you finish it.'));
    currentPlanId=d.plan.id;closeModal();nav('plans');
  }catch(e){toast(e.message);}finally{if(btn)btn.disabled=false;}
}
async function renderActionPlans(){
  const title='✅ '+t('actionPlan')+(lang==='hi'?' (My Action Plan)':' (Mera Action Plan)');
  if(!me){$('#main').innerHTML='<h1>'+esc(title)+'</h1>'+loginGate(lang==='hi'?'आपका एक्शन प्लान':'your action plan');return;}
  if(currentPlanId){await renderPlanDetail(currentPlanId,title);return;}
  const d=await get('/api/action-plans');
  $('#main').innerHTML=`<h1>${esc(title)}</h1>
  <p class="muted">${lang==='hi'?'गाइड को असली काम में बदलें — हर चरण पूरा करके टिक करें, प्रगति आपके खाते में सुरक्षित रहती है। कभी भी रोककर बाद में जारी रखें।':'Turn a guide into real work — tick off each step as you finish it. Progress is saved to your account, so you can pause and resume anytime.'}</p>
  ${d.plans.length?'<div class="grid">'+d.plans.map(planCard).join('')+'</div>'
    :`<div class="card"><h2>${lang==='hi'?'अभी कोई एक्शन प्लान नहीं है':'No action plan yet'}</h2>
      <p>${lang==='hi'?'उदाहरण: PAN card, ऑनलाइन धोखाधड़ी की शिकायत, या refund — कोई गाइड खोलें और “मेरे एक्शन प्लान में जोड़ें” दबाएँ।':'For example: PAN card, online fraud complaint, or a refund. Open any guide and tap “Add to My Action Plan”.'}</p>
      <button class="btn primary" data-nav="guides">${esc(t('guides'))}</button></div>`}`;
  bindGuideButtons($('#main'));bindPlanButtons($('#main'));
}
async function renderPlanDetail(planId,title){
  let pl;
  try{pl=(await get('/api/action-plans/'+planId)).plan;}
  catch(e){currentPlanId=null;$('#main').innerHTML='<h1>'+esc(title)+'</h1><div class="card"><p class="error">'+esc(e.message)+'</p><button class="btn primary" id="planBackErr">'+(lang==='hi'?'वापस':'Back')+'</button></div>';
    $('#planBackErr').onclick=()=>nav('plans');return;}
  $('#main').innerHTML=`<button class="btn ghost small-btn" id="planBack">← ${lang==='hi'?'सभी प्लान':'All Plans'}</button>
  <h1>${esc(pl.title)}</h1>
  <span class="badge ${pl.status==='completed'?'plan-done-badge':''}">${pl.status==='completed'?(lang==='hi'?'✅ पूरा हुआ':'✅ Completed'):(lang==='hi'?'▶️ चल रहा है':'▶️ Active')}</span>
  <div class="progress" role="progressbar" aria-valuenow="${pl.progress}" aria-valuemin="0" aria-valuemax="100"><div style="width:${pl.progress}%"></div></div>
  <p class="muted">${pl.doneSteps}/${pl.totalSteps} ${lang==='hi'?'चरण पूरे':'steps done'} • <strong>${pl.progress}%</strong>
  ${pl.status==='completed'?(lang==='hi'?'— बधाई हो, काम पूरा हुआ! 🎉':'— Well done, work completed! 🎉'):''}</p>
  <div id="planSteps">${pl.steps.map(st=>`<label class="plan-step ${st.done?'done':''}">
    <input type="checkbox" data-step="${st.id}" ${st.done?'checked':''}>
    <span><strong>${st.index+1}.</strong> ${esc(st.text)}</span></label>`).join('')}</div>
  <div class="row">
    <button class="btn ghost small-btn" data-guide="${esc(pl.guideId)}">${lang==='hi'?'पूरी गाइड देखें':'View Full Guide'}</button>
    ${pl.status==='completed'
      ?`<button class="btn green small-btn" id="planReopen">${lang==='hi'?'फिर से खोलें':'Reopen Plan'}</button>`
      :`<button class="btn green small-btn" id="planComplete">${lang==='hi'?'पूरा हुआ मानें':'Mark Completed'}</button>`}
    <button class="btn danger small-btn" id="planDelete">${lang==='hi'?'प्लान हटाएँ':'Delete Plan'}</button>
  </div>
  <p class="muted small">${lang==='hi'?'चरण गाइड से ही लिए गए हैं। टिक करते ही प्रगति सुरक्षित हो जाती है।':'Steps come from the guide itself. Progress saves the moment you tick a step.'}</p>`;
  bindGuideButtons($('#main'));
  $('#planBack').onclick=()=>{currentPlanId=null;nav('plans');};
  $$('#planSteps [data-step]').forEach(cb=>cb.onchange=async()=>{
    cb.disabled=true;
    try{const d=await patch('/api/action-plans/'+planId+'/steps/'+cb.dataset.step,{done:cb.checked});
      toast(d.plan.status==='completed'?(lang==='hi'?'🎉 सभी चरण पूरे — प्लान पूरा हुआ!':'🎉 All steps done — plan completed!')
        :(lang==='hi'?'प्रगति सुरक्षित हुई: ':'Progress saved: ')+d.plan.progress+'%');
      renderPlanDetail(planId,title);
    }catch(e){toast(e.message);cb.checked=!cb.checked;cb.disabled=false;}});
  const comp=$('#planComplete');if(comp)comp.onclick=async()=>{
    try{await post('/api/action-plans/'+planId+'/complete');toast(lang==='hi'?'प्लान पूरा हुआ माना गया।':'Plan marked completed.');renderPlanDetail(planId,title);}catch(e){toast(e.message);}};
  const re=$('#planReopen');if(re)re.onclick=async()=>{
    try{await post('/api/action-plans/'+planId+'/reopen');toast(lang==='hi'?'प्लान फिर से खुला है।':'Plan reopened.');renderPlanDetail(planId,title);}catch(e){toast(e.message);}};
  $('#planDelete').onclick=async()=>{
    if(!confirm(lang==='hi'?'यह एक्शन प्लान और इसकी प्रगति हटाएँ?':'Delete this action plan and its progress?'))return;
    try{await del('/api/action-plans/'+planId);toast(lang==='hi'?'प्लान हटा दिया गया।':'Plan deleted.');currentPlanId=null;nav('plans');}catch(e){toast(e.message);}};
}
// ---- dashboard / feedback / report / legal ----
function loginGate(what){
  return `<div class="card"><p>Please log in to use ${esc(what)}.</p><button class="btn primary" onclick="location.reload()">Log in</button></div>`;
}
async function renderDashboard(){
  if(!me){$('#main').innerHTML='<h1>'+esc(t('dashboard'))+'</h1>'+loginGate('your dashboard');return;}
  const d=await get('/api/dashboard');
  const notifs=await get('/api/notifications');
  const prefs=await get('/api/notifications/prefs');
  const initials=me.name.split(/\s+/).map(x=>x[0]).slice(0,2).join('').toUpperCase();
  $('#main').innerHTML=`<h1>${esc(t('dashboard'))}</h1>
  <div class="grid two">
  <div class="card"><div class="row"><div class="avatar ${esc(me.avatarColor||'blue')}">${esc(initials)}</div>
  <div><h2 style="margin:.2rem 0">${esc(me.name)}</h2><p class="muted">${esc(me.email)}${me.phone?' • '+esc(me.phone):''}<br>Role: ${esc(me.role)} • Joined ${esc(String(me.createdAt).slice(0,10))}</p></div></div>
  <p class="muted small">Profile picture is your initials with a colour you choose — no photo upload, so no photo privacy risk.</p>
  <form id="profileForm"><label>Full name<input id="pfName" value="${esc(me.name)}"></label>
  <label>Phone (private)<input id="pfPhone" value="${esc(me.phone||'')}"></label>
  <label>Bio<textarea id="pfBio" rows="2">${esc(me.bio||'')}</textarea></label>
  <label>Avatar colour<select id="pfColor">${['blue','green','orange','purple','teal'].map(c=>`<option ${me.avatarColor===c?'selected':''}>${c}</option>`).join('')}</select></label>
  <label>Language<select id="pfLang"><option value="en" ${me.language==='en'?'selected':''}>English</option><option value="hi" ${me.language==='hi'?'selected':''}>हिंदी</option></select></label>
  <label style="font-weight:400"><input type="checkbox" id="pfPublic" style="width:auto" ${me.privacyPublicName?'checked':''}> Show my first name in community (privacy setting)</label>
  <button class="btn primary" type="submit">Save Profile</button></form></div>
  <div class="card"><h2>🔔 Notifications (${d.unreadNotifications} unread)</h2>
  <div class="row"><button class="btn ghost small-btn" id="readAllBtn">Mark All Read</button></div>
  <div>${notifs.notifications.length?notifs.notifications.map(n=>`<div class="list-item"><strong>${n.read?'':'🔵 '}${esc(n.title)}</strong>
    <span class="badge">${esc(n.kind)}</span><p>${esc(n.body)}</p>
    ${n.read?'':`<button class="btn ghost small-btn" data-read-notif="${n.id}">Mark Read</button>`}</div>`).join('')
    :'<p class="muted">No notifications yet.</p>'}</div>
  <h3>Notification Preferences</h3>
  <label style="font-weight:400"><input type="checkbox" id="prefAnn" style="width:auto" ${prefs.prefs.announcements?'checked':''}> Announcements</label>
  <label style="font-weight:400"><input type="checkbox" id="prefAlerts" style="width:auto" ${prefs.prefs.alerts?'checked':''}> Cyber / government alerts</label>
  <label style="font-weight:400"><input type="checkbox" id="prefEmail" style="width:auto" ${prefs.prefs.emailOptIn?'checked':''}> Email notifications (only if admin configures an email provider)</label>
  <button class="btn green small-btn" id="prefSave">Save Preferences</button></div>
  </div>
  <div class="row"><button class="btn primary" data-nav="feedback">💬 My Feedback</button>
  <button class="btn orange" data-nav="report">🚨 My Reports / Support</button>
  <button class="btn ghost" data-nav="ai">🤖 AI History</button>
  <button class="btn ghost" data-nav="quiz">🧠 Quiz History</button></div>
  <h2 class="section-title">✅ ${esc(t('actionPlan'))}</h2>
  ${(d.actionPlans&&d.actionPlans.length)?'<div class="grid">'+d.actionPlans.map(planCard).join('')+'</div>'
    :'<p class="muted">'+(lang==='hi'?'अभी कोई एक्शन प्लान नहीं है। किसी गाइड पर “मेरे एक्शन प्लान में जोड़ें” दबाएँ और चरण पूरे करते जाएँ।':'No action plan yet. Open any guide, tap “Add to My Action Plan”, and tick off the real steps as you finish them.')+'</p>'}
  <div class="row"><button class="btn green" data-nav="plans">✅ ${esc(t('actionPlan'))}</button>
  <button class="btn ghost" data-nav="guides">${esc(t('guides'))}</button></div>
  <h2 class="section-title">⭐ Saved Guides</h2>
  ${d.savedGuides.length?'<div class="grid">'+d.savedGuides.map(g=>guideCard(g)).join('')+'</div>':'<p class="muted">No saved guides yet. Save guides to read them here and offline on this device.</p>'}
  <h2 class="section-title">🕘 Recently Viewed</h2>
  ${d.recentlyViewed.length?'<div class="grid">'+d.recentlyViewed.map(g=>guideCard(g)).join('')+'</div>':'<p class="muted">Guides you open will appear here.</p>'}
  <div class="grid two">
  <div class="card"><h3>Search History</h3>${d.searchHistory.length?d.searchHistory.map(s=>`<p>${esc(s.query)} <span class="muted small">${esc(String(s.created_at).slice(0,10))}</span></p>`).join(''):'<p class="muted">No searches yet.</p>'}
  <button class="btn ghost small-btn" id="clearSearchBtn">Clear Search History</button></div>
  <div class="card"><h3>Recent Calculators</h3>${d.recentCalculators.length?d.recentCalculators.map(c=>`<p>${esc(c.calculator)}</p>`).join(''):'<p class="muted">No calculator use yet.</p>'}
  <h3>Downloaded Resources</h3>${d.downloads.length?d.downloads.map(x=>`<p>${esc(x.resource_id)}</p>`).join(''):'<p class="muted">No downloads yet.</p>'}</div>
  <div class="card"><h3>AI Conversations</h3>${d.aiConversations.length?d.aiConversations.map(c=>`<p>${esc(c.title||'Conversation')}</p>`).join(''):'<p class="muted">No AI conversations yet.</p>'}
  <button class="btn ghost small-btn" data-nav="ai">Open AI Assistant</button></div>
  <div class="card"><h3>Activity History</h3>${d.activity.length?d.activity.map(a=>`<p>${esc(a.action)}${a.detail?' — '+esc(a.detail):''} <span class="muted small">${esc(String(a.created_at).slice(0,10))}</span></p>`).join(''):'<p class="muted">No activity yet.</p>'}</div>
  </div>
  <div class="grid two">
  <form id="passwordForm" class="card"><h2>Change Password</h2>
  <label>Current password<input id="curPw" type="password" autocomplete="current-password"></label>
  <label>New password<input id="newPw" type="password" autocomplete="new-password" placeholder="At least 8 characters, letter + number"></label>
  <p id="pwError" class="error" hidden></p><button class="btn primary" type="submit">Change Password</button></form>
  <div class="card"><h2>Delete My Account</h2><p class="muted">This permanently deletes your account, feedback, reports, saved guides, AI history and community posts. This cannot be undone.</p>
  <button class="btn danger" id="deleteAccountBtn" type="button">Delete My Account</button></div>
  </div>`;
  bindGuideButtons($('#main'));bindPlanButtons($('#main'));
  $('#profileForm').onsubmit=async(e)=>{e.preventDefault();
    try{await patch('/api/me/profile',{name:$('#pfName').value,phone:$('#pfPhone').value,bio:$('#pfBio').value,
      avatarColor:$('#pfColor').value,language:$('#pfLang').value,privacyPublicName:$('#pfPublic').checked});
      me.name=$('#pfName').value;me.phone=$('#pfPhone').value;me.bio=$('#pfBio').value;me.avatarColor=$('#pfColor').value;
      lang=$('#pfLang').value;localStorage.setItem('dhsk-lang',lang);applyI18n();
      toast('Profile saved.');renderDashboard();}catch(err){toast(err.message);}};
  $('#readAllBtn').onclick=async()=>{await post('/api/notifications/read-all');await refreshNotifCount();renderDashboard();};
  $$('#main [data-read-notif]').forEach(b=>b.onclick=async()=>{await post('/api/notifications/'+b.dataset.readNotif+'/read');await refreshNotifCount();renderDashboard();});
  $('#prefSave').onclick=async()=>{try{const r=await patch('/api/notifications/prefs',{announcements:$('#prefAnn').checked,alerts:$('#prefAlerts').checked,emailOptIn:$('#prefEmail').checked});
    toast(r.note||'Preferences saved.');}catch(e){toast(e.message);}};
  $('#clearSearchBtn').onclick=async()=>{await del('/api/search/history');toast('Search history cleared.');renderDashboard();};
  $('#passwordForm').onsubmit=async(e)=>{e.preventDefault();
    try{await post('/api/me/change-password',{currentPassword:$('#curPw').value,newPassword:$('#newPw').value});
      toast('Password changed.');e.target.reset();}
    catch(err){$('#pwError').textContent=err.message;$('#pwError').hidden=false;}};
  $('#deleteAccountBtn').onclick=async()=>{
    if(!confirm('Permanently delete your account and all your data?'))return;
    try{await del('/api/me');toast('Account deleted.');setTimeout(()=>location.reload(),800);}catch(e){toast(e.message);}};
  await refreshNotifCount();
}
let editingFeedback=null,editingReport=null;
async function renderFeedback(){
  if(!me){$('#main').innerHTML='<h1>Feedback</h1>'+loginGate('feedback');return;}
  const d=await get('/api/feedback/mine');
  $('#main').innerHTML=`<h1>💬 Your Feedback</h1><p class="muted">Private — only you and the administrator can see it.</p>
  <div class="grid two"><form id="feedbackForm" class="card"><h2>${editingFeedback?'Edit Feedback':'Send Feedback'}</h2>
  <label>Category<select id="fbCategory"><option>General</option><option>Website Problem</option><option>Guide Request</option><option>Guide Correction</option><option>Appreciation</option></select></label>
  <label>Rating (1 to 5)<select id="fbRating"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select></label>
  <label>Message<textarea id="fbMessage" rows="5" required placeholder="Write your feedback..."></textarea></label>
  <button class="btn primary" type="submit">${editingFeedback?'Save Changes':'Submit Feedback'}</button>
  ${editingFeedback?'<button class="btn ghost" type="button" id="fbCancel">Cancel Edit</button>':''}</form>
  <div class="card"><h2>My Feedback</h2>
  ${d.feedback.length?d.feedback.map(f=>`<div class="list-item"><span class="badge">${esc(f.category)}</span> ⭐${f.rating} <span class="badge">${esc(f.status)}</span>
  <p>${esc(f.message)}</p>${f.status==='new'?`<div class="row"><button class="btn ghost small-btn" data-edit-fb="${f.id}">Edit</button>
  <button class="btn ghost small-btn" data-del-fb="${f.id}">Delete</button></div>`:''}</div>`).join(''):'<p class="muted">No feedback yet.</p>'}
  </div></div>`;
  if(editingFeedback){const f=d.feedback.find(x=>x.id===editingFeedback);
    if(f){$('#fbCategory').value=f.category;$('#fbRating').value=String(f.rating);$('#fbMessage').value=f.message;}}
  $('#feedbackForm').onsubmit=async(e)=>{e.preventDefault();
    const body={category:$('#fbCategory').value,rating:Number($('#fbRating').value),message:$('#fbMessage').value};
    try{if(editingFeedback){await patch('/api/feedback/'+editingFeedback,body);editingFeedback=null;toast('Feedback updated.');}
      else{await post('/api/feedback',body);toast('Feedback sent to administrator.');}
      renderFeedback();}catch(err){toast(err.message);}};
  const cancel=$('#fbCancel');if(cancel)cancel.onclick=()=>{editingFeedback=null;renderFeedback();};
  $$('#main [data-edit-fb]').forEach(b=>b.onclick=()=>{editingFeedback=Number(b.dataset.editFb);renderFeedback();});
  $$('#main [data-del-fb]').forEach(b=>b.onclick=async()=>{if(confirm('Delete this feedback?')){await del('/api/feedback/'+b.dataset.delFb);renderFeedback();}});
}
async function renderReport(){
  if(!me){$('#main').innerHTML='<h1>Report an Issue</h1>'+loginGate('reports');return;}
  const d=await get('/api/reports/mine');
  $('#main').innerHTML=`<h1>🚨 Report an Issue / Support Ticket</h1>
  <p class="muted">Private — only you and the administrator can see it. Do not write OTP or passwords.</p>
  <div class="grid two"><form id="reportForm" class="card"><h2>${editingReport?'Edit Report':'New Report'}</h2>
  <label>Type<select id="rpType"><option>Fraud / Scam</option><option>Fake User</option><option>Wrong Guide</option><option>Website Problem</option><option>Support</option><option>Other</option></select></label>
  <label>Title<input id="rpTitle" required></label>
  <label>Related user or guide (optional)<input id="rpRelated"></label>
  <label>Description<textarea id="rpDesc" rows="6" required placeholder="What happened?"></textarea></label>
  <button class="btn primary" type="submit">${editingReport?'Save Changes':'Submit Report to Admin'}</button>
  ${editingReport?'<button class="btn ghost" type="button" id="rpCancel">Cancel Edit</button>':''}</form>
  <div class="card"><h2>My Reports</h2>
  ${d.reports.length?d.reports.map(r=>`<div class="list-item"><span class="badge">${esc(r.type)}</span> <span class="badge">${esc(r.status)}</span>
  <strong>${esc(r.title)}</strong><p>${esc(r.description)}</p>
  ${r.adminReply?'<div class="result">Admin reply: '+esc(r.adminReply)+'</div>':''}
  ${r.status==='open'?`<div class="row"><button class="btn ghost small-btn" data-edit-rp="${r.id}">Edit</button>
  <button class="btn ghost small-btn" data-del-rp="${r.id}">Delete</button></div>`:''}</div>`).join(''):'<p class="muted">No reports yet.</p>'}
  </div></div>`;
  if(editingReport){const r=d.reports.find(x=>x.id===editingReport);
    if(r){$('#rpType').value=r.type;$('#rpTitle').value=r.title;$('#rpRelated').value=r.related||'';$('#rpDesc').value=r.description;}}
  $('#reportForm').onsubmit=async(e)=>{e.preventDefault();
    const body={type:$('#rpType').value,title:$('#rpTitle').value,related:$('#rpRelated').value,description:$('#rpDesc').value};
    try{if(editingReport){await patch('/api/reports/'+editingReport,body);editingReport=null;toast('Report updated.');}
      else{await post('/api/reports',body);toast('Report sent to administrator.');}
      renderReport();}catch(err){toast(err.message);}};
  const cancel=$('#rpCancel');if(cancel)cancel.onclick=()=>{editingReport=null;renderReport();};
  $$('#main [data-edit-rp]').forEach(b=>b.onclick=()=>{editingReport=Number(b.dataset.editRp);renderReport();});
  $$('#main [data-del-rp]').forEach(b=>b.onclick=async()=>{if(confirm('Delete this report?')){await del('/api/reports/'+b.dataset.delRp);renderReport();}});
}
async function renderPrivacy(){
  $('#main').innerHTML=`<h1>Privacy Policy</h1><div class="card">
  <p>We collect only what is needed: name, email, optional phone, and content you submit (feedback, reports, questions, AI questions when logged in).</p>
  <ul><li>Your email and phone are never shown publicly or to other regular users. Even the admin user list masks them.</li>
  <li>Feedback and reports are private between you and the administrator.</li>
  <li>Passwords are hashed, never stored or shown in plain text.</li>
  <li>We never ask for OTP, PIN, bank passwords or Aadhaar numbers on this site.</li>
  <li>Saved guides for guests stay on your device. Logged-in saved guides, history and AI conversations belong to your account only.</li>
  <li>Email notifications are sent only if an email provider is configured and you opt in.</li>
  <li>You can delete your account from My Dashboard; this deletes your account data and posts.</li></ul>
  <p>Questions: use Feedback after logging in.</p></div>`;
}
async function renderTerms(){
  $('#main').innerHTML=`<h1>Terms of Use</h1><div class="card">
  <ul><li>Content is general educational guidance, not medical, legal or financial advice.</li>
  <li>This site is not affiliated with any government department. Verify government information on official websites.</li>
  <li>Do not post spam, abuse, false information, or anyone's private data. Admin/moderator may hide content and block or remove fake accounts.</li>
  <li>AI answers can be wrong. Verify important information from official or professional sources.</li>
  <li>Calculators give estimates with stated assumptions, not guaranteed returns.</li>
  <li>In an emergency call 112. For online money fraud call 1930.</li></ul></div>`;
}
// ---- admin ----
let adminTab='users';
async function renderAdmin(){
  if(!me||!['admin','moderator'].includes(me.role)){$('#main').innerHTML='<h1>Admin</h1>'+loginGate('admin dashboard');return;}
  const isAdmin=me.role==='admin';
  $('#main').innerHTML=`<h1>${isAdmin?'Administrator':'Moderator'} Dashboard</h1>
  <div id="adminStats" class="grid stats"></div>
  <div class="tabs" id="adminTabs" role="tablist" aria-label="Admin sections">
  ${(isAdmin?[['users','Users'],['feedback','Feedback'],['reports','Reports'],['content','Content'],['announce','Announcements'],['quiz','Quiz'],['moderation','Moderation'],['analytics','Analytics'],['ai','AI'],['security','Security'],['audit','Audit Log']]
    :[['moderation','Moderation']]).map(([id,label])=>`<button class="tab ${adminTab===id?'active':''}" data-admin-tab="${id}" type="button" role="tab" aria-selected="${adminTab===id}">${label}</button>`).join('')}
  </div><div id="adminBody"><p class="muted">${esc(t('loading'))}</p></div>`;
  $$('#adminTabs [data-admin-tab]').forEach(b=>b.onclick=()=>{adminTab=b.dataset.adminTab;renderAdmin();});
  if(isAdmin){
    try{const s=(await get('/api/admin/stats')).stats;
      $('#adminStats').innerHTML=Object.entries(s).map(([k,v])=>`<div class="card stat"><b>${esc(v)}</b><p>${esc(k)}</p></div>`).join('');
    }catch(_){}
  }
  const body=$('#adminBody');
  if(adminTab==='users'&&isAdmin){
    body.innerHTML=`<div class="toolbar"><input id="userSearch" type="search" aria-label="Search users by name or email" placeholder="Search users by name or email...">
    <button class="btn ghost" id="userSearchBtn">Search</button></div>
    <p class="muted small">Email and phone are masked. Block or remove fake/fraudulent users, change roles, or generate a password reset code after verifying identity.</p>
    <div id="adminUsers"></div>`;
    const draw=async()=>{
      const d=await get('/api/admin/users?search='+encodeURIComponent($('#userSearch').value||''));
      $('#adminUsers').innerHTML=d.users.map(u=>`<div class="list-item"><strong>${esc(u.name)}</strong>
      <span class="badge">${esc(u.role)}</span> <span class="badge">${esc(u.status)}</span>
      <p class="muted">${esc(u.emailMasked)}${u.phoneMasked?' • '+esc(u.phoneMasked):''} • Feedback ${u.feedbackCount} • Reports ${u.reportCount} • Joined ${esc(String(u.createdAt).slice(0,10))}</p>
      <div class="row">
      ${u.role!=='admin'?`<button class="btn ghost small-btn" data-block="${u.id}" data-blocked="${u.status==='blocked'?'0':'1'}">${u.status==='blocked'?'Unblock':'Block'}</button>
      <button class="btn danger small-btn" data-remove="${u.id}">Remove Fake User</button>`:''}
      <select data-role="${u.id}" style="width:auto">${['user','moderator','admin'].map(r=>`<option ${u.role===r?'selected':''}>${r}</option>`).join('')}</select>
      <button class="btn ghost small-btn" data-set-role="${u.id}">Set Role</button>
      <button class="btn ghost small-btn" data-reset-code="${u.id}">Reset Code</button></div></div>`).join('')||'<p class="muted">No users found.</p>';
      $$('#adminUsers [data-block]').forEach(b=>b.onclick=async()=>{await post('/api/admin/users/'+b.dataset.block+'/block',{blocked:b.dataset.blocked==='1'});toast('User updated.');draw();});
      $$('#adminUsers [data-remove]').forEach(b=>b.onclick=async()=>{if(confirm('Remove this user permanently?')){await del('/api/admin/users/'+b.dataset.remove);toast('User removed.');draw();}});
      $$('#adminUsers [data-set-role]').forEach(b=>b.onclick=async()=>{
        const sel=document.querySelector('[data-role="'+b.dataset.setRole+'"]');
        try{await patch('/api/admin/users/'+b.dataset.setRole+'/role',{role:sel.value});toast('Role updated.');draw();}catch(e){toast(e.message);}});
      $$('#adminUsers [data-reset-code]').forEach(b=>b.onclick=async()=>{
        if(!confirm('Generate a one-time reset code? Share it only after verifying identity.'))return;
        try{const r=await post('/api/admin/users/'+b.dataset.resetCode+'/reset-code');alert('Reset code (valid 60 minutes): '+r.code+'\n'+r.note);}catch(e){toast(e.message);}});
    };
    $('#userSearchBtn').onclick=draw;await draw();
  }
  else if(adminTab==='feedback'&&isAdmin){
    const d=await get('/api/admin/feedback');
    body.innerHTML=d.feedback.length?d.feedback.map(f=>`<div class="list-item"><span class="badge">${esc(f.category)}</span> ⭐${f.rating}
    <span class="badge">${esc(f.status)}</span> <strong>${esc(f.userFirstName)}</strong><p>${esc(f.message)}</p>
    <div class="row"><button class="btn ghost small-btn" data-fb-status="${f.id}">${f.status==='new'?'Mark Reviewed':'Mark New'}</button>
    <button class="btn ghost small-btn" data-fb-del="${f.id}">Delete</button></div></div>`).join(''):'<p class="muted">No feedback yet.</p>';
    $$('#adminBody [data-fb-status]').forEach(b=>b.onclick=async()=>{
      const f=d.feedback.find(x=>x.id===Number(b.dataset.fbStatus));
      await patch('/api/admin/feedback/'+b.dataset.fbStatus,{status:f.status==='new'?'reviewed':'new'});renderAdmin();});
    $$('#adminBody [data-fb-del]').forEach(b=>b.onclick=async()=>{if(confirm('Delete feedback?')){await del('/api/admin/feedback/'+b.dataset.fbDel);renderAdmin();}});
  }
  else if(adminTab==='reports'&&isAdmin){
    const d=await get('/api/admin/reports');
    body.innerHTML=d.reports.length?d.reports.map(r=>`<div class="list-item"><span class="badge">${esc(r.type)}</span>
    <span class="badge">${esc(r.status)}</span> <strong>${esc(r.title)}</strong> <span class="muted">by ${esc(r.userFirstName)}</span>
    <p>${esc(r.description)}</p>
    <label>Status<select id="rp-status-${r.id}">${['open','in-progress','resolved'].map(s=>`<option ${r.status===s?'selected':''}>${s}</option>`).join('')}</select></label>
    <label>Reply to user<textarea id="rp-reply-${r.id}" rows="2">${esc(r.adminReply||'')}</textarea></label>
    <div class="row"><button class="btn primary small-btn" data-rp-save="${r.id}">Save</button>
    <button class="btn ghost small-btn" data-rp-del="${r.id}">Delete</button></div></div>`).join(''):'<p class="muted">No reports yet.</p>';
    $$('#adminBody [data-rp-save]').forEach(b=>b.onclick=async()=>{
      await patch('/api/admin/reports/'+b.dataset.rpSave,{status:document.getElementById('rp-status-'+b.dataset.rpSave).value,
        adminReply:document.getElementById('rp-reply-'+b.dataset.rpSave).value});
      toast('Report updated. User will see the reply.');renderAdmin();});
    $$('#adminBody [data-rp-del]').forEach(b=>b.onclick=async()=>{if(confirm('Delete report?')){await del('/api/admin/reports/'+b.dataset.rpDel);renderAdmin();}});
  }
  else if(adminTab==='content'&&isAdmin){
    const d=await get('/api/admin/guides');
    body.innerHTML=`<form id="guideForm" class="card"><h2>Create Guide</h2>
    <label>Title<input id="cgTitle" required></label>
    <label>Category<select id="cgCat">${categories.map(c=>`<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}</select></label>
    <label>Summary<textarea id="cgSummary" rows="2" required></textarea></label>
    <label>Steps (one per line)<textarea id="cgSteps" rows="5" required></textarea></label>
    <label>Do not<textarea id="cgDont" rows="2"></textarea></label>
    <label>Report / help<input id="cgReport"></label>
    <button class="btn primary" type="submit">Publish Guide</button></form>
    <form id="resourceForm" class="card"><h2>Add Downloadable Resource / Template</h2>
    <label>Name<input id="resName" required></label><label>Description<input id="resDesc"></label>
    <label>Content<textarea id="resBody" rows="6" required></textarea></label>
    <button class="btn green" type="submit">Add Resource</button></form>
    <h2 class="section-title">Custom Guides</h2>
    ${d.customGuides.length?d.customGuides.map(g=>`<div class="list-item"><strong>${esc(g.title)}</strong>
    <span class="badge">${esc(g.category)}</span> <span class="badge">${esc(g.status)}</span><p>${esc(g.summary)}</p>
    <div class="row"><button class="btn ghost small-btn" data-guide-toggle="${g.id}" data-status="${g.status}">${g.status==='published'?'Move to Draft':'Publish'}</button>
    <button class="btn ghost small-btn" data-guide-del="${g.id}">Delete</button></div></div>`).join(''):'<p class="muted">No custom guides yet. Seed guides ('+d.seedGuides.length+') are managed in code.</p>'}`;
    $('#guideForm').onsubmit=async(e)=>{e.preventDefault();
      try{await post('/api/admin/guides',{title:$('#cgTitle').value,category:$('#cgCat').value,summary:$('#cgSummary').value,
        steps:$('#cgSteps').value.split('\n'),dont:$('#cgDont').value,report:$('#cgReport').value});
        toast('Guide published. Users notified.');guides=(await get('/api/guides')).guides;renderAdmin();}catch(err){toast(err.message);}};
    $('#resourceForm').onsubmit=async(e)=>{e.preventDefault();
      try{await post('/api/admin/resources',{name:$('#resName').value,description:$('#resDesc').value,body:$('#resBody').value});
        toast('Resource added to templates.');templates=(await get('/api/templates')).templates;renderAdmin();}catch(err){toast(err.message);}};
    $$('#adminBody [data-guide-toggle]').forEach(b=>b.onclick=async()=>{
      await patch('/api/admin/guides/'+b.dataset.guideToggle,{status:b.dataset.status==='published'?'draft':'published'});
      guides=(await get('/api/guides')).guides;renderAdmin();});
    $$('#adminBody [data-guide-del]').forEach(b=>b.onclick=async()=>{if(confirm('Delete guide?')){await del('/api/admin/guides/'+b.dataset.guideDel);guides=(await get('/api/guides')).guides;renderAdmin();}});
  }
  else if(adminTab==='announce'&&isAdmin){
    const ann=await get('/api/announcements');
    body.innerHTML=`<form id="annForm" class="card"><h2>Post Announcement / Alert</h2>
    <label>Title<input id="annTitle" required></label>
    <label>Type<select id="annKind"><option value="announcement">Announcement</option><option value="cyber-alert">Cybersecurity Alert</option>
    <option value="govt-update">Government Update</option><option value="update">General Update</option></select></label>
    <label>Message<textarea id="annBody" rows="4" required></textarea></label>
    <label>Publish at (leave blank for now)<input id="annWhen" type="datetime-local"></label>
    <button class="btn primary" type="submit">Publish Announcement</button></form>
    <h2 class="section-title">Published</h2>
    ${ann.announcements.map(a=>`<div class="list-item"><span class="badge">${esc(a.kind)}</span> <strong>${esc(a.title)}</strong><p>${esc(a.body)}</p>
    <button class="btn ghost small-btn" data-ann-del="${a.id}">Delete</button></div>`).join('')||'<p class="muted">None yet.</p>'}`;
    $('#annForm').onsubmit=async(e)=>{e.preventDefault();
      try{await post('/api/admin/announcements',{title:$('#annTitle').value,body:$('#annBody').value,kind:$('#annKind').value,
        publishAt:$('#annWhen').value?new Date($('#annWhen').value).toISOString():''});
        toast('Announcement published.');renderAdmin();}catch(err){toast(err.message);}};
    $$('#adminBody [data-ann-del]').forEach(b=>b.onclick=async()=>{await del('/api/admin/announcements/'+b.dataset.annDel);renderAdmin();});
  }
  else if(adminTab==='quiz'&&isAdmin){
    const d=await get('/api/admin/quiz');
    body.innerHTML=`<form id="quizForm" class="card"><h2>Add Quiz Question</h2>
    <label>Category<input id="qCat" value="gk" required></label>
    <label>Difficulty<select id="qDiff"><option>easy</option><option>medium</option><option>hard</option></select></label>
    <label>Question<textarea id="qText" rows="2" required></textarea></label>
    <label>Options (one per line)<textarea id="qOptions" rows="4" required></textarea></label>
    <label>Correct answer number (starting from 1)<input id="qAnswer" type="number" min="1" value="1"></label>
    <label>Explanation<textarea id="qExp" rows="2"></textarea></label>
    <button class="btn primary" type="submit">Add Question</button></form>
    <h2 class="section-title">Questions (${d.questions.filter(q=>q.active).length} active)</h2>
    ${d.questions.map(q=>`<div class="list-item"><span class="badge">${esc(q.category)}</span> <span class="badge">${esc(q.difficulty)}</span>
    ${q.active?'':'<span class="badge">inactive</span>'}<p>${esc(q.question)}</p>
    ${q.active?`<button class="btn ghost small-btn" data-quiz-del="${q.id}">Deactivate</button>`:''}</div>`).join('')}`;
    $('#quizForm').onsubmit=async(e)=>{e.preventDefault();
      try{await post('/api/admin/quiz',{category:$('#qCat').value,difficulty:$('#qDiff').value,question:$('#qText').value,
        options:$('#qOptions').value.split('\n'),answer:Number($('#qAnswer').value)-1,explanation:$('#qExp').value});
        toast('Question added.');renderAdmin();}catch(err){toast(err.message);}};
    $$('#adminBody [data-quiz-del]').forEach(b=>b.onclick=async()=>{await del('/api/admin/quiz/'+b.dataset.quizDel);renderAdmin();});
  }
  else if(adminTab==='moderation'){
    const d=await get('/api/admin/moderation');
    const section=(title,items,type)=>`<h2 class="section-title">${title}</h2>`+(items.length?items.map(x=>`
      <div class="list-item"><span class="badge">${esc(x.status)}</span><p><strong>${esc(x.title||x.body||'')}</strong></p>
      ${x.title?'<p>'+esc(x.body||'')+'</p>':''}
      <div class="row">
      ${type==='stories'
        ?`<button class="btn green small-btn" data-mod="stories:${x.id}:approved">Approve</button>
          <button class="btn ghost small-btn" data-mod="stories:${x.id}:rejected">Reject</button>`
        :`<button class="btn ghost small-btn" data-mod="${type}:${x.id}:${x.status==='visible'?'hidden':'visible'}">${x.status==='visible'?'Hide':'Show'}</button>`}
      <button class="btn ghost small-btn" data-mod-del="${type}:${x.id}">Delete</button></div></div>`).join('')
      :'<p class="muted">Nothing here.</p>');
    body.innerHTML=section('Community Questions',d.questions,'questions')+section('Answers',d.answers,'answers')+
      section('Guide Comments',d.comments,'comments')+section('Success Stories',d.successStories,'stories')+
      `<h2 class="section-title">Content Reports</h2>`+(d.contentReports.length?d.contentReports.map(r=>`
      <div class="list-item"><span class="badge">${esc(r.target_type)}</span> <span class="badge">${esc(r.status)}</span>
      <p>${esc(r.reason)}</p><div class="row">
      <button class="btn green small-btn" data-cr="${r.id}:resolved">Resolve</button>
      <button class="btn ghost small-btn" data-cr="${r.id}:dismissed">Dismiss</button></div></div>`).join('')
      :'<p class="muted">No content reports.</p>');
    $$('#adminBody [data-mod]').forEach(b=>b.onclick=async()=>{
      const [type,id,status]=b.dataset.mod.split(':');
      await patch('/api/admin/moderation/'+type+'/'+id,{status});toast('Moderation updated.');renderAdmin();});
    $$('#adminBody [data-mod-del]').forEach(b=>b.onclick=async()=>{
      if(!confirm('Delete this content?'))return;
      const [type,id]=b.dataset.modDel.split(':');await del('/api/admin/moderation/'+type+'/'+id);renderAdmin();});
    $$('#adminBody [data-cr]').forEach(b=>b.onclick=async()=>{
      const [id,status]=b.dataset.cr.split(':');await patch('/api/admin/content-reports/'+id,{status});renderAdmin();});
  }
  else if(adminTab==='analytics'&&isAdmin){
    const d=await get('/api/admin/analytics');
    body.innerHTML='<div class="grid stats">'+Object.entries(d.analytics).map(([k,v])=>`<div class="card stat"><b>${esc(v)}</b><p>${esc(k)}</p></div>`).join('')+'</div>'+
    `<div class="grid two"><div class="card"><h3>Most Viewed Guides</h3>${d.mostViewedGuides.map(x=>`<p>${esc(x.guide_id)} — ${x.c}</p>`).join('')||'<p class="muted">No views yet.</p>'}</div>
    <div class="card"><h3>Popular Searches</h3>${d.popularSearches.map(x=>`<p>${esc(x.query)} — ${x.c}</p>`).join('')||'<p class="muted">No searches yet.</p>'}</div>
    <div class="card"><h3>Calculator Usage</h3>${d.calculatorUsage.map(x=>`<p>${esc(x.calculator)} — ${x.c}</p>`).join('')||'<p class="muted">No usage yet.</p>'}</div></div>
    <p class="muted">Real database counts only. No fake statistics.</p>`;
  }
  else if(adminTab==='ai'&&isAdmin){
    const d=await get('/api/admin/ai');
    body.innerHTML=`<div class="card"><h2>AI Configuration</h2>
    <p>External AI configured: <strong>${d.configured?'Yes':'No — guide-based fallback is active'}</strong></p>
    <p>Model: ${esc(d.model)} • Custom base URL: ${d.baseUrlConfigured?'Yes':'No'}</p>
    <p>Answer feedback: ${d.feedback.helpful}/${d.feedback.total} helpful</p>
    <p class="muted">${esc(d.note)}</p>
    <label>Daily AI question limit per user<input id="aiLimit" type="number" min="1" max="1000" value="${d.dailyLimitPerUser}"></label>
    <button class="btn primary" id="aiLimitSave">Save Limit</button></div>
    <h2 class="section-title">Reported AI Answers</h2>
    ${d.reportedAnswers.length?d.reportedAnswers.map(r=>`<div class="list-item"><span class="badge">${esc(r.status)}</span><p>${esc(r.reason)}</p></div>`).join(''):'<p class="muted">No reported answers.</p>'}`;
    $('#aiLimitSave').onclick=async()=>{try{await patch('/api/admin/ai/limit',{dailyLimit:Number($('#aiLimit').value)});toast('AI limit saved.');}catch(e){toast(e.message);}};
  }
  else if(adminTab==='security'&&isAdmin){
    const d=await get('/api/admin/security');
    body.innerHTML=`<div class="card"><h2>Backup</h2><p class="muted">Download a JSON export (password hashes excluded). Store it privately.</p>
    <a class="btn primary" href="/api/admin/backup">Download Backup JSON</a></div>
    <h2 class="section-title">Suspicious Activity</h2>
    ${d.suspicious.length?d.suspicious.map(s=>`<div class="warn">⚠️ ${esc(s.emailMasked)} — ${s.failedAttempts} failed logins. ${esc(s.alert)}</div>`).join(''):'<p class="muted">No suspicious login patterns detected.</p>'}
    <h2 class="section-title">Login Activity</h2>
    ${d.loginActivity.map(l=>`<div class="list-item">${l.success?'✅':'❌'} ${esc(l.email_masked||'')} <span class="muted small">${esc(String(l.created_at).slice(0,19).replace('T',' '))}</span></div>`).join('')||'<p class="muted">No login activity yet.</p>'}`;
  }
  else if(adminTab==='audit'&&isAdmin){
    const d=await get('/api/admin/audit');
    body.innerHTML=d.audit.length?d.audit.map(a=>`<div class="list-item"><strong>${esc(a.action)}</strong>
    ${a.targetUserId?' target user #'+a.targetUserId:''}${a.detail?' — '+esc(a.detail):''}
    <span class="muted small">${esc(String(a.createdAt).slice(0,19).replace('T',' '))}</span></div>`).join('')
    :'<p class="muted">No admin actions yet.</p>';
  }
}
// ---- init ----
(async function init(){
  applyI18n();
  try{
    const site=await get('/api/site');
    $$('[data-site-name]').forEach(el=>el.textContent=site.name);
    $$('[data-site-tagline]').forEach(el=>el.textContent=site.tagline);
    document.title=site.name+' — '+site.tagline;
    const d=await get('/api/me');
    if(d.user){me=d.user;await enterApp();}
  }catch(_){/* stay on login page */}
})();
