import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from load import *
from numpy.linalg import norm
from scipy.signal import butter,filtfilt
t,a,w=load(rec('20261204-091843'));g=a.mean(0)
p=np.array([((a-g)*9.81)@E1,((a-g)*9.81)@E2]).T
b,a_=butter(2,[0.7/100,8/100],'band');v=filtfilt(b,a_,np.cumsum(p,0)*0.005,axis=0)
c=v[:-1,0]*v[1:,1]-v[:-1,1]*v[1:,0]
W=[np.sum(c[i:i+100]) for i in range(0,len(c)-100,100)]
print('circle windows neg frac %.2f of %d'%(np.mean(np.array(W)<0),len(W)))
for k in ['090709','090607']:
    t,a,w=load(rec('20261204-'+k))
    sd=[a[i:i+40].std(0).sum() for i in range(0,400,40)]
    print(k,'first 2s accel std per 0.2s:',' '.join('%.3f'%x for x in sd))
