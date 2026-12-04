import csv,glob,sys,numpy as np
for pat,name in [('20261204-090021*','向右'),('20261204-090118*','向左'),('20261204-090220*','向上(前推)'),('20261204-090311*','向下(后拉)')]:
    d=glob.glob(pat)[0]
    R=[r for r in csv.reader(open(d+'/motion-rows.csv')) if len(r)==7]
    A=np.array([[int(r[2])*1e-6]+[int(v)*1e-5 for v in r[4:]] for r in R if r[1]=='11'])
    G=np.array([[int(r[2])*1e-6]+[int(v)*1e-5 for v in r[4:]] for r in R if r[1]=='12'])
    t0=A[0,0];gt=G[:,0]-t0;w=G[:,1:];t=A[:,0]-t0;a=A[:,1:]
    rest=np.array([np.linalg.norm(a[max(0,i-30):i+30].std(0))<0.012 for i in range(len(a))])
    g0=np.median(a[rest],0);g0/=np.linalg.norm(g0)
    e1=np.cross(g0,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(g0,e1)
    an=np.interp(gt,t,np.linalg.norm(a,axis=1))
    yaw=w@g0;tx=w@e1;ty=w@e2
    # events: |yaw|>30 contiguous
    act=np.abs(w).max(1)>30
    evs=[];i=0
    while i<len(gt):
        if not act[i]: i+=1;continue
        j=i
        while j<len(gt) and act[j:j+10].any(): j+=1
        dt=np.diff(gt[i:j+1],prepend=gt[i])
        Y=(yaw[i:j+1]*dt).sum();X=(tx[i:j+1]*dt).sum();Z=(ty[i:j+1]*dt).sum()
        lift=an[i:j+1].min()<0.85
        evs.append((gt[i],gt[j] if j<len(gt) else gt[-1],Y,X,Z,lift))
        i=j+1
    print(f'== {name}  静止重力{np.round(g0,2)}')
    for s,e,Y,X,Z,lift in evs:
        if abs(Y)+abs(X)+abs(Z)<4: continue
        print(f'  {s:5.2f}-{e:5.2f} {"抬起" if lift else "桌面"} 绕竖直{Y:+5.0f}° 倾斜轴1{X:+5.0f}° 倾斜轴2{Z:+5.0f}°')
