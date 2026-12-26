// Живые сцены на обложках: костёр сказителей, пар над хычынами, бабочки, струны, туман, снег.
// Сцену задаёт атрибут data-scene у блока обложки. Файл подключает effects.js, если на странице есть сцена.
// Каждая сцена рисуется, только пока видна, и выключается кнопкой «Выключить анимацию».
{
const root=document.documentElement,calm=matchMedia('(prefers-reduced-motion:reduce)');
const on=()=>!calm.matches&&!root.classList.contains('fx-off');
const rnd=(a,b)=>a+Math.random()*(b-a),clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),many=(n,f)=>Array.from({length:Math.round(n)},(_,i)=>f(i));
const TAU=Math.PI*2;
// Мягкое пятно: одна заготовка вместо размытия в каждом кадре
const puff=color=>{
 const s=document.createElement('canvas');s.width=s.height=128;const g=s.getContext('2d'),r=g.createRadialGradient(64,64,0,64,64,64);
 for(const[k,a]of[[0,1],[.35,.62],[.7,.16],[1,0]])r.addColorStop(k,`rgba(${color},${a})`);
 g.fillStyle=r;g.fillRect(0,0,128,128);return s;
};

/* Снег над Домбаем и Архызом */
const snow=()=>{let flakes;return{
 size(w,h){flakes=many(Math.min(130,w*h/2600),()=>{const z=Math.random();return{x:rnd(0,w),y:rnd(0,h),z,r:.8+z*2.2,p:rnd(0,7)}})},
 draw(c,w,h,now,dt){
  c.fillStyle='#fff';
  for(const f of flakes){
   f.y+=(16+f.z*42)*dt;f.x+=(Math.sin(now/1400+f.p)*12+6)*dt;
   if(f.y>h+4){f.y=-4;f.x=rnd(0,w)}if(f.x>w+4)f.x=-4;
   c.globalAlpha=.4+f.z*.5;c.beginPath();c.arc(f.x,f.y,f.r,0,7);c.fill();
  }
 }}};

/* Туман плывёт по долине Теберды: пятна вытянуты и держатся нижних двух третей снимка */
const fog=()=>{const s=puff('244,248,250');let list;return{
 size(w,h){list=many(13,i=>({x:rnd(-.3,1.1),y:rnd(.42,.98),w:rnd(.3,.6),h:rnd(.16,.34),v:rnd(.006,.016),p:rnd(0,7),a:rnd(.45,.8)}))},
 draw(c,w,h,now,dt){for(const f of list){
  f.x+=f.v*dt;if(f.x>1.1)f.x=-f.w-.05;
  c.globalAlpha=f.a*(.75+.25*Math.sin(now/3800+f.p))*clamp((f.x+f.w)/.25)*clamp((1.1-f.x)/.25);
  c.drawImage(s,f.x*w,(f.y-f.h/2+Math.sin(now/6000+f.p)*.02)*h,f.w*w,f.h*h);
 }}}};

/* Пар над горячим хычыном */
const steam=()=>{const s=puff('255,255,255');let list,R;
 const one=k=>({t:k,x:rnd(-1,1),y:rnd(-.35,.35),v:rnd(.1,.16),p:rnd(0,7),r:rnd(.16,.3)});
 return{
 size(w,h){R=Math.min(w,h);list=many(20,i=>one(i/20))},
 draw(c,w,h,now,dt){list.forEach((q,i)=>{
  q.t+=q.v*dt;if(q.t>1){list[i]=one(0);return}
  const r=R*(q.r+q.t*.24),x=w*.385+q.x*R*.24+Math.sin(q.t*5+q.p+now/2600)*R*.05*(1+q.t),y=h*.5+q.y*R*.5-q.t*R*.5;
  c.globalAlpha=.42*Math.sin(Math.PI*q.t)**1.3;c.drawImage(s,x-r*.62,y-r,r*1.24,r*2);
 })}}};

