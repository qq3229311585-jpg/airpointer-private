// Raw body-to-reference orientation for the closed-case pointer, and the grip that maps it onto the screen.
export const dot=(a,b)=>a.reduce((sum,x,i)=>sum+x*b[i],0);
export const norm=a=>Math.sqrt(dot(a,a));
export const unit=a=>a.map(x=>x/norm(a));
export const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export const inverse=q=>[q[0],-q[1],-q[2],-q[3]];
export function multiply(a,b){return [
 a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],
 a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],
 a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1],
 a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]];}
export const rotate=(q,v)=>multiply(multiply(q,[0,...v]),inverse(q)).slice(1);
export function rotation(q){
 if(q[0]<0)q=q.map(x=>-x);
 const n=norm(q.slice(1));return n<1e-10?[0,0,0]:q.slice(1).map(x=>x*2*Math.atan2(n,q[0])/n);
}

// Still stretches measure the gyro's resting offset. The first, before any offset is known, allows a
// hand-held hold; later ones keep a warm sensor's offset current, so they must be steadier.
const firstStill={span:1.2,gyro:.8,accel:.03},steadyStill={span:1.8,gyro:.35,accel:.015};
// 普通款 AirPods 的陀螺仪静止噪声约 0.7~1.1°/s，steadyStill 的 0.35°/s 永远达不到，零点会一直不更新、随温度漂走
// （用户录制数据：99 秒内原标准触发 0 次，这组 37 次）。1.2 秒均值的精度仍约 0.07°/s。由 Swift 设置 noisyGyro。
const noisySteady={span:1.2,gyro:1.4,accel:.025};

export class Orientation {
 // A saved offset barely moves between connections, so it is used in any pose without a wait.
 constructor(seed=null){
  const valid=a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite);
  this.seed=seed&&valid(seed.bias)&&norm(seed.bias)<5?{bias:[...seed.bias]}:null;
  this.measured=0;this.reset();
 }
 reset(){
  this.q=[1,0,0,0];this.bias=[0,0,0];this.accel=null;this.referenceGravity=null;
  this.last={};this.window=[];this.ready=false;this.seedUsed=false;this.generation=(this.generation||0)+1;
 }
 settling(){
  const span=firstStill.span;
  if(this.ready)return {seconds:span,span,progress:1,message:'Ready'};
  if(this.window.length<2)return {seconds:0,span,progress:0,message:'Set the case down'};
  const mean=key=>[0,1,2].map(i=>this.window.reduce((sum,x)=>sum+x[key][i],0)/this.window.length);
  const bias=mean('vector'),gravity=mean('g');
  const spread=(key,center)=>Math.sqrt(this.window.reduce((sum,x)=>sum+norm(x[key].map((v,i)=>v-center[i]))**2,0)/this.window.length);
  const stable=spread('vector',bias)<=firstStill.gyro&&spread('g',gravity)<=firstStill.accel;
  const seconds=stable?Math.min(span,(this.window.at(-1).stamp-this.window[0].stamp)*1e-6):0;
  return {seconds,span,progress:seconds/span,message:stable?'Keep it still':'Movement detected — keep it still'};
 }
 // The mean of a still stretch is the gyro's resting offset; any movement starts the stretch over.
 still(stamp,vector,g,magnitude,limits){
  if(magnitude<.85||magnitude>1.15||norm(vector)>5){this.window=[];return null;}
  this.window.push({stamp,vector,g});
  while(this.window.length>1&&stamp-this.window[0].stamp>(limits.span+.4)*1e6)this.window.shift();
  if(stamp-this.window[0].stamp<limits.span*1e6)return null;
  const mean=key=>[0,1,2].map(i=>this.window.reduce((s,x)=>s+x[key][i],0)/this.window.length);
  const bias=mean('vector'),gravity=mean('g');
  const spread=(key,center)=>Math.sqrt(this.window.reduce((s,x)=>s+norm(x[key].map((v,i)=>v-center[i]))**2,0)/this.window.length);
  if(spread('vector',bias)>limits.gyro||spread('g',gravity)>limits.accel)return null;
  this.window=[];return {bias,gravity};
 }
 feed(row){
  const [,service,stamp,host,...raw]=row;
  if(![11,12].includes(service)||!Number.isFinite(stamp)||stamp<=0||
     !Number.isFinite(host)||raw.length!==3||!raw.every(Number.isFinite))return false;
  const previous=this.last[service];if(previous&&stamp<=previous.stamp)return false;
  const dt=previous?(stamp-previous.stamp)*1e-6:0;
  // A drop under two seconds holds the last pose rather than integrating across it; a longer one starts over.
  if(previous&&dt>.2){if(this.ready&&dt<2)this.last[service]={stamp,host};else this.reset();return false;}
  this.last[service]={stamp,host};
  const vector=raw.map(x=>x*1e-5);
  if(service===11){this.accel={vector,stamp};return false;}
  if(!this.accel||Math.abs(stamp-this.accel.stamp)>100000)return false;
  const g=this.accel.vector, magnitude=norm(g);
  if(!this.ready){
   // The reference pose comes from the first calm sample, so the wait is only for a first offset.
   if(this.seed&&magnitude>.95&&magnitude<1.05&&norm(vector.map((v,i)=>v-this.seed.bias[i]))<20){
    this.bias=[...this.seed.bias];this.referenceGravity=unit(g);this.ready=true;this.seedUsed=true;this.window=[];return true;
   }
   const still=this.still(stamp,vector,g,magnitude,firstStill);
   if(!still)return false;
   this.bias=still.bias;this.referenceGravity=unit(still.gravity);this.seed={bias:still.bias};this.measured++;this.ready=true;
   return true;
  }
  // A steadier stretch moves the offset halfway, at most 0.1°/s, so a slow steady turn can't pass for it.
  const noisy=globalThis.noisyGyro===true;
  const still=this.still(stamp,vector,g,magnitude,noisy?noisySteady:steadyStill);
  if(still){
   const step=still.bias.map((x,i)=>x-this.bias[i]),k=Math.min(.5,(noisy?.2:.1)/Math.max(norm(step),1e-9));
   this.bias=this.bias.map((x,i)=>x+step[i]*k);this.seed={bias:[...this.bias]};this.measured++;
  }
  if(dt<=0)return false;
  const omega=vector.map((x,i)=>(x-this.bias[i])*Math.PI/180);
  const advance=rate=>{
   const speed=norm(rate),angle=speed*dt;
   const delta=speed<1e-10?[1,0,0,0]:[Math.cos(angle/2),...rate.map(x=>x/speed*Math.sin(angle/2))];
   this.q=unit(multiply(this.q,delta));
  };
  advance(omega);
  if(magnitude>.85&&magnitude<1.15){
   const expected=rotate(inverse(this.q),this.referenceGravity);
   const correction=cross(unit(g),expected);
   advance(correction.map(x=>x*.5));
  }
  return true;
 }
}

