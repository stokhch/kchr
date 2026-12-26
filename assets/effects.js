// Эффекты портала: появление при прокрутке, бегущие числа, растущие полосы, блик на плитках, прорисовка узора, подъём на Эльбрус.
// Содержимое скрывается только этим скриптом и только ниже экрана, поэтому без него страница видна целиком.
{
const root=document.documentElement,calm=matchMedia('(prefers-reduced-motion:reduce)'),quiet=document.body.classList.contains('quiet');
let saved;try{saved=localStorage.getItem('fx')}catch(e){}
if(saved==='off')root.classList.add('fx-off');
const on=()=>!calm.matches&&!root.classList.contains('fx-off');
const ease='cubic-bezier(.2,.7,.2,1)';

// Числа набегают от нуля. Годы, диапазоны и даты не трогаем: промежуточные значения были бы бессмыслицей.
const count=el=>{
 const text=el.textContent,m=text.match(/\d[\d\s\u00a0\u202f]*(?:,\d+)?/g);
 if(el.children.length||m?.length!==1||/[–—./:-]/.test(text))return;
 const raw=m[0].trim(),end=parseFloat(raw.replace(/\s/g,'').replace(',','.')),dec=(raw.split(',')[1]||'').length;
 if(!end||(/^\d{4}$/.test(raw)&&end>=1000&&end<2100))return;
 const gap=raw.match(/\s/)?.[0]||'',t0=performance.now(),width=el.getBoundingClientRect().width;
 if(getComputedStyle(el).display!=='inline')el.style.minWidth=width+'px';
 const step=now=>{
  const k=Math.min(1,(now-t0)/1100);
  if(k===1||!on()){el.textContent=text;el.style.minWidth='';return}
  let[a,b]=(end*(1-(1-k)**3)).toFixed(dec).split('.');
  if(gap)a=a.replace(/\B(?=(\d{3})+$)/g,gap);
  el.textContent=text.replace(raw,()=>b?a+','+b:a);requestAnimationFrame(step);
 };
 requestAnimationFrame(step);
};

const BLOCKS='.tile,.epochs a,.card,.kind,.poem,.duo>div,.steps li,.facts>div,.keys>*,.belts li,.nums li,.abc li,.tamgas li,.gcard,.tl li,.toponyms>div,.ch .head .no,.ch .gist,.ch .quote';
const PHOTOS='.shot,.body figure,.who,.duo-pic figure,.gphoto,.phrow figure';
const NUMBERS='.facts dt,.keys b,.num .big,.gfacts b,.grow b';
const BARS='.bars i,.bar .fl';
const show=(el,delay)=>{
 const wait=el.classList.contains('fx-wait');el.classList.remove('fx-wait');
 if(!on())return;
 const go=(frames,duration,more)=>el.animate(frames,{duration,delay,easing:ease,fill:'backwards',...more});
 if(quiet){if(wait)go([{opacity:0},{opacity:1}],900);return}
 if(el.matches(BARS)){go([{transform:'scaleX(0)',transformOrigin:'0 50%'},{transform:'none',transformOrigin:'0 50%'}],1100);return}
 if(el.matches(NUMBERS)){count(el);return}
 if(!wait)return;
 if(el.matches('.no'))go([{opacity:0,translate:'-40px 0'},{opacity:1,translate:'0 0'}],700);
 else if(el.matches(PHOTOS))go([{opacity:0,clipPath:'inset(12% 6% 12% 6% round 14px)'},{opacity:1,clipPath:'inset(0 0 0 0 round 0px)'}],900);
 else go([{opacity:0,translate:'0 30px'},{opacity:1,translate:'0 0'}],650);
 if(el.matches('.felt'))go([{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0 0 0)'}],1300,{delay:delay+250,pseudoElement:'::after'});
};
const seen=new IntersectionObserver(list=>{
 // Соседи появляются друг за другом, но последний в большой сетке не ждёт дольше трети секунды.
 let i=0;for(const e of list)if(e.isIntersecting){seen.unobserve(e.target);show(e.target,Math.min(i++*60,320))}
});
const waiting=()=>document.querySelectorAll('.fx-wait').forEach(el=>el.classList.remove('fx-wait'));
if(on()){
 const todo=[];
 for(const el of document.querySelectorAll([BLOCKS,PHOTOS,NUMBERS,BARS].join())){
  const block=el.matches(BLOCKS+','+PHOTOS);
  if(block&&el.parentElement.closest(BLOCKS+','+PHOTOS)||el.closest('.cover'))continue;
  todo.push([el,block&&el.getBoundingClientRect()]);
 }
 for(const[el,r]of todo){
  // Всё, что уже на экране, остаётся на месте, иначе страница мигнула бы при загрузке.
  if(r&&(r.top>innerHeight||!r.height))el.classList.add('fx-wait');
  seen.observe(el);
 }
}

if(matchMedia('(hover:hover)').matches&&!quiet)document.addEventListener('pointermove',e=>{
 const t=e.target.closest?.('.tile');if(!t||!on())return;
 const r=t.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height,k=Math.min(1,320/r.width)*7;
 for(const[n,v]of[['--mx',x*100+'%'],['--my',y*100+'%'],['--ry',(x-.5)*k+'deg'],['--rx',(.5-y)*k+'deg']])t.style.setProperty(n,v);
},{passive:true});

// Сцены на обложках и снег лежат в отдельном файле: он нужен не всем страницам.
for(const[id,scene]of[['g-dombay','snow'],['g-arkhyz','snow'],['g-teberda','fog']]){const f=document.querySelector(`#${id} .ghero .gphoto`);if(f)f.dataset.scene=scene}
if(document.querySelector('[data-scene]')){const s=document.createElement('script');s.src='assets/scenes.js';document.head.append(s)}

const svg=(tag,attrs,parent)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const k in attrs)e.setAttribute(k,attrs[k]);parent?.append(e);return e};

// Узор на обложке прорисовывается линией. Рисунок тот же, что в --horn (portal.css); потом его сменяет обычный фон.
if(on()&&!quiet)for(const panel of document.querySelectorAll('.orn-panel:not([data-scene])')){
 const tile=parseFloat(getComputedStyle(panel,'::after').maskSize)||200,s=svg('svg',{class:'fx-horn','aria-hidden':'true'});
 const p=svg('pattern',{id:'fx-horn',width:tile,height:tile,patternUnits:'userSpaceOnUse',viewBox:'0 0 200 200'},svg('defs',{},s));
 const half=['M100 78V62C100 30 70 14 48 24C24 35 24 68 46 74C64 78 74 58 60 50','M100 62C100 30 130 14 152 24C176 35 176 68 154 74C136 78 126 58 140 50'];
 for(const turn of[0,180])for(const d of half)svg('path',{d,pathLength:1,transform:`rotate(${turn} 100 100)`},p);
 for(const d of['M100 78L122 100L100 122L78 100Z','M0 78L22 100L0 122','M200 78L178 100L200 122'])svg('path',{d,pathLength:1},p);
 svg('circle',{cx:100,cy:100,r:5},p);svg('rect',{width:'100%',height:'100%',fill:'url(#fx-horn)'},s);
 panel.classList.add('fx-drawing');panel.append(s);
 setTimeout(()=>{panel.classList.remove('fx-drawing');s.remove()},3000);
}

// Подъём на Эльбрус: чем дальше прочитана статья, тем выше путник. На вершине появляется флажок.
const ctl=!quiet&&document.querySelector('.ctl .in');
if(ctl){
 const s=svg('svg',{class:'fx-climb',viewBox:'0 0 128 36','aria-hidden':'true'}),way='M3 33L16 28L22 30L36 21L43 24L58 14L64 16L76 7Q82 13 87 11L98 5';
 svg('path',{class:'far',d:way+'L108 14L114 20L125 32'},s);const done=svg('path',{class:'done',d:way,pathLength:1},s);
 const flag=svg('path',{class:'flag',d:'M98 5V-5L106-2L98 1'},s),dot=svg('circle',{r:3.4},s);
 ctl.querySelector('.toc')?.after(s);const len=done.getTotalLength();let ask=0;
 const climb=()=>{
  ask=0;const k=Math.min(1,Math.max(0,scrollY/Math.max(1,root.scrollHeight-innerHeight))),p=done.getPointAtLength(len*k);
  done.style.strokeDashoffset=1-k;dot.setAttribute('cx',p.x);dot.setAttribute('cy',p.y);flag.classList.toggle('up',k>.985);
 };
 const plan=()=>ask||=requestAnimationFrame(climb);
 addEventListener('scroll',plan,{passive:true});addEventListener('resize',plan);document.addEventListener('toggle',plan,true);climb();
}

const foot=document.querySelector('.foot,footer .wrap');
if(foot){
 const b=document.createElement('button');b.type='button';b.className='fx-switch';
 const label=()=>b.textContent=root.classList.contains('fx-off')?'Включить анимацию':'Выключить анимацию';
 b.addEventListener('click',()=>{
  const off=root.classList.toggle('fx-off');try{localStorage.setItem('fx',off?'off':'on')}catch(e){}
  if(off)waiting();label();document.dispatchEvent(new Event('fx'));
 });
 label();foot.append(b);
}
calm.addEventListener('change',()=>{if(calm.matches)waiting()});
}
