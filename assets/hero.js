// Живой первый экран главной: облака, лепестки, орёл, небо по времени суток и глубина при прокрутке.
// Работает только при включённой анимации (кнопка в подвале, см. effects.js) и только пока экран виден.
{
const post=document.querySelector('.poster'),photo=post?.querySelector('figure img');
const root=document.documentElement,calm=matchMedia('(prefers-reduced-motion:reduce)');
const on=()=>!calm.matches&&!root.classList.contains('fx-off');
const el=(tag,cls,parent)=>{const e=document.createElement(tag);if(cls)e.className=cls;parent?.append(e);return e};
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),rnd=(a,b)=>a+Math.random()*(b-a);

// Высота солнца над Эльбрусом в градусах и признак утра. Точности в полградуса для цвета неба хватает.
const sun=date=>{
 const R=Math.PI/180,d=date/864e5-10957.5,g=(357.528+.9856003*d)*R,l=(280.46+.9856474*d+1.915*Math.sin(g)+.02*Math.sin(2*g))*R,e=23.44*R;
 const ra=Math.atan2(Math.cos(e)*Math.sin(l),Math.cos(l)),dec=Math.asin(Math.sin(e)*Math.sin(l)),lat=43.35*R;
 const hour=((18.697374558+24.06570982441908*d)*15+42.44)*R-ra;
 return{alt:Math.asin(Math.sin(lat)*Math.sin(dec)+Math.cos(lat)*Math.cos(dec)*Math.cos(hour))/R,morning:Math.sin(hour)<0};
};
// Для просмотра любого времени суток: index.html?sky=dawn|day|dusk|night
const fixed={dawn:{alt:1,morning:true},day:{alt:40},dusk:{alt:0},night:{alt:-30}}[new URLSearchParams(location.search).get('sky')];

