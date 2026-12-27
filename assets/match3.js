// Правила игры «три в ряд» для game.html. Здесь только поле и ходы, без рисования, поэтому файл можно проверить в Node.
// Фишка: {id, k, s}. k — номер вида, s — усиление: '' нет, 'h' и 'v' ветер, 'b' костёр, 'sun' солнце (вида не имеет, k = -1).
{
class Match3{
 constructor({size=8,kinds=6,snow='',random=Math.random}={}){
  Object.assign(this,{n:size,kinds,random,id:0});
  this.snow=Array.from({length:size*size},(_,i)=>+(snow[i]||0));
  do{
   this.g=[];
   for(let i=0;i<size*size;i++){
    const x=i%size,ban=new Set();
    if(x>1&&this.g[i-1].k===this.g[i-2].k)ban.add(this.g[i-1].k);
    if(i>=2*size&&this.g[i-size].k===this.g[i-2*size].k)ban.add(this.g[i-size].k);
    let k;do k=this.roll();while(ban.has(k));
    this.g.push(this.make(k));
   }
  }while(!this.moves().length);
 }
 roll(){return Math.floor(this.random()*this.kinds)}
 make(k,s=''){return{id:++this.id,k,s}}
 near(a,b){const n=this.n;return a!==b&&Math.abs(a%n-b%n)+Math.abs(Math.floor(a/n)-Math.floor(b/n))===1}

 // Ряды из трёх и больше. Пересекающиеся ряды одного вида складываются в одну группу.
 groups(){
  const{n,g}=this,runs=[];
  for(const across of[true,false])for(let a=0;a<n;a++){
   const at=b=>across?a*n+b:b*n+a;
   for(let b=0;b<n;){
    const k=g[at(b)].k;let e=b+1;while(e<n&&g[at(e)].k===k)e++;
    if(k>=0&&e-b>2)runs.push({k,across,cells:Array.from({length:e-b},(_,i)=>at(b+i))});
    b=e;
   }
  }
  const out=[];
  for(const r of runs){
   const hit=out.filter(o=>o.k===r.k&&o.cells.some(c=>r.cells.includes(c)));
   const one={k:r.k,cells:new Set(r.cells),runs:[r]};
   for(const o of hit){o.cells.forEach(c=>one.cells.add(c));one.runs.push(...o.runs);out.splice(out.indexOf(o),1)}
   one.cells=[...one.cells];out.push(one);
  }
  return out;
 }
 // Что вырастает из группы и в какой клетке.
 gift(group,prefer=[]){
  const long=group.runs.reduce((a,b)=>b.cells.length>a.cells.length?b:a),turn=group.runs.some(r=>r.across)&&group.runs.some(r=>!r.across);
  const s=long.cells.length>4?'sun':turn?'b':long.cells.length===4?(long.across?'h':'v'):'';
  if(!s)return null;
  const cross=group.cells.find(c=>group.runs.filter(r=>r.cells.includes(c)).length>1);
  const at=prefer.find(c=>group.cells.includes(c))??(s==='b'?cross:undefined)??long.cells[long.cells.length>>1];
  return{at,s,k:s==='sun'?-1:group.k};
 }
 swapCells(a,b){[this.g[a],this.g[b]]=[this.g[b],this.g[a]]}
 power(a,b){const A=this.g[a],B=this.g[b];return A.s==='sun'||B.s==='sun'||!!(A.s&&B.s)}
 legal(a,b){
  if(!this.near(a,b))return false;if(this.power(a,b))return true;
  this.swapCells(a,b);const ok=this.lined(a)||this.lined(b);this.swapCells(a,b);return ok;
 }
 lined(i){
  const{n,g}=this,k=g[i].k,x=i%n,y=(i-x)/n;if(k<0)return false;
  const run=(dx,dy)=>{let c=0,u=x+dx,v=y+dy;while(u>=0&&v>=0&&u<n&&v<n&&g[v*n+u].k===k){c++;u+=dx;v+=dy}return c};
  return run(1,0)+run(-1,0)>1||run(0,1)+run(0,-1)>1;
 }
 moves(){
  const{n}=this,out=[];
  for(let i=0;i<n*n;i++){if(i%n<n-1&&this.legal(i,i+1))out.push([i,i+1]);if(i+n<n*n&&this.legal(i,i+n))out.push([i,i+n])}
  return out;
 }
 row(i){const{n}=this,y=Math.floor(i/n);return Array.from({length:n},(_,x)=>y*n+x)}
 col(i){const{n}=this;return Array.from({length:n},(_,y)=>y*n+i%n)}
 area(i,r){const{n}=this,x=i%n,y=(i-x)/n,out=[];for(let v=y-r;v<=y+r;v++)for(let u=x-r;u<=x+r;u++)if(u>=0&&v>=0&&u<n&&v<n)out.push(v*n+u);return out}
 all(k){return this.g.flatMap((p,i)=>p.k===k?[i]:[])}
 common(){const c=Array(this.kinds).fill(0);for(const p of this.g)if(p.k>=0)c[p.k]++;return c.indexOf(Math.max(...c))}

 // Ход. Возвращает null, если так ходить нельзя, иначе первую волну; следующие даёт next().
 swap(a,b){
  if(!this.legal(a,b))return null;
  const power=this.power(a,b);this.swapCells(a,b);
  if(!power)return this.next([b,a]);
  const A=this.g[b],B=this.g[a],fx=[],{n}=this;let cells=[a,b]; // A та фишка, которую двигали, теперь она в клетке b
  const sunny=[A,B].filter(p=>p.s==='sun').length;
  if(sunny===2){cells=this.g.map((_,i)=>i);fx.push({type:'sun',at:b,to:cells})}
  else if(sunny){
   const sun=A.s==='sun'?b:a,other=this.g[sun===a?b:a],to=this.all(other.k),s=other.s;
   if(s)for(const i of to)if(!this.g[i].s)this.g[i].s=s==='b'?'b':this.random()<.5?'h':'v';
   fx.push({type:'sun',at:sun,to,grow:s?to.map(i=>[i,this.g[i].s]):null});cells=[sun,...to];this.g[sun].s='';
   return this.burst(cells,[],fx);
  }else{
   const bombs=[A,B].filter(p=>p.s==='b').length;
   if(bombs===2){cells=this.area(b,2);fx.push({type:'b',at:b,r:2})}
   else if(bombs)for(const i of this.area(b,1)){
    if(i%n===b%n){cells.push(...this.row(i));fx.push({type:'h',at:i})}
    if(Math.floor(i/n)===Math.floor(b/n)){cells.push(...this.col(i));fx.push({type:'v',at:i})}
   }else{cells.push(...this.row(b),...this.col(b));fx.push({type:'h',at:b},{type:'v',at:b})}
  }
  A.s=B.s='';
  return this.burst(cells,[],fx);
 }
 // Следующая волна: null, когда на поле больше нечему совпасть.
 next(prefer=[]){
  const groups=this.groups();if(!groups.length)return null;
  return this.burst(groups.flatMap(g=>g.cells),groups.map(g=>this.gift(g,prefer)).filter(Boolean));
 }
 // Убирает клетки, запускает попавшие под удар усиления, роняет фишки и досыпает новые.
 burst(cells,gifts=[],fx=[]){
  const{n,g}=this,gone=new Set(),queue=[...cells];
  while(queue.length){
   const i=queue.shift();if(gone.has(i))continue;gone.add(i);const{s}=g[i];
   if(s==='h'||s==='v'){fx.push({type:s,at:i});queue.push(...(s==='h'?this.row(i):this.col(i)))}
   else if(s==='b'){fx.push({type:'b',at:i,r:1});queue.push(...this.area(i,1))}
   else if(s==='sun'){const to=this.all(this.common());fx.push({type:'sun',at:i,to});queue.push(...to)}
  }
  const cleared=[...gone].map(i=>({i,id:g[i].id,k:g[i].k})),melted=cleared.map(c=>c.i).filter(i=>this.snow[i]>0);
  for(const i of melted)this.snow[i]--;
  for(const i of gone)g[i]=null;
  const born=gifts.map(({at,s,k})=>{g[at]=this.make(k,s);return{i:at,...g[at]}});
  const falls=[],fresh=[];
  for(let x=0;x<n;x++){
   let to=n-1;
   for(let y=n-1;y>=0;y--){const p=g[y*n+x];if(!p)continue;if(y!==to){g[to*n+x]=p;g[y*n+x]=null;falls.push({id:p.id,from:y*n+x,to:to*n+x,rows:to-y})}to--}
   const rows=to+1;for(;to>=0;to--){const p=g[to*n+x]=this.make(this.roll());fresh.push({...p,to:to*n+x,rows})}
  }
  return{cleared,melted,born,falls,fresh,fx};
 }
 // Салют после победы: count обычных фишек становятся ветром. Возвращает [клетка, усиление].
 salute(count){
  const plain=this.g.flatMap((p,i)=>p.s?[]:[i]);
  for(let i=plain.length-1;i>0;i--){const j=Math.floor(this.random()*(i+1));[plain[i],plain[j]]=[plain[j],plain[i]]}
  return plain.slice(0,count).map(i=>[i,this.g[i].s=this.random()<.5?'h':'v']);
 }
 charged(){return this.g.flatMap((p,i)=>p.s?[i]:[])}
 // Ходов не осталось: фишки меняются местами, усиления сохраняются.
 shuffle(){
  let tries=0;
  do{
   if(++tries>200){for(const p of this.g)if(!p.s)p.k=this.roll()}
   for(let i=this.g.length-1;i>0;i--)this.swapCells(i,Math.floor(this.random()*(i+1)));
  }while(this.groups().length||!this.moves().length);
 }
}
globalThis.Match3=Match3;
}
