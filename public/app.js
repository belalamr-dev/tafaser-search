// Search (same logic as engine.py, run in the browser) and the views: home, results, document, evaluation
const $=s=>document.querySelector(s), cache={};
const get=n=>cache[n]||(cache[n]=fetch(`idx/${n}.bin`).then(r=>{if(!r.ok)throw Error(n);return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json()}).catch(e=>{delete cache[n];throw e}));
const DIA=/[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]/g;
const TOK=/[\u0621-\u065f\u0670-\u06d3\u06d6-\u06ed]+/g;
const norm=w=>w.replace(DIA,'').replace(/[إأآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه');
const shard=t=>[...t].reduce((s,c)=>s+c.codePointAt(0),0)%128;
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function stem(w){w=norm(w);const m=await get('w'+shard(w));return Object.hasOwn(m,w)?m[w]:w}
async function postings(t){const m=await get('i'+shard(t)),a=Object.hasOwn(m,t)?m[t]:[],p=new Map();for(let i=0;i<a.length;i+=2)p.set(a[i],a[i+1]);return p}

async function rank(meta,terms,mode){
  const N=meta.docs.length,score=new Map(),qtf=new Map(),parts=[];let q2=0;
  terms.forEach(t=>qtf.set(t,(qtf.get(t)||0)+1));
  for(const [t,n] of qtf){
    const p=await postings(t),df=p.size;if(!df)continue;
    const idf=Math.log10(N/df),qw=(1+Math.log10(n))*idf;q2+=qw*qw;
    const part=(i,tf)=>mode==='bm25'
      ?Math.log(1+(N-df+.5)/(df+.5))*tf*2.5/(tf+1.5*(.25+.75*meta.docs[i][3]/meta.avgdl))
      :qw*(1+Math.log10(tf))*idf;
    parts.push({t,p,part});
    for(const [i,tf] of p)score.set(i,(score.get(i)||0)+part(i,tf));
  }
  const len=i=>mode==='bm25'?1:Math.sqrt(q2)*meta.docs[i][4]||1;
  if(mode!=='bm25')for(const [i,s] of score)score.set(i,s/len(i));
  return {
    list:[...score].filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]||a[0]-b[0]),
    // how much each query term adds to one document's score
    why:i=>parts.filter(x=>x.p.has(i)).map(x=>({t:x.t,tf:x.p.get(i),part:x.part(i,x.p.get(i))/len(i)}))
  };
}
async function bool(meta,q){
  let res=null,op='AND',not=false;const terms=[];
  for(const tok of q.split(/\s+/)){
    const up=tok.toUpperCase();
    if(up==='AND'||up==='OR'){op=up;not=false;continue}
    if(up==='NOT'){not=true;continue}
    const w=(tok.match(TOK)||[])[0],t=w&&await stem(w);if(!t)continue;
    const p=new Set((await postings(t)).keys());if(!not)terms.push(t);
    if(res===null)res=not?new Set([...meta.docs.keys()].filter(i=>!p.has(i))):p;
    else if(not)p.forEach(i=>res.delete(i));
    else if(op==='OR')p.forEach(i=>res.add(i));
    else res=new Set([...res].filter(i=>p.has(i)));
    op='AND';not=false;
  }
  return {list:[...res||[]].sort((a,b)=>a-b).map(i=>[i,null]),terms,why:()=>[]};
}
async function mark(text,terms){
  let out='',last=0;
  for(const m of text.matchAll(TOK)){
    const t=await stem(m[0]);
    if(terms.has(t)){out+=esc(text.slice(last,m.index))+`<mark data-t="${esc(t)}">${m[0]}</mark>`;last=m.index+m[0].length}
  }
  return out+esc(text.slice(last));
}

/* ---------------------------------------------------------------- views
   Each view loads its data first and returns {title, html, ...}; show() then draws it
   inside a view transition. */
const params=()=>new URLSearchParams(location.search);
const href=o=>'?'+new URLSearchParams(o);
const sura=(su,ay)=>`سورة ${su}، آية ${ay}`;

async function homeView(meta){
  return {home:true,html:`<nav class="examples" aria-label="أمثلة"><span class="soft">جرّب</span>
    ${meta.examples.map(e=>`<a href="${href({q:e})}" data-nav>${esc(e)}</a>`).join('')}</nav>
    <p class="examples"><a href="?page=eval" data-nav>ما مدى دقة الترتيب؟</a></p>`};
}