export class Grip {
 // Edges saved from an earlier calibration still hold in the case's own frame, so after a reconnect
 // only the center is new. Gravity in that frame tells whether the case is held the same way.
 constructor(saved=null){
  this.center=null;this.right=null;this.up=null;this.gravity=null;
  const valid=(a,low,high)=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite)&&norm(a)>=low&&norm(a)<=high;
  const edge=a=>valid(a,5*Math.PI/180,80*Math.PI/180);
  if(saved&&edge(saved.right)&&edge(saved.up)&&valid(saved.gravity,.99,1.01)&&
     Math.abs(dot(saved.right,saved.up)/(norm(saved.right)*norm(saved.up)))<=.88){
   this.right=[...saved.right];this.up=[...saved.up];this.gravity=[...saved.gravity];
  }
 }
 get edges(){return this.right&&this.up&&this.gravity?{right:this.right,up:this.up,gravity:this.gravity}:null;}
 relative(q){return rotation(multiply(inverse(this.center),q));}
 setCenter(q,gravity=null){this.center=[...q];this.right=this.up=null;this.gravity=gravity?unit(rotate(inverse(q),gravity)):null;}
 // A new center for saved edges. False when the case is held differently, and the edges need aiming again.
 // A connection that points by itself asks to keep them; Recalibrate is there if the aim is off.
 recenter(q,gravity,keep=false){
  const held=unit(rotate(inverse(q),gravity)),kept=this.edges&&(keep||dot(held,this.gravity)>=Math.cos(35*Math.PI/180));
  this.center=[...q];if(!kept){this.right=this.up=null;this.gravity=held;}
  return !!kept;
 }
 setAxis(name,q){
  if(!this.center)throw Error('Set the center first.');
  const axis=this.relative(q),degrees=norm(axis)*180/Math.PI;
  if(degrees<5||degrees>80)throw Error('Aim about 10–30° away from center, then try again.');
  const other=name==='right'?this.up:this.right;
  if(other&&Math.abs(dot(axis,other)/(norm(axis)*norm(other)))>.88)
   throw Error('Aim in a different direction. Return to center, then aim toward the top.');
  this[name]=axis;
 }
 // 拧转轴：用户自然“拧盒子”时实际绕的轴（耳机坐标系）。实测与“往上指”轴只差约 50°，并不垂直于左右/上下两轴，
 // 所以由 Swift 通过 globalThis.twistAxis 给出实测值；没有时退回两轴的叉积。
 twistAxis(){
  const g=globalThis.twistAxis;
  if(Array.isArray(g)&&g.length===3&&g.every(Number.isFinite)&&norm(g)>.5)return unit(g);
  const f=cross(this.right,this.up);return norm(f)<1e-9?null:unit(f);
 }
 // 把相对转动精确拆成 x·右轴 + y·上轴 + c·拧转轴（三轴不必互相垂直）。纯上下指时 c≈0，纯拧时 x、y≈0。
 decompose(q){
  if(!this.center||!this.right||!this.up)return null;
  const t=this.twistAxis();if(!t)return null;
  const v=this.relative(q),a=this.right,b=this.up,det=dot(a,cross(b,t));
  if(Math.abs(det)<1e-9)return null;
  return [dot(v,cross(b,t))/det,dot(a,cross(v,t))/det,dot(a,cross(b,v))/det];
 }
 // 这一帧比上一帧多拧了多少度：把两帧之间的转动增量（盒子自身坐标系）拆成 右/上/拧 三份，只取拧的那份。
 // 只用增量、不和校准姿态比，所以与躺着、坐着、平放等姿势无关。
 // 同时给出指向增量 [右, 上]（与 free 同单位：0.5 = 校准时指到屏幕边），供普通款相对移动使用，同样与姿势无关。
 steps(q){
  const t=this.twistAxis(),prev=this.lastQ;this.lastQ=[...q];
  if(!t||!this.right||!this.up||!prev)return [0,0,0];
  const d=rotation(multiply(inverse(prev),q)),a=this.right,b=this.up,det=dot(a,cross(b,t));
  if(Math.abs(det)<1e-9)return [0,0,0];
  return [dot(d,cross(b,t))/det/2,-dot(a,cross(d,t))/det/2,dot(a,cross(b,d))/det*180/Math.PI];
 }
 // 上下挥滚动的方向随手心朝上/朝下翻转（2026-12-04 用户录制：手心朝下时方向整个反了）。
 // 前向轴≈拧转轴，侧轴=上下指向轴×前向轴；比较侧轴在重力里的朝向与校准时是否同号。返回 1 / -1，看不出来（侧轴接近水平）时 0。
 pitchSign(g){
  const t=this.twistAxis();if(!t||!this.up||!this.gravity||!g||norm(g)<.5)return 0;
  const side=unit(cross(unit(this.up),t)),ref=dot(side,this.gravity),k=dot(side,unit(g));
  if(Math.abs(k)<.3||Math.abs(ref)<.1)return 0;
  return Math.sign(k)*Math.sign(ref);
 }
 // 拧了多少度，用来像旋钮一样滚动页面。
 twist(q){const p=this.decompose(q);return p?p[2]*180/Math.PI:null;}
 // 不截断的指向值：普通款的相对移动模式需要超出校准范围的转动量；扣掉拧转分量，拧盒子时光标不乱跑。
 free(q){
  const p=this.decompose(q);if(!p)return null;
  return [.5+p[0]/2,.5-p[1]/2];
 }
 point(q){
  if(!this.center||!this.right||!this.up)return null;
  const v=this.relative(q),r=this.right,u=this.up,rr=dot(r,r),uu=dot(u,u),ru=dot(r,u),d=rr*uu-ru*ru;
  const x=(dot(v,r)*uu-dot(v,u)*ru)/d,y=(dot(v,u)*rr-dot(v,r)*ru)/d;
  return [Math.max(0,Math.min(1,.5+x/2)),Math.max(0,Math.min(1,.5-y/2))];
 }
}
