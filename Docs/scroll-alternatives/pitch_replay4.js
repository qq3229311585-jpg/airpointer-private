const H='/Users/YOUR_NAME'; // 改成你的用户目录
const src=readFile(H+'/Documents/项目/airpointer/Sources/AirPointer/Session/Orientation.js').replaceAll('export ','');
const [dir,t0s,t1s]=arguments;const t0=+t0s,t1=+t1s;
globalThis.noisyGyro=true;globalThis.twistAxis=[-0.26,-0.135,0.955];
const grip=JSON.parse(readFile(H+'/Library/Application Support/AirPointer/closed-case-grip.json'));
const cal=JSON.parse(readFile(H+'/Library/Application Support/AirPointer/closed-case-sensor-calibration.json'));
const M=new Function(src+'\nreturn {Orientation,Grip,norm};')();
const f=new M.Orientation({bias:cal.bias}),g=new M.Grip(grip);g.center=[1,0,0,0];
const upDeg=M.norm(g.up)*360/Math.PI;
const U=M.unit||((a)=>{const n=M.norm(a);return a.map(x=>x/n)});
const cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dt3=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const P3=U(globalThis.twistAxis),side=U(cr(U(g.up),P3));const ref=Math.sign(dt3(side,U(g.gravity)));let lp=null,flip=1;const flips=[];
const rows=readFile(dir+'/motion-rows.csv').trim().split('\n').map(l=>l.split(',').map(Number));
// port of ClosedCaseRatchetScroll
const P={K:15,W0:150,W1:300,MINOUT:12,ON:50,MIN:6,FORGET:3,REV:200,REVB:300,RR:1.5,RG:1.3,DIR:180};let goPks=[];
let rate=0,D=0,prevRole=null,prevPk=0,goPk=0,cur=0,ang=0,pk=0,role='go',quiet=0;
let prevT=null,stroke=null;const out=[];
for(const r of rows){
 if(!f.feed(r)||r[1]!==12)continue;
 const s=g.steps(f.q),t=r[2]*1e-6;const dt=prevT?t-prevT:0;prevT=t;
 if(t<t0||t>t1||dt<=0)continue;
 const av=f.accel.vector;lp=lp?lp.map((x,i)=>x+(av[i]-x)*(1-Math.exp(-dt/0.3))):[...av];
 const k=dt3(side,U(lp));if(Math.abs(k)>0.3){const nf=Math.sign(k)*ref;if(nf!==flip){flips.push(t.toFixed(1)+':'+nf);flip=nf;}}
 const step=s[1]*upDeg*flip;
 rate+=(1-Math.exp(-dt/0.03))*(step/dt-rate);
 const sg=Math.abs(rate)>P.ON?(rate>0?1:-1):0;
 quiet=sg===0?quiet+dt:0;if(quiet>P.FORGET){D=0;prevRole=null;goPks=[];goPk=0;}
 if(sg!==cur){
  if(cur!==0){ if(Math.abs(ang)>=P.MIN){prevRole=role==='cand'?'back':role;prevPk=pk;if(role==='go'){goPks.push(pk);if(goPks.length>3)goPks.shift();goPk=Math.max(...goPks);}}
    out.push({t0:stroke,t1:t,dir:cur,ang,pk,role0:stroke_role,role,px:strokePx,D});}
  cur=sg;ang=0;pk=0;stroke=t;strokePx=0;
  if(sg!==0){role=(D===0||sg===D)?'go':(prevRole==='back'?'cand':'back');stroke_role=role;}
 }
 if(cur===0)continue;
 ang+=step;pk=Math.max(pk,Math.abs(rate));
 if(role==='cand'&&Math.abs(rate)>=Math.max(P.REV,P.RR*prevPk))role='go';
 if(role==='back'&&Math.abs(rate)>=Math.max(P.REVB,P.RG*goPk))role='go';
 if(role!=='go')continue;
 if(Math.abs(ang)>=P.MIN&&pk>=P.DIR)D=cur;
 if(step*cur<=0||Math.abs(ang)<P.MINOUT)continue;
 strokePx+=P.K*step*Math.min(1,Math.max(0,(Math.abs(rate)-P.W0)/(P.W1-P.W0)));
}
var strokePx,stroke_role;
print('ref',ref,'flips',flips.join(' '));
for(const o of out)if(Math.abs(o.ang)>=3||Math.abs(o.px)>=1)print(o.t0.toFixed(2),'-',o.t1.toFixed(2),'dir',o.dir>0?'下':'上','角',o.ang.toFixed(0),'峰',o.pk.toFixed(0),'起',o.role0,'终',o.role,'px',o.px.toFixed(0),'D',o.D);
