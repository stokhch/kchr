// Поведение длинных статей: раскрытие глав по ссылке, «Открыть всё», сноски во всплывающей карточке.
// Без скрипта страница остаётся рабочей: главы открываются нажатием, сноски ведут к списку источников.
{
const all=[...document.querySelectorAll('.ch details,.refs')],toggle=document.querySelector('#openall'),toc=document.querySelector('.toc');
// Ссылка вида spirits.html#Умай-бийче ведёт к карточке с таким заголовком, даже если своего id у неё нет.
const named=name=>{
 for(const tag of['h3','dt'])for(const el of document.querySelectorAll('main '+tag))if(el.textContent.trim()===name){
  const card=el.closest('.kinds>*,dl>div')||el;card.style.scrollMarginTop='72px';return card;
 }
};
const reveal=(hash,behavior)=>{
 let el;try{const id=decodeURIComponent(hash.slice(1));el=document.getElementById(id)||named(id)}catch(e){}
 if(!el)return;
 for(let d=el.closest('details');d;d=d.parentElement.closest('details'))d.open=true;
 requestAnimationFrame(()=>el.scrollIntoView({behavior}));
};
const label=()=>{if(toggle)toggle.textContent=all.every(d=>d.open)?'Свернуть всё':'Открыть всё'};
toggle?.addEventListener('click',()=>{
 // Глава, которую сейчас читают, остаётся на экране после раскрытия.
 const now=[...document.querySelectorAll('.ch')].filter(c=>c.getBoundingClientRect().top<120).pop();
 const open=!all.every(d=>d.open);all.forEach(d=>d.open=open);now?.scrollIntoView({behavior:'instant'});label();
});
document.addEventListener('toggle',label,true);
document.addEventListener('click',e=>{
 const shut=e.target.closest('.shut');
 if(shut){const ch=shut.closest('.ch');shut.closest('.full').open=false;ch.scrollIntoView({behavior:'instant'});ch.querySelector('.full>summary').focus({preventScroll:true});return}
 if(toc?.open&&(!toc.contains(e.target)||e.target.closest('nav a')))toc.open=false;
 const a=e.target.closest('a[href^="#"]');if(!a||e.ctrlKey||e.metaKey)return;
 const li=a.closest('sup')&&document.getElementById(a.hash.slice(1));
 if(li&&box.showModal){e.preventDefault();box.querySelector('p').replaceChildren(...li.cloneNode(true).childNodes);box.querySelector('a.all').hash=a.hash;box.showModal();return}
 if(a.hash===location.hash)reveal(a.hash);
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&toc?.open){toc.open=false;toc.querySelector('summary').focus()}});
const box=document.createElement('dialog');box.className='note-box';box.setAttribute('aria-label','Источник');
box.innerHTML='<p></p><div><a class="all" href="#sources">Все источники</a><button>Закрыть</button></div>';
document.body.append(box);
box.addEventListener('click',e=>{if(e.target===box||e.target.closest('button,a.all'))box.close()});
addEventListener('hashchange',()=>reveal(location.hash));
if(location.hash){
 // Шрифты и стили меняют высоту страницы, поэтому после загрузки место уточняется, если читатель ещё не листал сам.
 let moved=false;for(const t of['wheel','touchmove','keydown'])addEventListener(t,()=>moved=true,{once:true,passive:true});
 const go=()=>moved||reveal(location.hash,'instant');
 go();addEventListener('load',()=>{go();document.fonts?.ready.then(go)});
}
let was;addEventListener('beforeprint',()=>{was=all.map(d=>d.open);all.forEach(d=>d.open=true)});
addEventListener('afterprint',()=>all.forEach((d,i)=>d.open=was[i]));
const bar=document.querySelector('.ctl i');
if(bar){const draw=()=>{const h=document.documentElement;bar.style.transform=`scaleX(${Math.min(1,scrollY/Math.max(1,h.scrollHeight-innerHeight))})`};addEventListener('scroll',draw,{passive:true});draw()}
// Длинные каталоги показываются частями. Сам поиск на странице скрывает карточки через hidden, здесь считаются только оставшиеся.
for(const list of document.querySelectorAll('[data-limit]')){
 const step=+list.dataset.limit,rows=[...list.querySelectorAll('article')],more=document.createElement('button');let limit=step;
 more.type='button';more.className='btn all';more.textContent='Показать ещё';list.after(more);
 const draw=()=>{let n=0;for(const r of rows)if(!r.hidden)r.classList.toggle('over',++n>limit);more.hidden=n<=limit};
 new MutationObserver(m=>{if(m.length){limit=step;draw()}}).observe(list,{subtree:true,attributes:true,attributeFilter:['hidden']});
 more.addEventListener('click',()=>{const next=rows.filter(r=>!r.hidden)[limit];limit+=step;draw();const a=next?.querySelector('a');a?.focus()});draw();
}
}
