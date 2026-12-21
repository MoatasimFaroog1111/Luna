'use strict';
const $ = s => document.querySelector(s);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
function icon(node, name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const use = document.createElementNS(svg.namespaceURI,'use');
  use.setAttribute('href','/icons.svg#'+name);
  svg.setAttribute('aria-hidden','true');
  svg.append(use);
  node.prepend(svg);
  if (node.title) node.setAttribute('aria-label',node.title);
}
document.querySelectorAll('[data-icon]').forEach(n=>icon(n,n.dataset.icon));
function button(label, name, action, title) {
  const b=el('button',label);
  if(title) b.title=title;
  icon(b,name);
  b.onclick=action;
  return b;
}
const input=$('#input'), modal=$('dialog'), body=$('#body'), form=$('form');
const desktop=matchMedia('(min-width:921px)');
const examples=[
 'فاتورة I8427 | 123.45 + 6.70 | الإجمالي SAR 130.15',
 'سداد P8888 SAR 30.01 المرجع I8427',
 'سداد P8889 SAR 5.00',
 'Invoice I1140 | 800.00 + 120.00 | Total SAR 920.00',
 'Paiement P1234 SAR 200.00 Référence I1140'
];
let mode='template', current=null, busy=false, temporary=false, available=false, installed=false;
let timer;
let sessions=[];
try {sessions=JSON.parse(sessionStorage.getItem('athmar')||'[]')} catch {}
function notify(message) {
  clearTimeout(timer);
  $('#toast').textContent=message;
  $('#toast').hidden=false;
  timer=setTimeout(()=>$('#toast').hidden=true,3500);
}
function panel(title,...nodes) {
  $('h2').textContent=title;
  body.replaceChildren(...nodes);
  if (!modal.open) modal.showModal();
}
function setMode(value) {
  mode=value;
  $('#mode span').textContent=mode==='model'?'نموذج أثمار':'مطابقة القالب';
  if(modal.open)modal.close();
}
function models() {
  const ai=button('نموذج أثمار · Q4_K_M','cpu',()=>setMode('model'));
  ai.disabled=!available||!installed;
  panel('طريقة الاستخراج',ai,el('p',!installed?'ثبّت مكتبة llama-cpp-python لتشغيل النموذج. يمكنك استخدام مطابقة القالب الآن.':available?'يتحقق البرنامج من بصمة الملف عند أول تشغيل. يتطلب النموذج مكتبة llama-cpp-python.':'ملف النموذج مفقود أو غير مكتمل. ضع Athmar-Q4_K_M.gguf بجوار app.py وأعد تحميل الصفحة.'),
    button('مطابقة القالب','scan-line',()=>setMode('template')),
    el('p','تفحص القواعد النصوص المطابقة للأمثلة دون تشغيل الذكاء الاصطناعي.'));
}
$('#mode').onclick=$('#brand').onclick=models;
$('#close').onclick=()=>modal.close();
modal.onclick=e=>{if(e.target===modal && !modal.matches(':hover'))modal.close()};
function collapse() {document.body.classList.remove('expanded')}
$('#toggle').onclick=$('#open').onclick=()=>document.body.classList.toggle(desktop.matches?'collapsed':'expanded');
$('#shade').onclick=collapse;
document.addEventListener('keydown',e=>{
  if (e.key==='Escape') collapse();
  if ((e.ctrlKey||e.metaKey)&&e.key==='k') {e.preventDefault();search()}
});
function store() {
  try {sessionStorage.setItem('athmar',JSON.stringify(sessions))}
  catch {notify('تعذّر حفظ السجل في المتصفح.')}
}
function listing(container, query='') {
  container.replaceChildren();
  const found=sessions.filter(s=>s.items.some(x=>x.text.toLowerCase().includes(query.toLowerCase())));
  if(!found.length) container.append(el('p',query?'لا توجد نتائج.':'ستظهر محادثات هذه الجلسة هنا.'));
  for (const session of found) {
    const row=el('div');
    if(current===session) row.className='active';
    const label=session.items[0].text;
    const view=button('','message-square',()=>openSession(session,false),label);
    view.append(el('span',label,'ellipsis'));
    row.append(view);
    if(container.id==='history') row.append(button('','trash-2',()=>{
      if(busy) return notify('انتظر انتهاء المعالجة.');
      if(!confirm('حذف هذه المحادثة؟')) return;
      sessions=sessions.filter(x=>x!==session);
      store();
      if(current===session) openSession(null,false);
      else listing(container);
    },'حذف المحادثة'));
    container.append(row);
  }
}
function search() {
  const q=el('input'), list=el('div');
  q.placeholder='ابحث في نصوص المستندات';
  q.oninput=()=>listing(list,q.value.trim());
  q.oninput();
  panel('البحث في المحادثات',q,list);
  q.focus();
}
$('#search').onclick=search;
function update() {
  $('#send').disabled=busy||!input.value.trim();
  $('#count').textContent=input.value.length>450?input.value.length+'/600':'';
}
input.oninput=update;
function openSession(session,isTemporary) {
  if(busy) return notify('انتظر انتهاء المعالجة.');
  current=session;
  temporary=isTemporary;
  $('#private').setAttribute('aria-pressed',String(temporary));
  $('h1').textContent=temporary?'محادثة مؤقتة':'بماذا نبدأ اليوم؟';
  input.value='';
  modal.close();
  collapse();
  render();
  input.focus();
}
$('#new').onclick=()=>openSession(null,false);
$('#private').onclick=()=>openSession(null,!temporary);
function example(n) {
  modal.close();
  collapse();
  input.value=examples[n];
  update();
  input.focus();
}
['invoice','payment','check'].forEach((id,i)=>$('#'+id).onclick=()=>example(i));
$('#library').onclick=$('#more').onclick=()=>panel('مكتبة الأمثلة',
  el('p','اختر نصًا لتعديله قبل الإرسال. المثال الثالث يفتقد مرجع الفاتورة.'),
  ...examples.map((v,i)=>button(v,'file-text',()=>example(i))));