/* Бабочки над лугом: порхают рывками, иногда складывают крылья и планируют */
const butterflies=()=>{let list;
 const wing=new Path2D('M0-.1C.25-.95 1.05-1.05 1.02-.5 1-.15.5.02.1.05Z M.08.05C.5.05.85.25.72.6.58.9.15.7 0 .15Z');
 return{
 size(w,h){list=[['#f3e6b0','#c9a94f'],['#c9dcec','#7e9fc0'],['#f4f1e8','#b9b3a0']].map(([a,b],i)=>({a,b,p:rnd(0,60),s:clamp(w*.024,8,15)*rnd(.85,1.15),cx:.3+i*.22,cy:.62-i*.1}))},
 draw(c,w,h,now){for(const q of list){
  const t=now/1000+q.p,at=t=>[w*(q.cx+.2*Math.sin(t*.31)+.07*Math.sin(t*.83+q.p)),h*(q.cy+.17*Math.sin(t*.43+q.p)+.035*Math.sin(t*2.3))];
  const[x,y]=at(t),[x2]=at(t+.1),glide=clamp(Math.sin(t*.7)*3-1.6),open=(.22+.78*Math.abs(Math.sin(t*9)))*(1-glide)+.8*glide;
  c.save();c.translate(x,y);c.rotate(clamp((x2-x)/6,-.6,.6)+.15);c.scale(q.s,q.s);c.lineWidth=.09;
  for(const m of[1,-1]){c.save();c.scale(m*open,1);c.fillStyle=q.a;c.strokeStyle=q.b;c.globalAlpha=.95;c.fill(wing);c.stroke(wing);c.restore()}
  c.strokeStyle='#4d463c';c.lineWidth=.15;c.lineCap='round';c.beginPath();c.moveTo(0,-.35);c.lineTo(0,.5);c.stroke();
  c.lineWidth=.05;c.beginPath();c.moveTo(0,-.35);c.quadraticCurveTo(-.1,-.7,-.3,-.8);c.moveTo(0,-.35);c.quadraticCurveTo(.1,-.7,.3,-.8);c.stroke();
  c.restore();
 }}}};

/* Струны: отзываются на курсор и палец, а изредка звучат сами */
const strings=host=>{let list,W,H,next=0,py=null;
 const pluck=(s,x,f)=>{s.x=clamp(x/W,.08,.92);s.a=clamp(f,2,H*.085);s.t=0};
 const move=e=>{
  const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
  if(x<0||x>r.width||!on()){py=null;return}
  if(e.type==='pointerdown')py=y-9;
  if(py!==null)for(const s of list)if((s.y-py)*(s.y-y)<=0&&py!==y)pluck(s,x,4+Math.abs(y-py)*.5);
  py=e.type==='pointerdown'?null:y;
 };
 let cv;
 return{
 size(w,h,canvas){W=w;H=h;if(!cv){cv=canvas;host.addEventListener('pointermove',move,{passive:true});host.addEventListener('pointerdown',move,{passive:true});host.addEventListener('pointerleave',()=>py=null)}
  list=many(5,i=>({y:h*(.2+i*.15),w:.9+i*.3,f:30-i*3.4,a:0,x:.5,t:9}))},
 draw(c,w,h,now,dt){
  if(now>next){if(next){const s=list[Math.random()*5|0];if(s.t>2)pluck(s,rnd(w*.25,w*.75),5)}next=now+rnd(1800,3600)}
  c.strokeStyle=getComputedStyle(cv).color;c.lineCap='round';
  for(const s of list){
   s.t+=dt;const a=s.a*Math.exp(-s.t*1.5);c.lineWidth=s.w;
   // Полупрозрачный след показывает размах, как у настоящей струны
   for(const[k,o]of a>.4?[[1,.3],[-1,.3],[Math.cos(s.t*s.f),1]]:[[0,1]]){
    c.globalAlpha=o;c.beginPath();c.moveTo(0,s.y);c.quadraticCurveTo(w*s.x,s.y+2*a*k,w,s.y);c.stroke();
   }
  }
 }}};

