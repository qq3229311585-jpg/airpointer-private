import csv,glob,sys,numpy as np
def load(d):
    R=[r for r in csv.reader(open(d+'/motion-rows.csv')) if len(r)==7]
    A=np.array([[int(r[2])*1e-6]+[int(v)*1e-5 for v in r[4:]] for r in R if r[1]=='11'])
    G=np.array([[int(r[2])*1e-6]+[int(v)*1e-5 for v in r[4:]] for r in R if r[1]=='12'])
    t0=A[0,0];return A[:,0]-t0,A[:,1:],G[:,0]-t0,G[:,1:]
def strokes(d,quiet_g=0.015,quiet_w=10):
    t,a,gt,w=load(d)
    wn=np.interp(t,gt,np.linalg.norm(w,axis=1));yawr=None
    sd=np.array([np.linalg.norm(a[max(0,i-15):i+15].std(0)) for i in range(len(a))])
    rest=(sd<quiet_g)&(wn<quiet_w)
    g0=np.median(a[rest],0);g0/=np.linalg.norm(g0)
    e1=np.cross(g0,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(g0,e1)
    yaw=np.interp(t,gt,w@g0)
    res=[];i=0;n=len(t)
    while i<n:
        if rest[i]: i+=1;continue
        j=i
        while j<n and not rest[j:j+25].all(): j+=1
        s,e=max(0,i-10),min(n-1,j+5)
        if t[e]-t[s]<0.12: i=j+1;continue
        tt=t[s:e+1];dt=np.diff(tt,prepend=tt[0])
        g_loc=a[s]/np.linalg.norm(a[s])  # 起点重力
        la=(a[s:e+1]-np.outer(np.ones(e-s+1),a[s]))*9.81
        v=np.cumsum(la*dt[:,None],0);v-=np.outer((tt-tt[0])/(tt[-1]-tt[0]),v[-1])
        p=np.cumsum(v*dt[:,None],0)[-1]*100
        h=np.array([p@e1,p@e2]);Y=(yaw[s:e+1]*dt).sum()
        res.append((t[s],t[e]-t[s],h,np.hypot(*h),np.degrees(np.arctan2(h[1],h[0])),Y,np.linalg.norm(v,axis=1).max()))
        i=j+1
    return res
for pat in sys.argv[1:]:
    d=glob.glob(pat)[0];print('==',d[:15])
    for s,dur,h,L,ang,Y,vm in strokes(d):
        print(f'  {s:5.2f}s 时长{dur:.2f} 位移({h[0]:+5.1f},{h[1]:+5.1f})cm 距离{L:4.1f}cm 方向{ang:+4.0f}° 绕竖直{Y:+4.0f}° 峰速{vm:.2f}m/s')