$('#guide').onclick=()=>panel('دليل الاستخدام',
  el('p','ألصق نص فاتورة أو سداد بالريال السعودي، أو اختر ملف TXT بترميز UTF-8. كل طلب مخصص لمستند واحد حتى 600 حرف.'),
  el('p','اضغط Enter للإرسال أو Shift + Enter لسطر جديد. لا يفتح البرنامج ملفات PDF أو الصور.'),
  el('p','تطابق القالب يفحص الحقول والمبالغ وفق صيغة الأمثلة فقط. لا يُنشئ البرنامج قيودًا ولا ينفّذ مدفوعات.'),
  button('جرّب مثالًا','library',()=>$('#library').click()));
$('#profile').onclick=()=>panel('أثمار المالي',el('p','الإصدار التجريبي 0.1 · للاستخراج النصي المحلي'),
  el('p','تجري المعالجة على جهازك. تُحفظ المحادثات في هذا التبويب خلال الجلسة فقط. استخدم المحادثة المؤقتة لتجنّب حفظها في السجل.'),
  button('دليل الاستخدام','circle-help',()=>$('#guide').click()));
$('#settings').onclick=()=>{
  const dark=document.body.classList.contains('dark');
  panel('الإعدادات',
    button(dark?'المظهر الفاتح':'المظهر الداكن',dark?'sun':'moon',()=>{
      document.body.classList.toggle('dark');modal.close();
      try {localStorage.setItem('theme',dark?'light':'dark')} catch {}
    }),button('طريقة الاستخراج','cpu',models),
    button('مسح سجل الجلسة','trash-2',()=>{
      if(!busy&&confirm('مسح جميع محادثات هذا التبويب؟')){
        sessions=[];store();openSession(null,false);
      }
    }));
};
try {document.body.classList.toggle('dark',localStorage.getItem('theme')==='dark')} catch {}
$('#attach').onclick=()=>$('#file').click();
$('#file').onchange=async e=>{
  const f=e.target.files[0];e.target.value='';
  if(!f) return;
  if(!/\.txt$/i.test(f.name)||f.size>4096) return notify('اختر ملف TXT صغيرًا لمستند واحد.');
  try {
    const text=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()).trim();
    if(!text||text.length>600||text.includes('\0')) throw Error();
    input.value=text;update();input.focus();
  } catch {notify('تحقّق من ترميز UTF-8 وطول النص من 1 إلى 600 حرف.')}
};
function result(item) {
  const wrap=el('article');
  const q=el('div',item.text,'question');q.dir='auto';
  const a=el('div',undefined,'answer'), logo=el('img'), content=el('div');
  logo.src='mark.svg';logo.alt='';
  a.append(logo,content);wrap.append(q,a);
  if(!item.result) {
    content.append(el('p',item.mode==='model'?'أفحص المستند محليًا… قد يستغرق تحميل النموذج الأول بعض الوقت.':'أطابق القالب…'));
    return wrap;
  }
  const {verified_template:data,raw,error}=item.result;
  content.append(el('b',item.mode==='model'?'نموذج أثمار':'مطابقة القالب'));
  if(error) content.append(el('p',error));
  else if(data) {
    content.append(el('p','تطابقت الحقول مع القالب. لم يُرحّل أي قيد.'));
    const dl=el('dl');
    const amount=(BigInt(data.amount)/100n).toLocaleString('en-US')+'.'+String(data.amount%100).padStart(2,'0');
    for(const [k,v] of [['نوع المستند',data.kind==='invoice'?'فاتورة':'سداد'],['رقم المستند',data.id],['المبلغ',amount+' SAR'],['مرجع السداد',data.ref]]) {
      if(v!==null) dl.append(el('dt',k),el('dd',v));
    }
    content.append(dl);
  } else {
    content.append(el('p','يحتاج إلى مراجعة. تحقّق من تنسيق المستند والمبالغ ومرجع الفاتورة عند السداد.'));
  }
  if(raw!==null && raw!==undefined){
    const details=el('details');
    details.append(el('summary','رد النموذج الخام · المبلغ بالهللة'),el('pre',raw));
    content.append(details);
  }
  const tools=el('div',undefined,'action');
  tools.append(button('','square-pen',()=>{input.value=item.text;update();input.focus()},'تعديل النص'));
  if(!error) {
    const json=JSON.stringify(item,null,2);
    tools.append(button('','copy',async()=>{
      try {await navigator.clipboard.writeText(json);notify('نُسخت النتيجة.')}
      catch {notify('تعذّر النسخ. استخدم زر التنزيل.')}
    },'نسخ النتيجة'),button('','download',()=>{
      const link=el('a');
      link.href=URL.createObjectURL(new Blob([json],{type:'application/json'}));
      link.download='athmar-result.json';link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),2000);
    },'تنزيل النتيجة JSON'));
  }
  content.append(tools);
  return wrap;
}
function render() {
  document.body.classList.toggle('chat',!!current);
  $('#thread').replaceChildren(...(current?current.items.map(result):[]));
  listing($('#history'));
  update();
  $('#scroll').scrollTop=$('#scroll').scrollHeight;
}
input.onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();form.requestSubmit()}
};
form.onsubmit=async e=>{
  e.preventDefault();
  const text=input.value.trim();
  if(!text||busy)return;
  busy=true;
  if(!current) current={items:[]};
  const item={text,mode};
  current.items.push(item);
  if(!temporary) sessions=[current,...sessions.filter(s=>s!==current)].slice(0,30);
  input.value='';render();
  try {
    const r=await fetch('/extract',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(item)});
    item.result=await r.json();
    if(!r.ok&&!item.result.error)throw Error();
  } catch {item.result={error:'تعذّر الاتصال. تأكّد من تشغيل خادم أثمار المحلي.'}}
  busy=false;
  if(!temporary)store();
  render();
};
render();
setMode('template');
fetch('/status').then(r=>r.json()).then(s=>{
  available=s.available;installed=s.installed;
  if(!modal.open) setMode(available&&installed?'model':'template');
}).catch(()=>notify('افتح الواجهة من خلال app.py'));