/* Ночь, Эльбрус, костёр и сказители в бурках */
const fire=()=>{
 const glow=puff('255,176,96'),still=document.createElement('canvas');let stars,sparks,fx,fy,u,star=null,nextStar=0;
 const spark=k=>({t:k,x:rnd(-.35,.35),v:rnd(.16,.34),p:rnd(0,7),h:rnd(2.2,5),r:rnd(.6,1.7)});
 const ridge=(g,w,h,pts,color)=>{g.fillStyle=color;g.beginPath();g.moveTo(0,h);for(const[x,y]of pts)g.lineTo(x*w,y*h);g.lineTo(w,h);g.fill()};
 // Человек в бурке и папахе, сидит лицом к огню; начало координат у земли
 const man=(g,x,y,s,m)=>{
  g.save();g.translate(x,y);g.scale(s*m,s);
  g.fillStyle='#1b2430';g.beginPath();g.moveTo(-.62,.06);g.bezierCurveTo(-.6,-.5,-.52,-.98,-.36,-1.12);g.quadraticCurveTo(-.05,-1.26,.26,-1.1);g.bezierCurveTo(.42,-.8,.62,-.4,.74,.06);g.closePath();g.fill();
  g.beginPath();g.arc(.02,-1.34,.19,0,TAU);g.fill();
  g.beginPath();g.moveTo(-.25,-1.4);g.lineTo(-.29,-1.7);g.quadraticCurveTo(0,-1.84,.29,-1.7);g.lineTo(.25,-1.4);g.closePath();g.fill();
  // отсвет костра по краю бурки
  g.strokeStyle='#e2a56f';g.globalAlpha=.75;g.lineWidth=.05;g.lineCap='round';g.beginPath();g.moveTo(.27,-1.08);g.bezierCurveTo(.42,-.8,.62,-.4,.72,0);g.moveTo(.205,-1.33);g.quadraticCurveTo(.2,-1.24,.13,-1.18);g.stroke();
  g.restore();
 };
 return{
 size(w,h,cv,d){
  u=clamp(Math.min(w*.12,h*.17),24,64);fx=w*.5;fy=h*.87;
  stars=many(clamp(w*h/2600,40,120),()=>({x:rnd(0,w),y:h*.6*Math.random()**1.3,r:rnd(.5,1.4),p:rnd(0,7),v:rnd(.5,1.6)}));
  sparks=many(26,i=>spark(i/26));
  still.width=w*d;still.height=h*d;const g=still.getContext('2d');g.setTransform(d,0,0,d,0,0);
  const sky=g.createLinearGradient(0,0,0,h*.8);for(const[k,v]of[[0,'#263852'],[.55,'#4d6884'],[1,'#a3a7ab']])sky.addColorStop(k,v);g.fillStyle=sky;g.fillRect(0,0,w,h);
  // двуглавый Эльбрус со снегом, ближе тёмные хребты
  ridge(g,w,h,[[0,.66],[.12,.6],[.22,.54],[.32,.44],[.39,.36],[.44,.335],[.48,.36],[.52,.385],[.56,.36],[.605,.325],[.65,.35],[.72,.44],[.82,.53],[.92,.58],[1,.63]],'#bccbd8');
  ridge(g,w,h,[[0,.68],[.14,.62],[.24,.6],[.31,.53],[.36,.56],[.41,.5],[.47,.56],[.53,.52],[.6,.57],[.66,.51],[.72,.57],[.8,.58],[.9,.63],[1,.66]],'#7489a0');
  ridge(g,w,h,[[0,.6],[.08,.63],[.17,.7],[.27,.68],[.38,.74],[.5,.71],[.62,.75],[.74,.68],[.84,.66],[.93,.6],[1,.57]],'#455a70');
  g.fillStyle='#26333f';g.beginPath();g.moveTo(0,h*.83);g.quadraticCurveTo(w*.5,h*.76,w,h*.83);g.lineTo(w,h);g.lineTo(0,h);g.fill();
 },
 draw(c,w,h,now,dt){
  c.globalAlpha=1;c.drawImage(still,0,0,w,h);
  c.fillStyle='#fff';for(const s of stars){c.globalAlpha=(.45+.45*Math.sin(now/1000*s.v+s.p))*clamp((h*.62-s.y)/(h*.25));if(s.y>h*.3&&Math.abs(s.x/w-.52)<.24)continue;c.beginPath();c.arc(s.x,s.y,s.r,0,7);c.fill()}
  if(!nextStar)nextStar=now+3000;
  if(!star&&now>nextStar)star={t:0,x:rnd(.15,.7)*w,y:rnd(.04,.16)*h};
  if(star){star.t+=dt/1.1;const L=w*.3,k=star.t,x=star.x+L*k,y=star.y+L*.32*k;
   const g=c.createLinearGradient(x-L*.3,y-L*.096,x,y);g.addColorStop(0,'#fff0');g.addColorStop(1,'#fff');c.globalAlpha=Math.sin(Math.PI*clamp(k));c.strokeStyle=g;c.lineWidth=1.6;c.beginPath();c.moveTo(x-L*.3,y-L*.096);c.lineTo(x,y);c.stroke();
   if(k>=1){star=null;nextStar=now+rnd(7e3,14e3)}}
  const f=1+.07*Math.sin(now/90)+.05*Math.sin(now/53+1)+.05*Math.sin(now/310);
  c.globalAlpha=.5*f;c.drawImage(glow,fx-u*4.4*f,fy-u*3.3*f,u*8.8*f,u*5.4*f);
  c.globalAlpha=1;for(const[x,y,s,m]of[[-3.15,-.05,.86,1],[-1.95,.12,1,1],[1.9,.1,1,-1],[3.05,-.08,.84,-1]])man(c,fx+x*u,fy+y*u,u*s,m);
  // пламя: три вложенных языка, вершина качается
  for(const[W,H,col,q]of[[.52,1.5,'#d9814a',0],[.37,1.08,'#efb25f',2],[.2,.66,'#fbe7ae',4]]){
   const top=H*u*f*(1+.08*Math.sin(now/120+q)),sw=u*.16*Math.sin(now/260+q)+u*.07*Math.sin(now/97+q),b=W*u;
   c.fillStyle=col;c.globalAlpha=.92;c.beginPath();c.moveTo(fx-b*.7,fy);c.bezierCurveTo(fx-b*1.25,fy-top*.42,fx-b*.2+sw*.3,fy-top*.52,fx+sw,fy-top);c.bezierCurveTo(fx+b*.35+sw*.5,fy-top*.6,fx+b*1.25,fy-top*.4,fx+b*.7,fy);c.closePath();c.fill();
  }
  c.globalAlpha=1;c.strokeStyle='#33261f';c.lineWidth=u*.15;c.lineCap='round';c.beginPath();c.moveTo(fx-u*.6,fy+u*.1);c.lineTo(fx+u*.5,fy-u*.08);c.moveTo(fx+u*.6,fy+u*.1);c.lineTo(fx-u*.5,fy-u*.08);c.stroke();
  c.fillStyle='#ffd08a';sparks.forEach((s,i)=>{s.t+=s.v*dt;if(s.t>1){sparks[i]=spark(0);return}
   c.globalAlpha=(1-s.t)*clamp(s.t*8);c.beginPath();c.arc(fx+u*(s.x+Math.sin(s.t*6+s.p)*.5*s.t),fy-u*(.6+s.h*s.t),s.r*(1-s.t*.5),0,7);c.fill()});
 }}};

