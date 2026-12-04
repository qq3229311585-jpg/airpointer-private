import numpy as np,glob,os
G0=np.array([0.92,-0.005,0.39]);G0/=np.linalg.norm(G0)
E1=np.cross(G0,[0,1,0]);E1/=np.linalg.norm(E1);E2=np.cross(G0,E1)
def load(d):
    M=np.loadtxt(d+'/motion-rows.csv',delimiter=',',usecols=(1,2,4,5,6),skiprows=0,comments='s')
    A=M[M[:,0]==11];W=M[M[:,0]==12]
    A=A[np.argsort(A[:,1])];W=W[np.argsort(W[:,1])]
    t=A[:,1]*1e-6;a=A[:,2:]*1e-5
    w=np.stack([np.interp(t,W[:,1]*1e-6,W[:,2+i]*1e-5) for i in range(3)],1)
    return t,a,w
def rec(key):
    return glob.glob(os.path.dirname(__file__)+'/rec/'+key+'*')[0]
