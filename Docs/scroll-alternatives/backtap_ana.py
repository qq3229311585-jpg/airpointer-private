import csv,json,sys,numpy as np
D=sys.argv[1]
m=json.load(open('backtap_marks.json'));M={x['name']:x['t'] for x in m}
rows=[r for r in csv.reader(open(D+'/motion-rows.csv')) if len(r)==7]
A=np.array([[float(r[3])]+[int(v)*1e-5 for v in r[4:]] for r in rows if r[1]=='11'])
G=np.array([[float(r[3])]+[int(v)*1e-5 for v in r[4:]] for r in rows if r[1]=='12'])
d=np.array([-0.8747842642101855,-0.157683521973302,-0.4581357855356196])
t=A[:,0];a=A[:,1:]
ev=[]
for i in range(len(t)):
    j=np.searchsorted(t,t[i]-0.035)
    if j>=i: continue
    sp=a[i]-a[j];s=np.linalg.norm(sp)
    if s<0.12: continue
    ev.append((t[i],s,sp@d/s,sp))
# dedupe: keep max within 0.12s window
ded=[]
for e in ev:
    if ded and e[0]-ded[-1][0]<0.12:
        if e[1]>ded[-1][1]: ded[-1]=e
    else: ded.append(e)
def seg(tt):
    for a_,b_,n in [('still_1_start','still_1_end','静止'),('back_single_start','back_single_end','背单'),('back_double_start','back_double_end','背双'),('move_start','move_end','指向'),('flick_start','flick_end','挥动'),('front_start','front_end','正面')]:
        if M[a_]<=tt<=M[b_]+0.8: return n
    return '其他'
gt=G[:,0];gw=np.linalg.norm(G[:,1:],axis=1)
for e in ded:
    k=(gt>e[0]-0.2)&(gt<e[0]-0.04);rot=gw[k].max() if k.any() else -1
    print(f"{seg(e[0])} {e[0]-M['still_1_start']:6.2f} 大小{e[1]:.2f} 对齐{e[2]:+.2f} 之前转速{rot:5.0f}")