async function resultsView(meta,{q,mode,ed,top}){
  const words=q.split(/\s+/).filter(w=>mode!=='boolean'||!/^(and|or|not)$/i.test(w)).flatMap(w=>w.match(TOK)||[]);
  const stems=await Promise.all(words.map(stem));
  const chips=await Promise.all(words.map(async(w,i)=>{
    const s=stems[i],df=s?(await postings(s)).size:0;
    return `<b dir="auto" style="--i:${i}" data-word="${esc(w)}" data-stem="${esc(s)}" class="${s?'':'stop'}"><span>${esc(s||w)}</span> <small>${s?`في ${df} وثيقة`:'كلمة وقف'}</small></b>`;
  }));
  let {list,why,terms}=mode==='boolean'?await bool(meta,q):{...await rank(meta,stems.filter(Boolean),mode),terms:stems.filter(Boolean)};
  if(ed!=='')list=list.filter(x=>meta.docs[x[0]][0]==ed);
  const set=new Set(terms),best=list[0]?.[1]||1,cards=[];
  for(const [n,[i,s]] of list.slice(0,top).entries()){
    const [e,su,ay,,,c,pos]=meta.docs[i],[aya,text]=(await get('t'+c))[pos];
    let start=0;for(const m of text.matchAll(TOK))if(set.has(await stem(m[0]))){start=Math.max(0,text.lastIndexOf(' ',m.index-80));break}
    const parts=s===null?[]:why(i);
    cards.push(`<article data-id="${i}">
    <h2>${n+1}. <a href="${href({doc:i,q})}" data-nav>${meta.editions[e]} · ${sura(su,ay)}</a></h2>
    <small><a href="https://quran.com/${su}/${ay}" target="_blank" rel="noopener">quran.com/${su}/${ay}</a></small>
    <div class="aya">﴿${await mark(aya,set)}﴾</div>
    <div>${start?'…':''}${await mark(text.slice(start,start+260),set)}${text.length>start+260?'…':''}</div>
    ${s===null?'':`<div class="meter"><i style="width:${100*s/best}%"></i></div>
    <details><summary>الدرجة <span data-count="${s}">${s.toFixed(3)}</span>: لماذا هذه النتيجة؟</summary>
      <div class="stack">${parts.map((p,k)=>`<i style="flex:${p.part};--c:${k%4}" title="${esc(p.t)}">${esc(p.t)} ${Math.round(100*p.part/s)}%</i>`).join('')}</div>
      <table><tr><th>المصطلح</th><th>تكراره في الوثيقة</th><th>إضافته للدرجة</th></tr>
      ${parts.map(p=>`<tr><td>${esc(p.t)}</td><td>${p.tf}</td><td>${p.part.toFixed(3)}</td></tr>`).join('')}</table>
    </details>`}
    </article>`);
  }
  return {title:q,now:{q:q+'|'+ed,mode},html:`${chips.length?`<div class="chips"><span class="soft">بُحث عن</span>${chips.join('')}</div>`:''}
    <p class="soft">${list.length} نتيجة${list.length>cards.length?`، المعروض أعلى ${cards.length}`:''}</p>
    ${cards.join('')||'<article>لا توجد نتائج. جرّب كلمات أقل أو مختلفة.</article>'}`};
}

async function docView(meta,i,q){
  const d=meta.docs[i];
  if(!d)return {html:'<article>الوثيقة غير موجودة.</article>'};
  const [e,su,ay,,,c,pos]=d,[aya,text]=(await get('t'+c))[pos];
  const set=new Set((await Promise.all((q.match(TOK)||[]).map(stem))).filter(Boolean));
  const title=`${meta.editions[e]} · ${sura(su,ay)}`;
  return {doc:i,title,html:`<nav class="back"><a href="${q?href({q}):'./'}" data-back>العودة إلى النتائج</a></nav>
    <article style="view-transition-name:page"><h2>${title}</h2>
    <small><a href="https://quran.com/${su}/${ay}" target="_blank" rel="noopener">افتح الآية في quran.com</a></small>
    <div class="text"><div class="aya">﴿${await mark(aya,set)}﴾</div>${await mark(text,set)}</div></article>`};
}

async function evalView(){
  const d=await get('eval'),name={bm25:'BM25',tfidf:'TF-IDF + cosine'},keys=['P@k','R@k','MAP','MRR'];
  const bars=(label,a,b)=>`<span dir="auto">${esc(label)}</span><div>${[a,b].map(v=>`<i style="--v:${v}">${v.toFixed(3)}</i>`).join('')}</div>`;
  return {title:'التقييم',html:`<nav class="back"><a href="./" data-nav>العودة إلى البحث</a></nav>
    <h1>التقييم</h1>
    <p class="soft">${d.queries.length} استعلامات محكَّمة. الأعلى أفضل، و 1.000 هي الدرجة الكاملة.</p>
    <p class="key"><b></b><span><bdi>BM25</bdi></span><b></b><span><bdi>TF-IDF + cosine</bdi></span></p>
    <h2>المتوسط على كل الاستعلامات</h2>
    <div class="plot">${[['P@k','Precision@5'],['R@k','Recall@5'],['MAP','MAP'],['MRR','MRR']].map(([k,l])=>bars(l,d.overall.bm25[k],d.overall.tfidf[k])).join('')}</div>
    <h2>متوسط الدقة (AP) لكل استعلام</h2>
    <div class="plot">${d.queries.map(x=>bars(...x)).join('')}</div>
    <h2>كل الإعدادات، الأفضل أولًا</h2>
    <div class="scroll"><table><tr><th>النموذج</th><th>التجذيع</th><th>حذف كلمات الوقف</th><th>P@5</th><th>R@5</th><th>MAP</th><th>MRR</th></tr>
    ${d.settings.map(([m,st,sw,v])=>`<tr><td><bdi>${name[m]}</bdi></td><td>${st?'نعم':'لا'}</td><td>${sw?'نعم':'لا'}</td>${keys.map(k=>`<td>${v[k].toFixed(3)}</td>`).join('')}</tr>`).join('')}
    </table></div>`};
}

