// Эффекты портала: появление при прокрутке, бегущие числа, растущие полосы, блик на плитках, снег над горами.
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

// Снег идёт, только пока фото на экране и вкладка открыта.
for(const id of['g-dombay','g-arkhyz']){
 const fig=document.querySelector(`#${id} .ghero .gphoto`);if(!fig)continue;
 const cv=document.createElement('canvas'),c=cv.getContext('2d');cv.className='fx-snow';cv.setAttribute('aria-hidden','true');
 fig.classList.add('fx-snowy');fig.append(cv);
 let w=0,h=0,flakes=[],visible=false,raf=0,last=0;
 const size=()=>{
  const img=fig.querySelector('img');if(!img?.clientWidth||!img.clientHeight)return;
  const d=Math.min(devicePixelRatio||1,1.5);w=img.clientWidth;h=img.clientHeight;
  cv.style.cssText=`left:${img.offsetLeft}px;top:${img.offsetTop}px;width:${w}px;height:${h}px`;cv.width=w*d;cv.height=h*d;c.setTransform(d,0,0,d,0,0);
  flakes=Array.from({length:Math.min(130,Math.round(w*h/2600))},()=>{const z=Math.random();return{x:Math.random()*w,y:Math.random()*h,z,r:.8+z*2.2,p:Math.random()*7}});
 };
 const draw=now=>{
  raf=0;if(!visible||document.hidden||!on())return;
  const dt=Math.min(50,now-last)/1000;last=now;c.clearRect(0,0,w,h);c.fillStyle='#fff';
  for(const f of flakes){
   f.y+=(16+f.z*42)*dt;f.x+=(Math.sin(now/1400+f.p)*12+6)*dt;
   if(f.y>h+4){f.y=-4;f.x=Math.random()*w}if(f.x>w+4)f.x=-4;
   c.globalAlpha=.4+f.z*.5;c.beginPath();c.arc(f.x,f.y,f.r,0,7);c.fill();
  }
  raf=requestAnimationFrame(draw);
 };
 const wake=()=>{if(!raf&&visible&&on()){last=performance.now();raf=requestAnimationFrame(draw)}};
 new ResizeObserver(()=>{size();wake()}).observe(fig);
 new IntersectionObserver(l=>{visible=l.at(-1).isIntersecting;wake()}).observe(fig);
 document.addEventListener('visibilitychange',wake);document.addEventListener('fx',wake);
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
