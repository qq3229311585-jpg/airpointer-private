import numpy as np,sys
d=np.loadtxt('steps.csv',delimiter=',')
t=d[:,0];tw=d[:,3]
W0,W1,K=100,300,8.0
ON,MINANG,FORGET=60,10,3.0
REV_ABS,REV_RATIO=250,1.5
def run():
  wf=0;out=0;log=[]
  D=0            # current scroll direction (sign of last go)
  prevRole=None  # role of last finished stroke: 'go'/'ret'
  prevPk=0;goPk=0
  cur=0;ang=0;pk=0;role=None;quiet=0
  for i in range(1,len(t)):
    dt=t[i]-t[i-1]
    if dt<=0: continue
    s=tw[i];w=s/dt
    wf+=(1-np.exp(-dt/0.03))*(w-wf)
    sg=int(np.sign(wf)) if abs(wf)>ON else 0
    quiet=quiet+dt if sg==0 else 0
    if quiet>FORGET: D=0;prevRole=None
    if sg!=cur:
      if cur!=0 and abs(ang)>=MINANG:
        prevRole,prevPk=(role if role!='cand' else 'ret'),pk
        if role=='go': goPk=pk
      cur=sg;ang=0;pk=0
      if sg!=0:
        if D==0 or sg==D: role='go'
        elif prevRole=='ret': role='cand'   # 2nd consecutive stroke against D: maybe reversal
        else: role='ret'                     # first stroke against D right after a go: return
    px=0
    if cur!=0:
      ang+=s;pk=max(pk,abs(wf))
      if role=='cand' and abs(wf)>=max(REV_ABS,REV_RATIO*prevPk): role='go'
      if role=='ret' and abs(wf)>=max(REV_ABS,1.3*goPk): role='go'
      if role=='go':
        g=np.clip((abs(wf)-W0)/(W1-W0),0,1)
        if s*cur>0: px=K*s*g
        if abs(ang)>=MINANG and pk>=W1*0.6: D=cur
    out+=px
    log.append((t[i],wf,px,out))
  return log
log=run()
strokes=[];c=None
for tt,wf,px,o in log:
  if px!=0:
    sg=np.sign(px)
    if c and c[2]==sg and tt-c[1]<0.15: c[1]=tt;c[3]+=px;c[4]=max(c[4],abs(wf))
    else:
      if c: strokes.append(c)
      c=[tt,tt,sg,px,abs(wf)]
if c: strokes.append(c)
for s in strokes:
  if abs(s[3])>=20: print('%6.2f-%6.2f %+d pk%4.0f %6.0fpx'%(s[0],s[1],s[2],s[4],s[3]))
P=[s[3] for s in strokes if s[3]>=20];N=[s[3] for s in strokes if s[3]<=-20]
print('n+',len(P),'sum+%.0f'%sum(P),'med+%.0f'%np.median(P),'max+%.0f'%max(P),' n-',len(N),'sum-%.0f'%sum(N),'med-%.0f'%np.median(N),'min-%.0f'%min(N))
