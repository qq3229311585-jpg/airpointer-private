import csv,glob,sys,os,numpy as np
DESK_G=np.array([0.92,-0.005,0.39]);DESK_G/=np.linalg.norm(DESK_G)
e1=np.cross(DESK_G,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(DESK_G,e1)
def ang(d):r=np.radians(d);return np.cos(r)*e1+np.sin(r)*e2
RIGHT=ang(-75);DOWN=ang(15);K=150.0
TAU=float(os.environ.get('TAU','0.4'));GT=float(os.environ.get('GT','1.0'))
def run(d):
    R=[r for r in csv.reader(open(d+'/motion-rows.csv')) if len(r)==7]
    rows=sorted([(int(r[2])*1e-6,int(r[1]),np.array([int(v)*1e-5 for v in r[4:]])) for r in R if r[1] in('11','12')],key=lambda x:x[0])
    w=np.zeros(3);g=None;v=np.zeros(3);prev=None;cur=np.zeros(2);path=[];hist=[];maxtilt=0;minan=9
    for t,s,x in rows:
        if s==12: w=np.radians(x);continue
        if g is None: g=x.copy();prev=t;continue
        dt=min(0.02,t-prev);prev=t
        if os.environ.get("GYRO")=="1": g=g-np.cross(w,g)*dt
        an=np.linalg.norm(x)
        g+= (x-g)*min(1,dt/GT)          # 慢速向实测加速度靠拢，消陀螺漂移
        hist.append(x);hist=hist[-25:]
        quiet=len(hist)>=20 and np.linalg.norm(np.std(hist,0))<0.012 and np.degrees(np.linalg.norm(w))<10
        la=(x-g)*9.81
        if quiet: v[:]=0
        else: v=(v+la*dt)*np.exp(-dt/TAU)
        dp=v*dt*100;c=np.array([dp@RIGHT,dp@DOWN])*K;cur+=c;path.append((t,cur.copy()))
        maxtilt=max(maxtilt,np.degrees(np.arccos(np.clip(g@DESK_G/np.linalg.norm(g),-1,1))));minan=min(minan,np.mean([np.linalg.norm(h) for h in hist[-10:]]))
    P=np.array([p[1] for p in path]);T=np.array([p[0] for p in path])
    Pc=P-P.mean(0);u,s_,vt=np.linalg.svd(Pc,full_matrices=False)
    main=np.degrees(np.arctan2(-vt[0][1],vt[0][0]))
    return P,T,main,s_,maxtilt,minan
for pat in sys.argv[1:]:
    for d in glob.glob(pat):
        P,T,main,s_,mt,mn=run(d)
        print(f'== {d[:15]} 主方向{main:+4.0f}° 主/次幅度比{s_[0]/s_[1]:.1f} 横向范围{np.ptp(P[:,0]):.0f}px 纵向范围{np.ptp(P[:,1]):.0f}px 终点漂移({P[-1,0]:+.0f},{P[-1,1]:+.0f}) 最大倾斜{mt:.0f}° 最小|a|{mn:.2f}')
        if os.environ.get('PATH_OUT'):
            for i in range(0,len(P),len(P)//40): print('   %.1f (%+5.0f,%+5.0f)'%(T[i]-T[0],P[i,0],P[i,1]))
