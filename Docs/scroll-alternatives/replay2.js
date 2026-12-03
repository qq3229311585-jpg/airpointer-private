const H='/Users/YOUR_NAME'; // 改成你的用户目录
const rd=p=>readFile(p);
const src=rd(H+'/Documents/项目/airpointer/Sources/AirPointer/Session/Orientation.js').replaceAll('export ','');
const [dir,t0s,t1s]=arguments;const t0=+t0s,t1=+t1s;
globalThis.noisyGyro=true;globalThis.twistAxis=[-0.26,-0.135,0.955];
const grip=JSON.parse(rd(H+'/Library/Application Support/AirPointer/closed-case-grip.json'));
const cal=JSON.parse(rd(H+'/Library/Application Support/AirPointer/closed-case-sensor-calibration.json'));
const M=new Function(src+'\nreturn {Orientation,Grip,rotation,multiply,inverse,rotate,dot,cross,norm,unit};')();
const f=new M.Orientation({bias:cal.bias}),g=new M.Grip(grip);g.center=[1,0,0,0];
const rows=rd(dir+'/motion-rows.csv').trim().split('\n').map(l=>l.split(',').map(Number));

const TAU=+(arguments[4]||1.2);
const jolts=readFile('/private/tmp/claude-501/s/910072745431/scratchpad/ana/jolts.txt').split(',').map(Number).sort((a,b)=>a-b);
let total=0,base=null,out=0,prevT=null,log=[],lastDir=0,quietSince=null,freezeUntil=-1,hist=[],ji=0;
for(const r of rows){
  const ok=f.feed(r);if(!ok||r[1]!==12)continue;
  const s=g.steps(f.q),t=r[2]*1e-6;
  if(t<t0||t>t1){prevT=t;continue;}
  const dt=prevT?t-prevT:0;prevT=t;
  // jolt detected ~20ms after it happens
  while(ji<jolts.length&&jolts[ji]+0.02<=t){const tj=jolts[ji++];if(tj<t0)continue;
    for(const h of hist)if(h[0]>=tj-0.08){total-=h[1];h[1]=0}
    freezeUntil=tj+0.3;}
  if(!(Math.abs(s[2])<45))continue;
  if(t<freezeUntil){hist.push([t,0]);}else{total+=s[2];hist.push([t,s[2]]);}
  while(hist.length&&t-hist[0][0]>0.2)hist.shift();
  if(base===null)base=total;
  let rel=total-base,pps=0;
  if(lastDir!==0&&Math.sign(rel)===-lastDir){base=total;rel=0;}
  if(Math.abs(rel)<8){quietSince??=t;if(t-quietSince>0.5)lastDir=0;}else quietSince=null;
  if(Math.abs(rel)>=8){const e=Math.abs(rel)-8;pps=Math.min(4000,20*e+1.5*e*e)*Math.sign(rel);out+=pps*dt;lastDir=Math.sign(rel);}
  base+=(total-base)*(1-Math.exp(-dt/TAU));
  log.push([t,total,rel,pps,out,0]);
}
for(let i=0;i<log.length;i+=Number(arguments[3]||25)){const [t,a,b,c,d]=log[i];print(t.toFixed(2),'rel',b.toFixed(1),'pps',c.toFixed(0),'out',d.toFixed(0));}
