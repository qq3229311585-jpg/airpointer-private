# 实时版：重力=静止基准(进入桌面时)；速度=漏积分(τ1)再减去自身慢均值(τ2)，相当于 ~0.6Hz 二阶高通，去掉零偏造成的漂移
import csv,glob,sys,os,numpy as np
DESK_G=np.array([0.92,-0.005,0.39]);DESK_G/=np.linalg.norm(DESK_G)
e1=np.cross(DESK_G,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(DESK_G,e1)
def ang(d):r=np.radians(d);return np.cos(r)*e1+np.sin(r)*e2
RIGHT=ang(-75);DOWN=-ang(15)
T1=float(os.environ.get('T1','0.3'));T2=float(os.environ.get('T2','0.3'));GT=float(os.environ.get('GT','3'));K=150
def run(d):
    R=[r for r in csv.reader(open(d+'/motion-rows.csv')) if len(r)==7]
    A=np.array([[int(r[2])*1e-6]+[int(v)*1e-5 for v in r[4:]] for r in R if r[1]=='11'])
    G=np.array([[int(r[2])*1e-6]+[int(v)*1e-5 for v in r[4:]] for r in R if r[1]=='12'])
    Wi=np.stack([np.interp(A[:,0],G[:,0],np.radians(G[:,1+i])) for i in range(3)],1)
    th=np.zeros(3);TH=float(os.environ.get('TH','0'))
    g=A[:,1:].mean(0) if os.environ.get('GINIT')=='all' else A[:50,1:].mean(0);v=np.zeros(3);vl=np.zeros(3);cur=np.zeros(2);P=[];prev=A[0,0];hist=[]
    for k,row in enumerate(A):
        t=row[0];x=row[1:];dt=min(0.02,t-prev);prev=t
        if TH>0:
            gn=g/np.linalg.norm(g);wv=Wi[k];wh=wv-(wv@gn)*gn   # 只取倾斜（绕水平轴）
            th=(th+wh*dt)*np.exp(-dt/TH)
            gdyn=g-np.cross(th,g)   # 短时倾斜造成的重力方向变化
        else: gdyn=g
        hist.append(x);hist=hist[-25:]
        quiet=len(hist)>=20 and np.linalg.norm(np.std(hist,0))<0.012
        if quiet: g+=(x-g)*min(1,dt/0.3);v[:]=0;vl[:]=0
        else: g+=(x-g)*min(1,dt/GT)
        v=(v+(x-gdyn)*9.81*dt)*np.exp(-dt/T1);vl+=(v-vl)*min(1,dt/T2);vo=v-vl
        dp=vo*dt*100;cur+=np.array([dp@RIGHT,dp@DOWN])*K;P.append(cur.copy())
    P=np.array(P);u,s,vt=np.linalg.svd(P-P.mean(0),full_matrices=False)
    cr=np.mean(P[:-1,0]*np.diff(P[:,1])-P[:-1,1]*np.diff(P[:,0]))
    return P,np.degrees(np.arctan2(-vt[0][1],vt[0][0])),s[0]/s[1],cr
for pat in sys.argv[1:]:
    for d in glob.glob(pat):
        P,m,r,cr=run(d)
        print(f'{d[:15]} 主方向{m:+4.0f}° 主次比{r:4.1f} 横范围{np.ptp(P[:,0]):5.0f} 纵范围{np.ptp(P[:,1]):5.0f} 终点({P[-1,0]:+5.0f},{P[-1,1]:+5.0f}) 转向{"顺" if cr>0 else "逆"}')
