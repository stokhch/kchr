// Правила игры для game.html: поле, ходы, усиления и препятствия. Рисования здесь нет, поэтому файл можно проверить в Node.
// Клетка поля: null (пусто или дыра) либо фишка {id, k, s, ice, stone}.
//   k — цвет (−1 у усилений и камней); stone — сколько ударов выдержит камень; ice — цветок вмёрз в лёд и не двигается.
//   s — усиление: h и v ветер (ряд, столбец), p тур Апсаты, t гроза, l солнце.
// Кроме усилений поле умеет удар нарта (fx n) и проделки соперника (curse).
// Время событий волны (t) — в миллисекундах от её начала: по нему страница показывает, как удар бежит по полю.
{
const POWERS='hvptl';
class Match3{
 // map: 8 строк, «.» цветок, «#» дыра, 1–3 камень, «i» цветок во льду. snow: слои снега под фишками.
 constructor({map,snow,set=[0,1,2,3],goal={},random=Math.random}={}){
  const n=this.n=8,m=(map||[]).join('')||'.'.repeat(n*n);
  Object.assign(this,{set,random,id:0});
  this.hole=[...m].map(c=>c==='#');this.snow=Array.from({length:n*n},(_,i)=>+((snow||[]).join('')[i]||0));
  this.top=Array.from({length:n},(_,x)=>{for(let y=0;y<n;y++)if(!this.hole[y*n+x])return y;return n});
  do{
   this.g=Array(n*n).fill(null);
   for(let i=0;i<n*n;i++){
    const c=m[i];if(c==='#')continue;
    if(+c){this.g[i]={id:++this.id,k:-1,s:'',stone:+c};continue}
    let tries=0;do this.g[i]=this.make(this.roll(),'',c==='i');while(this.lined(i)&&++tries<40);
   }
  }while(this.groups().length||!this.moves().length);
  const count=f=>this.g.filter(f).length;
  this.need={...goal};
  if(count(p=>p?.stone))this.need.stone=count(p=>p?.stone);
  if(count(p=>p?.ice))this.need.ice=count(p=>p?.ice);
  if(this.snow.some(Boolean))this.need.snow=this.snow.filter(Boolean).length;
 }
 get done(){return Object.values(this.need).every(v=>v<=0)}
 roll(){return this.set[Math.floor(this.random()*this.set.length)]}
 make(k,s='',ice=false){return{id:++this.id,k:s?-1:k,s,ice}}
 near(a,b){const n=this.n;return Math.abs(a%n-b%n)+Math.abs(Math.floor(a/n)-Math.floor(b/n))===1}
 free(i){const p=this.g[i];return!!p&&!p.stone&&!p.ice}
 color(x,y){const n=this.n;if(x<0||y<0||x>=n||y>=n)return-1;const p=this.g[y*n+x];return p&&!p.s&&!p.stone?p.k:-1}

 // Совпадения: ряды от трёх и квадраты два на два. Общие клетки одного цвета объединяют их в одну группу.
 groups(){
  const{n}=this,shapes=[];
  for(const across of[true,false])for(let a=0;a<n;a++)for(let b=0;b<n;){
   const at=j=>across?a*n+j:j*n+a,col=j=>across?this.color(j,a):this.color(a,j),k=col(b);let e=b+1;while(e<n&&col(e)===k)e++;
   if(k>=0&&e-b>2)shapes.push({k,kind:across?'row':'col',cells:Array.from({length:e-b},(_,i)=>at(b+i))});
   b=e;
  }
  for(let y=0;y<n-1;y++)for(let x=0;x<n-1;x++){const k=this.color(x,y);if(k>=0&&this.color(x+1,y)===k&&this.color(x,y+1)===k&&this.color(x+1,y+1)===k){const i=y*n+x;shapes.push({k,kind:'square',cells:[i,i+1,i+n,i+n+1]})}}
  const out=[];
  for(const s of shapes){
   const one={k:s.k,cells:new Set(s.cells),shapes:[s]};
   for(const o of out.filter(o=>o.k===s.k&&s.cells.some(c=>o.cells.has(c)))){o.cells.forEach(c=>one.cells.add(c));one.shapes.push(...o.shapes);out.splice(out.indexOf(o),1)}
   out.push(one);
  }
  return out.map(o=>({...o,cells:[...o.cells]}));
 }
 // Усиление, которое вырастает из группы: пять в ряд — солнце, угол или крест — гроза, четыре в ряд — ветер, квадрат — бабочка.
 gift(group,prefer=[]){
  const rows=group.shapes.filter(s=>s.kind==='row'),cols=group.shapes.filter(s=>s.kind==='col'),lines=[...rows,...cols];
  const long=lines.reduce((a,b)=>!a||b.cells.length>a.cells.length?b:a,null);
  let cross;for(const r of rows)for(const c of cols)cross??=r.cells.find(i=>c.cells.includes(i));
  const square=group.shapes.find(s=>s.kind==='square');
  const s=long?.cells.length>4?'l':cross!==undefined?'t':long?.cells.length===4?(long.kind==='row'?'h':'v'):square?'p':'';
  if(!s)return null;
  const ok=group.cells.filter(i=>!this.g[i].ice);
  const at=[...prefer,cross,long?.cells[long.cells.length>>1]].find(i=>ok.includes(i))??ok[0];
  return at===undefined?null:{at,s,from:group.cells};
 }
 lined(i){
  const x=i%this.n,y=(i-x)/this.n,k=this.color(x,y);if(k<0)return false;const same=(u,v)=>this.color(x+u,y+v)===k;
  const run=(u,v)=>{let c=0;while(same(u*(c+1),v*(c+1)))c++;return c};
  if(run(1,0)+run(-1,0)>1||run(0,1)+run(0,-1)>1)return true;
  return[-1,1].some(u=>[-1,1].some(v=>same(u,0)&&same(0,v)&&same(u,v)));
 }
 swapCells(a,b){[this.g[a],this.g[b]]=[this.g[b],this.g[a]]}
 legal(a,b){
  if(!this.near(a,b)||!this.free(a)||!this.free(b))return false;
  if(this.g[a].s||this.g[b].s)return true;
  this.swapCells(a,b);const ok=this.lined(a)||this.lined(b);this.swapCells(a,b);return ok;
 }
 // Все ходы парами [откуда, куда]; пара [i, i] значит нажатие на усиление.
 moves(){
  const{n}=this,out=[];
  for(let i=0;i<n*n;i++){if(this.g[i]?.s)out.push([i,i]);if(i%n<n-1&&this.legal(i,i+1))out.push([i,i+1]);if(i+n<n*n&&this.legal(i,i+n))out.push([i,i+n])}
  return out;
 }
 cells(f){return this.g.flatMap((p,i)=>p&&f(p,i)?[i]:[])}
 common(){const c={};for(const p of this.g)if(p&&p.k>=0&&!p.ice)c[p.k]=(c[p.k]||0)+1;return+(Object.keys(c).sort((a,b)=>c[b]-c[a])[0]??-1)}

 // Ход. Возвращает первую волну или null, если так нельзя. Остальные волны даёт next().
 swap(a,b){
  if(!this.legal(a,b))return null;this.swapCells(a,b);
  const A=this.g[b],B=this.g[a]; // A двигали, теперь она в клетке b
  if(A.s&&B.s)return this.combo(a,b,A,B);
  if(A.s||B.s){
   const at=A.s?b:a,other=A.s?B:A,p=this.g[at];
   if(p.s==='l')return this.burst([{i:at,t:0,color:other.k}]);
   const groups=this.groups();
   return this.burst([{i:at,t:0},...groups.flatMap(g=>g.cells.map(i=>({i,t:0,match:true})))],groups.map(g=>this.gift(g,[a,b])).filter(Boolean));
  }
  return this.next([b,a]);
 }
 tap(i){return this.g[i]?.s?this.burst([{i,t:0}]):null}
 // Помощники из сумки: кирка бьёт одну клетку, стрела ряд, сосулька столбец. Ход не тратится.
 tool(name,i){
  const{n}=this,x=i%n,y=(i-x)/n;
  const hits=name==='pick'?[{i,t:0}]:name==='arrow'?Array.from({length:n},(_,u)=>({i:y*n+u,t:u*35})):Array.from({length:n},(_,v)=>({i:v*n+x,t:v*35}));
  return this.burst(hits,[],name==='pick'?[]:[{type:name==='arrow'?'h':'v',at:name==='arrow'?y*n:x,t:0}]);
 }
 combo(a,b,A,B){
  const pair=[A.s,B.s].map(s=>s==='v'?'h':s).sort().join(''),hits=[{i:a,t:0},{i:b,t:0}],fx=[],{n}=this,x=b%n,y=(b-x)/n;
  const add=(s,i,t)=>this.blow(s,i,t,hits,fx),power=A.s==='l'||A.s==='p'?B.s:A.s;
  A.s=B.s='';
  if(pair==='ll'){fx.push({type:'l',at:b,t:0,to:this.cells(()=>true)});for(const i of this.all())hits.push({i,t:200+70*Math.max(Math.abs(i%n-x),Math.abs(Math.floor(i/n)-y))})}
  else if(pair.includes('l')){
   const to=this.cells(p=>p.k===this.common()&&!p.ice),grow=to.map(i=>[i,power==='h'||power==='v'?(this.random()<.5?'h':'v'):power]);
   for(const[i,s]of grow)this.g[i].s=s;
   fx.push({type:'l',at:b,t:0,to,grow});to.forEach((i,j)=>hits.push({i,t:620+j*70}));
  }
  else if(pair==='tt'){fx.push({type:'t',at:b,t:0,r:4});this.around(b,4).forEach(([i,d])=>hits.push({i,t:60*d}))}
  else if(pair==='ht')for(let d=-1;d<2;d++){if(y+d>=0&&y+d<n)add('h',(y+d)*n+x,60);if(x+d>=0&&x+d<n)add('v',y*n+x+d,60)}
  else if(pair==='hh'){add('h',b,0);add('v',b,0)}
  else{ // бабочка с кем-то: две бабочки дают три, остальных она уносит к цели
   const many=pair==='pp'?3:1;this.around(b,1,true).forEach(([i])=>hits.push({i,t:0}));
   for(let j=0;j<many;j++)hits.push({fly:b,t:j*120,carry:pair==='pp'?'':power});
  }
  return this.burst(hits,[],fx);
 }
 all(){return this.g.flatMap((p,i)=>p?[i]:[])}
 around(i,r,cross){const{n}=this,x=i%n,y=(i-x)/n,out=[];for(let v=Math.max(0,y-r);v<=Math.min(n-1,y+r);v++)for(let u=Math.max(0,x-r);u<=Math.min(n-1,x+r);u++){const d=Math.max(Math.abs(u-x),Math.abs(v-y));if(!cross||u===x||v===y)out.push([v*n+u,d])}return out}
 blow(s,i,t,hits,fx,color){
  const{n}=this,x=i%n,y=(i-x)/n;
  if(s==='h'||s==='v'){fx.push({type:s,at:i,t});for(let j=0;j<n;j++)hits.push(s==='h'?{i:y*n+j,t:t+35*Math.abs(j-x)}:{i:j*n+x,t:t+35*Math.abs(j-y)})}
  else if(s==='t'){fx.push({type:'t',at:i,t,r:2});for(const[j,d]of this.around(i,2))hits.push({i:j,t:t+50*d})}
  else if(s==='p'){for(const[j]of this.around(i,1,true))hits.push({i:j,t});hits.push({fly:i,t,carry:''})}
  else if(s==='l'){const k=color>=0?color:this.common(),to=this.cells(p=>p.k===k);fx.push({type:'l',at:i,t,to});to.forEach((j,m)=>hits.push({i:j,t:t+260+m*30}))}
 }
 // Куда лететь бабочке: сначала препятствия из задания, потом нужные цветы.
 aim(busy){
  let best=-1,at=-1;
  for(const i of this.all()){
   if(busy.has(i))continue;const p=this.g[i],{need}=this;
   const v=(p.stone&&need.stone>0?6:p.ice&&need.ice>0?6:this.snow[i]&&need.snow>0?5:p.k>=0&&need[p.k]>0?3:p.s?0:1)+this.random()*.9;
   if(v>best){best=v;at=i}
  }
  return at;
 }
 next(prefer=[]){
  const groups=this.groups();if(!groups.length)return null;
  return this.burst(groups.flatMap(g=>g.cells.map(i=>({i,t:0,match:true}))),groups.map(g=>this.gift(g,prefer)).filter(Boolean));
 }
 // Одна волна: удары по времени, затем падение.
 burst(hits,gifts=[],fx=[]){
  const{n,g,need}=this,gone=new Set(),aimed=new Set(),out={cleared:[],snow:[],stone:[],thaw:[],fx,born:[],end:0};
  const less=k=>{if(need[k]>0)need[k]--};
  while(hits.length){
   let m=0;for(let j=1;j<hits.length;j++)if(hits[j].t<hits[m].t)m=j;
   const h=hits.splice(m,1)[0],{t}=h;out.end=Math.max(out.end,t);
   if(h.fly!==undefined){const to=this.aim(new Set([...gone,...aimed]));if(to<0)continue;aimed.add(to);fx.push({type:'fly',at:h.fly,to,t,ms:560,carry:h.carry});hits.push({i:to,t:t+560,carry:h.carry});continue}
   const{i}=h;if(h.carry)this.blow(h.carry,i,t,hits,fx);
   if(h.match&&!h.side)for(const[j]of this.around(i,1,true))if(g[j]?.stone)hits.push({i:j,t,side:true});
   if(gone.has(i)||!g[i])continue;gone.add(i);const p=g[i];
   if(p.stone){p.stone--;out.stone.push({i,id:p.id,left:p.stone,t});if(!p.stone){g[i]=null;less('stone')}continue}
   if(p.ice){p.ice=false;less('ice');out.thaw.push({i,id:p.id,t});continue}
   if(this.snow[i]){this.snow[i]--;if(!this.snow[i])less('snow');out.snow.push({i,left:this.snow[i],t})}
   if(p.k>=0)less(p.k);out.cleared.push({i,id:p.id,k:p.k,s:p.s,t});
   if(p.s)this.blow(p.s,i,t,hits,fx,h.color);
   g[i]=null;
  }
  // Усиления, которые выросли из совпадений этой волны.
  for(const{at,s,from}of gifts)if(!g[at]){const p=g[at]=this.make(-1,s);out.born.push({i:at,id:p.id,s,from})}
  out.drops=this.fall();return out;
 }
 // Падение по тактам. Под камнем и льдом фишки соскальзывают сбоку. Возвращает путь каждой фишки: [клетка, такт].
 fall(){
  const{n,g}=this,way=new Map(),fresh=new Set();
  const go=(p,from,to,tick)=>{let w=way.get(p.id);if(!w)way.set(p.id,w=[[from,tick-1]]);if(w.at(-1)[1]<tick-1)w.push([w.at(-1)[0],tick-1]);w.push([to,tick])};
  const fed=(x,y)=>{for(let v=y-1;v>=this.top[x];v--){const i=v*n+x;if(this.hole[i])return false;const p=g[i];if(p)return this.free(i)}return true};
  for(let tick=1;tick<200;tick++){
   const moved=new Set();
   for(let y=n-1;y>=0;y--)for(let x=0;x<n;x++){
    const i=y*n+x;if(g[i]||this.hole[i])continue;
    if(y===this.top[x]){const p=g[i]=this.make(this.roll());fresh.add(p.id);go(p,i-n,i,tick);moved.add(p.id)}
    else if(y>0&&this.free(i-n)&&!moved.has(g[i-n].id)){const p=g[i]=g[i-n];g[i-n]=null;go(p,i-n,i,tick);moved.add(p.id)}
   }
   for(let y=n-1;y>0;y--)for(let x=0;x<n;x++){
    const i=y*n+x;if(g[i]||this.hole[i]||fed(x,y))continue;
    const side=(this.random()<.5?[-1,1]:[1,-1]).find(d=>{const u=x+d,j=i-n+d;return u>=0&&u<n&&this.free(j)&&!moved.has(g[j].id)&&(g[i+d]||this.hole[i+d])});
    if(side){const j=i-n+side,p=g[i]=g[j];g[j]=null;go(p,j,i,tick);moved.add(p.id)}
   }
   if(!moved.size)break;
  }
  return[...way].map(([id,path])=>({id,path,fresh:fresh.has(id)?g.find(p=>p?.id===id):null}));
 }
 // Усиление на случайный цветок: подарок в начале уровня и салют в конце.
 plant(s){const spots=this.cells(p=>!p.s&&!p.stone&&!p.ice);if(!spots.length)return null;const i=spots[Math.floor(this.random()*spots.length)];this.g[i].s=s;this.g[i].k=-1;return i}
 blast(){return this.burst(this.cells(p=>p.s).map((i,j)=>({i,t:j*90})))}
 // Нарт вышел из расколотого камня: бьёт свою клетку и восемь соседних.
 nart(i){return this.burst(this.around(i,1).map(([j,d])=>({i:j,t:d*70})),[],[{type:'n',at:i,t:0}])}
 // Проделка соперника: цветок превращается в камень или вмерзает в лёд. В задание это не добавляется.
 curse(kind){
  const spots=this.cells(p=>!p.s&&!p.stone&&!p.ice);if(spots.length<12)return null;
  const i=spots[Math.floor(this.random()*spots.length)];
  if(kind==='ice')this.g[i].ice=true;else this.g[i]={id:++this.id,k:-1,s:'',stone:1};
  return i;
 }
 // Ходов не осталось или надета папаха: свободные цветы меняются местами.
 shuffle(){
  const spots=this.cells(p=>!p.s&&!p.stone&&!p.ice);let tries=0;
  do{
   if(++tries>150)for(const i of spots)this.g[i].k=this.roll();
   for(let i=spots.length-1;i>0;i--)this.swapCells(spots[i],spots[Math.floor(this.random()*(i+1))]);
  }while(tries<600&&(this.groups().length||!this.moves().length));
 }
}
Match3.POWERS=POWERS;globalThis.Match3=Match3;
}
