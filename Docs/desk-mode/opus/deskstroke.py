# v3：推停式。每一推在停下(ZUPT)时一次性算出位移（陀螺补偿重力+平面投影+线性去漂移），然后平滑动画过去；连续不停/抬起的段丢弃。
import sys,os,numpy as np;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from load import *
from numpy.linalg import norm
def ang(d):r=np.radians(d);return np.cos(r)*E1+np.sin(r)*E2
RIGHT=ang(-75);DOWN=ang(float(os.environ.get('DOWNANG','12')))
K=150/0.6  # 像素/真实厘米（算出距离偏小 40%，这里补回）
TMAX=float(os.environ.get('TMAX','1.0'));LT=float(os.environ.get('LT','12'));LVZ=float(os.environ.get('LVZ','0.15'));MINCM=float(os.environ.get('MINCM','0.6'));SALVAGE=os.environ.get('SALV','1')=='1'
def angle(a,b):return np.degrees(np.arccos(np.clip(a@b/norm(a)/norm(b),-1,1)))
class Desk:
    def __init__(s,fg=None):
        s.mode='air';s.H=[];s.prev=None;s.gref=fg;s.offT=0;s.changes=[];s.lifts=[];s.strokes=[];s.anim=[]
        if fg is not None:s.mode='desk'
        s.reset()
    def reset(s):
        s.inS=False;s.T=0;s.hist=[];s.p=np.zeros(2);s.v=np.zeros(2);s.vz=0;s.n=0;s.vsum=np.zeros(2)
        if s.gref is not None:s.gb=s.gref.copy();s.r=RIGHT.copy();s.d=DOWN.copy()
    def set(s,m,t):s.mode=m;s.changes.append((m,t))
    def step(s,t,x,w):
        dt=0 if s.prev is None else min(0.02,max(0,t-s.prev));s.prev=t
        s.H.append(x);s.H=s.H[-70:];H=np.array(s.H);h=H[-15:]
        spread=np.sqrt(((h-h.mean(0))**2).sum(1).mean());quiet=len(H)>=15 and spread<0.015 and norm(w)<8
        out=np.zeros(2)
        if s.anim:  # 平滑动画：每样本吐出一份
            out=s.anim.pop(0)
        if s.mode!='desk':
            m8=H[-8:].mean(0)
            if s.mode=='lifted':
                if angle(m8,s.gref)<6 and quiet:s.set('desk',t);s.reset()
                else:
                    s.offT=s.offT+dt if angle(m8,G0)>25 else 0
                    if s.offT>0.3:s.set('air',t)
            elif len(H)>=70 and angle(H.mean(0),G0)<10 and np.sqrt(((H-H.mean(0))**2).sum(1).mean())<0.006:
                s.gref=H.mean(0);s.set('desk',t);s.reset()
            return out
        if quiet:
            if s.inS and s.T<=TMAX:
                # 停下：速度应为 0，按残余速度线性去漂移：p_true = p - v_end*T/2
                d=(s.p-s.v*s.T/2)*100   # cm（桌面系：右、下）
                if norm(d)>=MINCM:
                    px=d*K;s.strokes.append((t,px.copy()));n=20
                    s.anim+= [px/n]*n      # 100 ms 内动画到位
            s.gref+=(x-s.gref)*min(1,dt/0.3);s.reset();return out
        if not s.inS:s.inS=True
        wr=np.radians(w)
        for u in ('gb','r','d'):setattr(s,u,getattr(s,u)+np.cross(getattr(s,u),wr)*dt)
        s.gb*=norm(s.gref)/norm(s.gb);s.r/=norm(s.r);s.d/=norm(s.d)
        lin=(x-s.gb)*9.81;gu=s.gb/norm(s.gb)
        s.T+=dt;s.v+=np.array([lin@s.r,lin@s.d])*dt;s.p+=s.v*dt;s.vz+=(lin@gu)*dt;s.hist.append((s.T,s.p.copy(),s.v.copy()))
        an=norm(H[-10:].mean(0))
        tilt=angle(s.gb,s.gref)
        if tilt>LT or abs(s.vz)>LVZ or an<0.75:
            s.lifts.append((t,tilt,s.vz,an))
            if SALVAGE and s.T<=TMAX+0.4:
                # 推完直接抬起：在抬起前 0.05~0.4 s 里找水平速度最小的时刻当作“停下”，按那时做去漂移
                c=[h for h in s.hist if s.T-0.4<=h[0]<=s.T-0.05 and h[0]<=TMAX]
                if c:
                    Tk,pk,vk=min(c,key=lambda h:norm(h[2]))
                    if norm(vk)<0.08:
                        d=(pk-vk*Tk/2)*100
                        if norm(d)>=MINCM:px=d*K;s.strokes.append((t,px.copy()));s.anim+=[px/20]*20
            s.set('lifted',t);s.reset();return out
        return out
