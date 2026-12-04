import sys,math,os,glob
D=[0.8651577,-0.4175222,-0.2778080]
def load(f):
    a=[]
    for l in open(f):
        p=l.strip().split(',')
        if len(p)!=7 or p[1]!='11':continue
        a.append((int(p[2])*1e-6,[int(x)*1e-5 for x in p[4:]]))
    a.sort();return a
def L(v):return math.sqrt(sum(x*x for x in v))
def sub(u,v):return [u[i]-v[i] for i in range(3)]
def dot(u,v):return sum(u[i]*v[i] for i in range(3))
DROP=float(os.environ.get('DROP','0.45'));SPAN=float(os.environ.get('SPAN','0.03'));REB=float(os.environ.get('REB','0.4'));AL=float(os.environ.get('AL','0.75'));CALM=float(os.environ.get('CALM','0.15'));RW=float(os.environ.get('RW','0.03'))
def detect(a):
    out=[];last=-9
    for s in range(4,len(a)):
        ts=a[s][0]
        if ts-last<0.08:continue
        # p: local min within previous samples (<=SPAN before s)
        for p in range(s-1,max(2,s-7),-1):
            if ts-a[p][0]>RW:break
            xp=dot(a[p][1],D)
            if dot(a[p+1][1],D)<xp: continue  # p must be min wrt next
            if any(dot(a[q][1],D)<xp for q in range(p+1,s+1)):continue
            # start k: calm, within SPAN before p
            found=None
            for k in range(p-1,max(1,p-8),-1):
                if a[p][0]-a[k][0]>SPAN:break
                if L(sub(a[k][1],a[k-1][1]))<CALM and L(sub(a[k-1][1],a[k-2][1]))<CALM:
                    found=k;break
            if found is None:continue
            k=found;dv=sub(a[p][1],a[k][1]);drop=-dot(dv,D)
            if drop<DROP or -dot(dv,D)<AL*L(dv):continue
            if dot(a[s][1],D)-xp>=REB*drop:
                out.append((a[p][0],drop));last=ts
            break
    return out
for f in sys.argv[1:]:
    a=load(f);t0=a[0][0];ev=detect(a)
    print(os.path.basename(os.path.dirname(f)) or f, len(ev), ' '.join('%.2f(%.2f)'%(t-t0,d) for t,d in ev[:40]))
