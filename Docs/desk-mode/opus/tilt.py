import sys;sys.path.insert(0,'.')
from load import *
def stats(name,d,t0=None,t1=None):
    t,a,w=load(d)
    if t0: m=(t>=t0)&(t<=t1);t,a,w=t[m],a[m],w[m]
    g=a.mean(0);g/=np.linalg.norm(g)
    wv=w@g; wh=w-np.outer(wv,g)
    dt=np.diff(t,prepend=t[0])
    n=int(0.3/0.005)
    path=np.convolve(np.linalg.norm(wh,axis=1)*dt,np.ones(n),'same')
    cum=np.cumsum(wh*dt[:,None],0); net=np.linalg.norm(cum[n:]-cum[:-n],axis=1)
    # gravity direction change over 0.3s from accel lowpass
    print(f'{name:10s} |wh|rms={np.sqrt((wh**2).sum(1).mean()):5.1f}°/s wv_rms={np.sqrt((wv**2).mean()):5.1f}°/s  path0.3s p50={np.median(path):4.1f} p95={np.percentile(path,95):4.1f}  net0.3s p50={np.median(net):4.1f} p95={np.percentile(net,95):4.1f}  frac(path>8)={np.mean(path>8):.2f} frac(net>8)={np.mean(net>8):.3f}')
stats('s1 72-80','s1',72.2,80.4)
stats('s2 72-89','s2',72.9,89)
for k,n in [('20261204-091911','LRcont'),('20261204-091944','FBcont'),('20261204-091843','circle'),('20261204-090607','LRstop'),('20261204-090709','FBstop')]:
    stats(n,rec(k))
