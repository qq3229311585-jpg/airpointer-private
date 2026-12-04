import sys,re;sys.path.insert(0,'.')
from load import *
for s in ['s1','s2']:
    t,a,w=load(s)
    ev=[(m.group(1),float(m.group(2))) for m in re.finditer(r'desk: (\w+) at ([\d.]+)',open(s+'/native.log').read())]
    print(s,'events',len(ev),'lifted',sum(e=='lifted' for e,_ in ev))
    an=np.linalg.norm(a,axis=1)
    # at each lift: min 10-sample mean |a|, tilt over 0.3s with g = local quiet mean
    for e,T in ev:
        if e!='lifted':continue
        i=np.searchsorted(t,T)
        m10=np.convolve(an,np.ones(10)/10,'same')[i-3:i+1].min()
        j=np.searchsorted(t,T-0.3)
        g=G0
        wh=w[j:i]-np.outer(w[j:i]@g,g)
        tilt=np.sum(np.linalg.norm(wh,axis=1)*np.diff(t[j-1:i]))
        # horiz accel rms in prior 0.5s
        k=np.searchsorted(t,T-0.5)
        ah=a[k:i]-np.outer(a[k:i]@g,g);
        # did it come back quickly
        print(f' {T:7.2f} mean|a|10={m10:.2f} tilt0.3s={tilt:5.1f}deg  |a|max={an[k:i].max():.2f} |a|min={an[k:i].min():.2f} ahRMS={np.sqrt((ah**2).sum(1).mean())*9.81:.1f}m/s2 grav_angle={np.degrees(np.arccos(np.clip(a[k:i].mean(0)@G0/np.linalg.norm(a[k:i].mean(0)),-1,1))):.0f}')
