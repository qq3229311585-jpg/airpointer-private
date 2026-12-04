import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from load import *
from numpy.linalg import norm
for k in ['090607','090709','090021','090118','090220','090311']:
    t,a,w=load(rec('20261204-'+k))
    sp=np.array([np.sqrt(((a[max(0,i-15):i+1]-a[max(0,i-15):i+1].mean(0))**2).sum(1).mean()) for i in range(len(a))])
    quiet=(sp<0.015)&(norm(w,axis=1)<8)
    out=[];i=20
    while i<len(t)-60:
        if quiet[i-1] and not quiet[i]:
            g=a[i-15:i].mean(0);gu=g/norm(g)
            lin=(a[i:i+30]-g)*9.81;v=np.array([lin@E1,lin@E2]).T.sum(0)*0.005
            j=i
            while j<len(t)-1 and not quiet[j]:j+=1
            yaw=np.sum(w[i:j]@gu)*0.005
            if norm(v)>0.03:out.append('%+.0f/%+.0f°'%(np.degrees(np.arctan2(v[1],v[0])),yaw))
            i=j+1
        else:i+=1
    print(k,'平面角/该推yaw:',' '.join(out[:12]))
# circle rotation sense (bandpass velocity)
from scipy.signal import butter,filtfilt
for k in ['091843','091911','091944']:
    t,a,w=load(rec('20261204-'+k));g=a.mean(0)
    lin=(a-g)*9.81;p=np.array([lin@E1,lin@E2]).T
    b,a_=butter(2,[0.7/100,8/100],'band');v=filtfilt(b,a_,np.cumsum(p,0)*0.005,axis=0)
    cr=np.mean(v[:-1,0]*v[1:,1]-v[:-1,1]*v[1:,0])
    th=np.degrees(np.arctan2(*np.linalg.svd(v-v.mean(0),full_matrices=False)[2][0][::-1]))
    print(k,'平面速度旋向', 'CCW(角增大)' if cr>0 else 'CW(角减小)',' 主轴平面角 %.0f'%th, ' yaw均值 %.1f°/s'%np.mean(w@(g/norm(g))))