def run(d,force=False):
    t,a,w=load(d);fg=None
    if force:
        sp=np.array([a[max(0,i-15):i+1].std(0).sum() for i in range(len(a))]);m=sp<0.02
        fg=np.median(a[m] if m.sum()>50 else a,0)
    D=Desk(fg);out=np.zeros((len(t),2));mode=[]
    for i in range(len(t)):out[i]=D.step(t[i],a[i],w[i]);mode.append(D.mode)
    return t,a,w,out,np.array(mode),D
if __name__=='__main__':
    R=[('090021','右推抬',0),('090118','左推抬',180),('090220','前推抬',90),('090311','后拉抬',-90),('090607','左右推停',None),('090709','前后推停',None),
       ('091911','左右连续',None),('091944','前后连续',None),('091843','画圈',None),('s1','实用1',None),('s2','实用2',None)]+[(k,'空中',None) for k in ['012957','013135','013352','013426','013517','013549']]
    for k,name,exp in R:
        d=k if k[0]=='s' else rec('20261204-'+k);force=not(k[0]=='s' or name=='空中')
        t,a,w,out,mode,D=run(d,force)
        S=np.array([p for _,p in D.strokes]) if D.strokes else np.zeros((0,2))
        A=np.degrees(np.arctan2(-S[:,1],S[:,0])) if len(S) else np.array([])
        ent=sum(1 for m,_ in D.changes if m=='desk')
        b=np.add.reduceat(norm(out,axis=1),np.arange(0,len(out),4)).max() if len(out) else 0
        sp=np.array([a[max(0,i-15):i+1].std(0).sum() for i in range(len(a))]);still=(sp<0.012)&(norm(w,axis=1)<5)
        def stat(sel,c):
            if not sel.any():return '-'
            dev=np.degrees(np.angle(np.exp(1j*np.radians(A[sel]-c))));return f'{sel.sum()}推 偏差{np.mean(dev):+.0f}±{np.std(dev):.0f}° {np.median(norm(S[sel],axis=1))/K:.1f}cm'
        extra=''
        if exp is not None:
            ok=np.abs(np.degrees(np.angle(np.exp(1j*np.radians(A-exp)))))<45
            extra=f' 对的方向:{stat(ok,exp)}  其他方向{(~ok).sum()}推'
        if k in('090607','090709'):
            c=0 if k=='090607' else 90
            m1=np.abs(np.degrees(np.angle(np.exp(1j*np.radians(A-c)))))<45;m2=np.abs(np.degrees(np.angle(np.exp(1j*np.radians(A-c-180)))))<45
            extra=f' 正向:{stat(m1,c)} 反向:{stat(m2,c+180)} 其他{(~m1&~m2).sum()}'
        if k=='s1':extra=' 72-80s抬起=%d'%sum(1 for x in D.lifts if 72<=x[0]<=80.5)
        if k=='s2':extra=' 72-89s抬起=%d'%sum(1 for x in D.lifts if 72<=x[0]<=89)
        tot=norm(out.sum(0))
        print(f'{name}{k} 进桌面{ent} 抬起{len(D.lifts)} 输出{len(S)}推 最大/20ms{b:.0f}px 静止时动画外输出? 终点({out.sum(0)[0]:+.0f},{out.sum(0)[1]:+.0f}){extra}')