/* ---------------------------------------------------------------- routing */
const form=$('form'),out=$('#out'),bar=$('.bar');
let run=0,current={};
const field=n=>form.elements.namedItem(n);
function fill({q,mode,ed,top}){
  field('q').value=q;field('mode').value=mode;field('ed').value=ed;field('top').value=top;
  $('#hint').hidden=mode!=='boolean';
}

async function show({scroll=0}={}){
  const id=++run,u=params(),page=u.get('page'),doc=u.get('doc');
  const s={q:(u.get('q')||'').trim(),mode:['tfidf','boolean'].includes(u.get('mode'))?u.get('mode'):'bm25',
    ed:['0','1','2'].includes(u.get('ed'))?u.get('ed'):'',top:Math.max(1,Math.min(parseInt(u.get('top'))||10,100))};
  fill(s);bar.classList.add('busy');
  $('.loader')?.remove();
  const card='<article><i></i><i></i><i></i></article>';
  out.insertAdjacentHTML('beforebegin',`<div class="loader" role="status"><p>${s.q&&doc===null&&!page?'جارٍ البحث…':'جارٍ التحميل…'}</p>${out.hasChildNodes()?'':card.repeat(3)}</div>`);
  let view;
  try{
    const meta=await get('meta');
    view=page==='eval'?await evalView():doc!==null?await docView(meta,+doc,s.q):s.q?await resultsView(meta,s):await homeView(meta);
    view.stats=`${meta.docs.length} وثيقة من الميسر والسعدي وابن كثير، ${meta.terms} مصطلحًا مفهرسًا`;
  }catch(e){
    console.error(e);
    view={html:'<article>تعذّر تحميل البيانات. شغّل الموقع من خادم (python app.py) ثم أعد المحاولة.</article>'};
  }
  if(id!==run)return;
  bar.classList.remove('busy');

  const draw=()=>{
    if(id!==run)return;
    $('.loader')?.remove();
    const leaving=current.doc;current=view;
    document.title=(view.title?view.title+' · ':'')+'مُفسِّر';
    document.body.classList.toggle('home',!!view.home);
    const bare=page==='eval'||doc!==null;           // document and evaluation pages have no search box
    $('header').hidden=form.hidden=bare;
    if(view.stats)$('#stats').textContent=view.stats;
    out.innerHTML=view.html;
    scrollTo(0,scroll);
    reveal();enhance(view.now);playPipeline();
    // going back: the document page shrinks into the card it came from
    const from=leaving!==undefined&&$(`article[data-id="${leaving}"]`);
    if(from){from.style.viewTransitionName='page';from.classList.remove('wait')}
  };
  if(calm||!document.startViewTransition||!out.hasChildNodes())return draw();
  document.startViewTransition(draw).finished.finally(()=>$$('article[data-id]').forEach(c=>c.style.viewTransitionName=''));
}

function visit(url){
  history.replaceState({...history.state,y:scrollY},'');
  history.pushState({depth:(history.state?.depth||0)+1},'',url);
  show();
}

addEventListener('click',e=>{
  const a=e.target.closest('a[data-nav],a[data-back]');
  if(!a||e.button||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
  e.preventDefault();
  if(a.hasAttribute('data-back')&&history.state?.depth)return history.back();
  const card=a.closest('article[data-id]');
  if(card){card.classList.remove('wait');card.style.viewTransitionName='page'}   // the card grows into the page
  visit(a.getAttribute('href'));
});
form.onsubmit=e=>{
  e.preventDefault();
  const o=Object.fromEntries(new FormData(form));
  if(o.mode==='bm25')delete o.mode;
  if(!o.ed)delete o.ed;
  if(o.top==='10')delete o.top;
  if(!o.q.trim())return visit('./');
  visit(href(o));
};
// switching model or tafsir searches again right away
form.querySelectorAll('input[type=radio]').forEach(r=>r.onchange=()=>{
  $('#hint').hidden=field('mode').value!=='boolean';
  if(field('q').value.trim())form.requestSubmit();
});
history.scrollRestoration='manual';
addEventListener('popstate',e=>show({scroll:e.state?.y||0}));
show({scroll:history.state?.y||0});