const start=()=>{
 const sky=el('div','hs hs-sky'),dawn=el('div','hs-dawn',sky),dusk=el('div','hs-dusk',sky),night=el('div','hs-night',sky);
 const meadow=el('div','hs hs-meadow'),air=el('canvas','hs hs-air'),tint=el('div','hs hs-tint');
 for(const e of[sky,meadow,air,tint])e.setAttribute('aria-hidden','true');
 // номер облака, высота, ширина (доли ширины фото), время пролёта в секундах, начальное место, плотность
 for(const[n,y,w,d,at,o]of[[3,.012,.26,300,.30,.75],[1,.052,.115,210,.27,.95],[2,.03,.085,250,.62,.9],[1,.075,.09,230,.8,.9],[2,.065,.12,190,.02,.95],[3,.045,.2,270,.9,.6]]){
  const c=el('img','',sky);c.alt='';c.src=`assets/images/hero_cloud${n}.webp`;c.style.opacity=o;
  for(const[k,v]of[['--y',`calc(var(--t) + var(--w)*${y})`],['--c',w*100+'%'],['--d',d+'s'],['--at',-d*at+'s']])c.style.setProperty(k,v);
 }
 const copy=el('img','',meadow);copy.alt='';copy.src=photo.currentSrc||photo.src;
 photo.parentElement.after(sky,meadow,air,tint);

 let level=0; // насколько сейчас ночь
 const light=()=>{
  const{alt,morning}=fixed||sun(Date.now()),glow=clamp((alt+10)/5)*clamp((9-alt)/6);
  level=clamp((-2-alt)/7);
  dawn.style.opacity=morning?glow:0;dusk.style.opacity=morning?0:glow;night.style.opacity=level;
  const warm=morning?[255,226,222]:[255,205,172],cold=[166,186,242];
  tint.style.backgroundColor=`rgb(${warm.map((w,i)=>{const c=255+(w-255)*glow;return Math.round(c+(cold[i]-c)*level)})})`;
  tint.style.display=glow||level?'':'none';
 };
 light();setInterval(light,6e4);

 const stars=[el('canvas','',night),el('canvas','',night)],c=air.getContext('2d');
 let W=0,H=0,top=0,photoW=0,petals=[],bird=null,nextBird=0,visible=false,raf=0,last=0;
 const petal=first=>{const z=Math.random();return{z,x:first?rnd(0,W):rnd(-W*.25,W*.9),y:rnd(top+photoW*.25,H),r:3.8+z*5.2,a:rnd(0,7),flip:rnd(0,7),spin:rnd(1.2,3),lift:rnd(9,24),p:rnd(0,7),life:first?rnd(0,9):0,max:rnd(9,16),color:['#ffdf2e','#fff08a','#ffcf1a'][Math.random()*3|0]}};
 const size=()=>{
  W=post.clientWidth;H=post.clientHeight;if(!W)return;
  photoW=sky.offsetWidth;top=sky.offsetHeight-photoW*320/2172;
  const d=Math.min(devicePixelRatio||1,1.5);air.width=W*d;air.height=H*d;c.setTransform(d,0,0,d,0,0);
  petals=Array.from({length:clamp(Math.round(W*(H-top-photoW*.25)/17000),16,46)},()=>petal(true));
  stars.forEach((s,i)=>{
   s.width=photoW;s.height=sky.offsetHeight;const g=s.getContext('2d');g.fillStyle='#fff';
   for(let n=photoW*s.height/(i?5200:2600);n>0;n--){g.globalAlpha=rnd(.35,1);g.beginPath();g.arc(rnd(0,photoW),s.height*Math.random()**1.4,rnd(.5,i?1.7:1.2),0,7);g.fill()}
  });
 };

 // Орёл, вид сверху, клюв смотрит вправо; размах крыльев равен 2
 const body=new Path2D('M.36 0C.34-.05.26-.06.18-.06L-.2-.055-.46-.15-.5 0-.46.15-.2.055.18.06C.26.06.34.05.36 0Z');
 const wing=new Path2D('M.15 .04C.22.22.22.42.12.7L.05 1.04.02.86-.04 1.05-.06.86-.12 1-.12.8-.18.9C-.17.6-.2.3-.13.04Z');
 const eagle=(now,dt)=>{
  if(!bird){if(now<nextBird||level>.6)return;bird={t:0,side:Math.random()<.5?1:-1}}
  bird.t+=dt/34;const t=bird.t;
  if(t>=1){bird=null;nextBird=now+rnd(25e3,45e3);return}
  // прилетает из-за края, делает три круга над вершинами и улетает
  const at=t=>{const u=t*2-1,far=u*u*u*(W*.5+90),k=clamp((1-Math.abs(u))*3),r=clamp(W*.17,64,200)*k*k*(3-2*k),f=t*Math.PI*6;return[W/2+bird.side*(far+r*Math.sin(f)),top+photoW*.05-r*.3*Math.cos(f)-Math.abs(u)**3*30]};
  const[x,y]=at(t),[x2,y2]=at(t+.002),dir=Math.atan2((y2-y)/.45,x2-x),near=1+clamp((y-top-photoW*.05)/140,-.25,.25);
  const beat=Math.sin(now/1000*.9)>.72?Math.sin(now/95)*.22:0,span=clamp(W*.022,17,31)*near;
  c.save();c.translate(x,y);c.scale(span,span*.7);c.rotate(dir);c.fillStyle='#2b1d14';c.globalAlpha=.92;c.fill(body);
  for(const s of[1,-1]){c.save();c.scale(1,s*(1-Math.abs(beat)));c.rotate(beat*.3);c.fill(wing);c.restore()}
  c.restore();
 };
 const draw=now=>{
  raf=0;if(!visible||document.hidden||!on())return;
  const dt=Math.min(50,now-last)/1000;last=now;c.clearRect(0,0,W,H);
  const wind=26+14*Math.sin(now/5200)+8*Math.sin(now/1900);
  petals.forEach((p,i)=>{
   p.life+=dt;p.x+=wind*(.6+p.z)*dt;p.y+=(Math.sin(now/900+p.p)*16-p.lift)*dt;p.a+=dt*.7;p.flip+=dt*p.spin;
   if(p.life>p.max||p.x>W+12){petals[i]=petal();return}
   c.save();c.translate(p.x,p.y);c.rotate(p.a);c.scale(Math.abs(Math.cos(p.flip))*.6+.4,1);
   c.globalAlpha=clamp(p.life/1.2)*clamp((p.max-p.life)/2)*clamp((p.y-top-photoW*.19)/30);
   c.fillStyle=p.color;c.beginPath();c.moveTo(0,p.r);c.bezierCurveTo(-p.r*1.25,p.r*.2,-p.r*.8,-p.r,0,-p.r*.7);c.bezierCurveTo(p.r*.8,-p.r,p.r*1.25,p.r*.2,0,p.r);c.fill();
   c.fillStyle='#d98f0055';c.beginPath();c.ellipse(0,p.r*.45,p.r*.28,p.r*.5,0,0,7);c.fill();c.restore();
  });
  eagle(now,dt);raf=requestAnimationFrame(draw);
 };
 const wake=()=>{post.classList.toggle('hs-rest',!visible||!on());if(!raf&&visible&&on()){last=performance.now();raf=requestAnimationFrame(draw)}};
 nextBird=performance.now()+3500;
 let shift=-1;const scroll=()=>{const s=on()?clamp(scrollY,0,post.offsetHeight):0;if(visible&&s!==shift)post.style.setProperty('--s',(shift=s)+'px')};
 addEventListener('scroll',scroll,{passive:true});
 let was='';new ResizeObserver(()=>{const now=post.clientWidth+'x'+post.clientHeight;if(now!==was&&on()){was=now;size()}wake()}).observe(post);
 new IntersectionObserver(l=>{visible=l.at(-1).isIntersecting;scroll();wake()}).observe(post);
 document.addEventListener('visibilitychange',()=>{light();wake()});
 document.addEventListener('fx',()=>{if(on())size();shift=-1;scroll();wake()});
 calm.addEventListener('change',()=>{if(on())size();shift=-1;scroll();wake()});
 post.classList.add('hs-on');
};
// Слои появляются вместе, когда маска неба и копия фото готовы; если они не загрузились, остаётся фото.
if(photo){
 const mask=new Image();mask.src='assets/images/hero_sky.webp';
 Promise.all([mask.decode(),photo.decode()]).then(start).catch(()=>{});
}
}