const scenes={snow,fog,steam,butterflies,strings,fire};
const start=(fig,name)=>{
 const cv=document.createElement('canvas'),c=cv.getContext('2d'),scene=scenes[name](fig);
 cv.className='fx-scene fx-'+name;cv.setAttribute('aria-hidden','true');fig.classList.add('fx-stage');fig.append(cv);
 let w=0,h=0,d=1,visible=false,raf=0,last=0;
 const size=()=>{
  // Снег и туман ложатся только на фото, без подписи под ним; остальные сцены занимают размер из effects.css
  if(name==='snow'||name==='fog'){const i=fig.querySelector('img');if(!i?.clientWidth||!i.clientHeight)return;cv.style.cssText=`left:${i.offsetLeft}px;top:${i.offsetTop}px;width:${i.clientWidth}px;height:${i.clientHeight}px`}
  const W=cv.clientWidth,H=cv.clientHeight;if(!W||!H||W===w&&H===h)return;
  w=W;h=H;d=Math.min(devicePixelRatio||1,2);cv.width=w*d;cv.height=h*d;scene.size(w,h,cv,d);
 };
 const draw=now=>{
  raf=0;if(!visible||document.hidden||!on()||!w)return;
  const dt=Math.min(50,now-last)/1000;last=now;
  c.setTransform(d,0,0,d,0,0);c.globalAlpha=1;c.clearRect(0,0,w,h);scene.draw(c,w,h,now,dt);raf=requestAnimationFrame(draw);
 };
 const wake=()=>{size();if(!raf&&visible&&on()){last=performance.now();raf=requestAnimationFrame(draw)}};
 new ResizeObserver(wake).observe(fig);
 new IntersectionObserver(l=>{visible=l.at(-1).isIntersecting;wake()}).observe(fig);
 document.addEventListener('visibilitychange',wake);document.addEventListener('fx',wake);calm.addEventListener('change',wake);
};
for(const fig of document.querySelectorAll('[data-scene]'))if(scenes[fig.dataset.scene])start(fig,fig.dataset.scene);
}
