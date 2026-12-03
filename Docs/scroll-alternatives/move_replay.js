const H='/Users/YOUR_NAME'; // 改成你的用户目录
const src=readFile(H+'/Documents/项目/airpointer/Sources/AirPointer/Session/Orientation.js').replaceAll('export ','');
const [dir]=arguments;
globalThis.noisyGyro=true;globalThis.twistAxis=[-0.26,-0.135,0.955];
const grip=JSON.parse(readFile(dir+'/closed-case-grip.json'));
const cal=JSON.parse(readFile(dir+'/closed-case-sensor-calibration.json'));
const M=new Function(src+'\nreturn {Orientation,Grip,norm};')();
const f=new M.Orientation({bias:cal.bias}),g=new M.Grip(grip);g.center=[1,0,0,0];
const rows=readFile(dir+'/motion-rows.csv').trim().split('\n').map(l=>l.split(',').map(Number));
let x=0,y=0,tw=0,prevT=null,sp=0,cur=null;const strokes=[];
for(const r of rows){
 if(!f.feed(r)||r[1]!==12)continue;
 const s=g.steps(f.q),t=r[2]*1e-6;const dt=prevT?t-prevT:0;prevT=t;if(dt<=0||Math.abs(s[0])>.5||Math.abs(s[1])>.5)continue;
 x+=s[0];y+=s[1];tw+=s[2];
 sp+=(Math.hypot(s[0],s[1])/dt-sp)*(1-Math.exp(-dt/0.05));
 if(sp>0.25){if(!cur)cur={t0:t,x0:x-s[0],y0:y-s[1],tw0:tw-s[2],pk:0};cur.pk=Math.max(cur.pk,sp);cur.t1=t;cur.x1=x;cur.y1=y;cur.tw1=tw;}
 else if(cur&&t-cur.t1>0.08){strokes.push(cur);cur=null;}
}
for(const c of strokes){const dx=c.x1-c.x0,dy=c.y1-c.y0;if(Math.hypot(dx,dy)<0.05)continue;
 const ang=Math.atan2(-dy,dx)*180/Math.PI;const dir=Math.abs(ang)<45?'右':ang>=45&&ang<135?'上':Math.abs(ang)>=135?'左':'下';
 print(c.t0.toFixed(2),dir,'dx',dx.toFixed(2),'dy',dy.toFixed(2),'角',ang.toFixed(0),'偏',(dir==='右'?ang:dir==='上'?ang-90:dir==='左'?(ang>0?ang-180:ang+180):ang+90).toFixed(0),'时',(c.t1-c.t0).toFixed(2),'峰',c.pk.toFixed(2),'拧',(c.tw1-c.tw0).toFixed(0));}
