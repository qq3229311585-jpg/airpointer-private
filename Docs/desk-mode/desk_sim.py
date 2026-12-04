import csv,glob,sys,numpy as np
DESK_G=np.array([0.92,-0.005,0.39]);DESK_G/=np.linalg.norm(DESK_G)
e1=np.cross(DESK_G,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(DESK_G,e1)
def ang(d):r=np.radians(d);return np.cos(r)*e1+np.sin(r)*e2
RIGHT=ang(-75);DOWN=ang(15)   # 桌面上“往右推”“往后拉”在盒子坐标里的方向（12-04 录制）
K=150.0
import os;LIFT_A=float(os.environ.get('LA','0.8'));LIFT_T=float(os.environ.get('LT','8'));VERB=os.environ.get('V')=='1'  # 像素/厘米（算出的厘米）
def run(d,verbose=False):
    R=[r for r in csv.reader(open(d+'/motion-rows.csv')) if len(r)==7]
    rows=sorted([(int(r[2])*1e-6,int(r[1]),np.array([int(v)*1e-5 for v in r[4:]])) for r in R if r[1] in('11','12')],key=lambda x:x[0])
    lastref=None;vh=[];mode='air';hist=[];w=np.zeros(3);aref=None;v=np.zeros(3);cur=np.zeros(2);stroke=None;tilt=[];lift_t=None;prev=None
    out=[];modes=[]
    for t,s,x in rows:
        if s==12: w=x;continue
        dt=0 if prev is None else min(0.02,t-prev);prev=t
        hist.append((t,x));
        while hist and t-hist[0][0]>0.4: hist.pop(0)
        H=np.array([h[1] for h in hist]);recent=H[-25:]
        quiet=len(recent)>=20 and np.linalg.norm(recent.std(0))<0.012 and np.linalg.norm(w)<10
        g=x/np.linalg.norm(x)
        wn=np.linalg.norm(w)
        if mode in('air','lifted'):
            m=H.mean(0);a_ok=np.degrees(np.arccos(np.clip(m@DESK_G/np.linalg.norm(m),-1,1)))<10
            r25=H[-25:];m25=r25.mean(0);ok25=np.degrees(np.arccos(np.clip(m25@DESK_G/np.linalg.norm(m25),-1,1)))<12
            # 放回桌面：不等静止。平放时重力在盒子里的方向和上次在桌上时一样，直接沿用上次的 aref。
            r8=H[-8:].mean(0);ok8=lastref is not None and np.degrees(np.arccos(np.clip(r8@lastref/np.linalg.norm(r8)/np.linalg.norm(lastref),-1,1)))<6
            tvq=w-(w@DESK_G)*DESK_G
            back=mode=='lifted' and len(H)>=8 and ok8 and np.linalg.norm(tvq)<20 and abs(np.linalg.norm(r8)-1)<0.06
            if back or (len(H)>=70 and t-hist[0][0]>=0.35 and a_ok and np.linalg.norm(H.std(0))<0.006):
                m=lastref.copy() if back else m
                mode='desk';aref=m.copy();lastref=aref.copy();v[:]=0;stroke=None;tilt=[];modes.append((t,'desk'))
            elif mode=='lifted' and t-lift_t>1.5: mode='air';modes.append((t,'air'))
            continue
        # desk
        tv=w-(w@aref/np.linalg.norm(aref))*aref/np.linalg.norm(aref)   # 绕水平轴的转动=倾斜
        tilt.append((t,np.linalg.norm(tv)*dt));
        while tilt and t-tilt[0][0]>0.3: tilt.pop(0)
        an=np.linalg.norm(H[-10:],axis=1).mean()
        if an<LIFT_A or sum(q[1] for q in tilt)>LIFT_T:
            if VERB: print('   lift at',round(t,2),'|a|=%.2f'%np.linalg.norm(x),'tilt=%.1f'%sum(q[1] for q in tilt))
            if stroke is not None:
                # 推完直接抬起：退回到 0.08 秒前（抬起动作开始前）的状态，用那时的速度做去漂移修正后结束这一推
                old=[q for q in vh if q[0]<=t-0.08]
                if old:
                    tq,vq,pxq=old[-1];cur+=pxq-stroke['px'];stroke['px']=pxq.copy()
                    T=tq-stroke['t0'];corr=-vq*T/2*100;c=np.array([corr@RIGHT,corr@DOWN])*K;cur+=c;stroke['px']+=c
                    out.append((stroke['t0'],T,stroke['px'].copy()))
            mode='lifted';lift_t=t;v[:]=0;stroke=None;vh=[];modes.append((t,'lifted'));continue
        if quiet:
            if stroke is not None:
                T=t-stroke['t0'];corr=-v*T/2*100   # 线性去漂移的修正（cm）
                c=np.array([corr@RIGHT,corr@DOWN])*K;cur+=c;stroke['px']+=c
                out.append((stroke['t0'],T,stroke['px'].copy()));stroke=None
            v[:]=0;aref+= (x-aref)*min(1,dt/0.3);lastref=aref.copy()
        else:
            if stroke is None: stroke={'t0':t,'px':np.zeros(2)}
            v+=(x-aref)*9.81*dt;dp=v*dt*100
            c=np.array([dp@RIGHT,dp@DOWN])*K;cur+=c;stroke['px']+=c
            vh.append((t,v.copy(),stroke['px'].copy()));vh=[q for q in vh if t-q[0]<0.3]
    return out,modes
for pat in sys.argv[1:]:
    for d in glob.glob(pat):
        out,modes=run(d)
        print('==',d[:15],'模式切换次数',len(modes),'进桌面',sum(1 for _,m in modes if m=='desk'),'抬起',sum(1 for _,m in modes if m=='lifted'),'回空中',sum(1 for _,m in modes if m=='air'))
        for t0,T,px in out:
            if np.hypot(*px)>60: print(f'   {T:.2f}s 光标移动({px[0]:+5.0f},{px[1]:+5.0f})px 方向{np.degrees(np.arctan2(-px[1],px[0])):+4.0f}°')
