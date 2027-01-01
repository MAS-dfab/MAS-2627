# Stage 8d-2 study, off the canvas (2027-01-01). Run with env mas26_t1.
"""Light through one tray, as a section: clear PETG (n 1.57), Monte Carlo with Snell and Fresnel. Layer lines are not
modelled: they scatter even more in reality."""
import sys,numpy as np
rng=np.random.default_rng(3); n_=1.57
def ring(pts,t=3.0):  # closed outline of a bead line that repeats over the period
    p=np.array(pts,float); d=np.gradient(p,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; q=np.stack([-d[:,1],d[:,0]],1)*t/2; return p+q,p-q
def segs(walls):
    a,b=[],[]
    for p in walls:
        for s in ring(p): a.append(s[:-1]); b.append(s[1:])
    return np.concatenate(a),np.concatenate(b)
def trace(walls,P,angle,N=4000):
    a,b=segs(walls); a=np.concatenate([a+[k*P,0] for k in(-1,0,1)]); b=np.concatenate([b+[k*P,0] for k in(-1,0,1)]); e=b-a; nn=np.stack([-e[:,1],e[:,0]],1); nn/=np.linalg.norm(nn,axis=1)[:,None]
    o=np.stack([rng.uniform(0,P,N),np.full(N,-20.)],1); t=np.radians(angle); d=np.tile([np.sin(t),np.cos(t)],(N,1)); inside=np.zeros(N,bool); live=np.ones(N,bool); out=np.zeros((N,2))
    for _ in range(80):
        i=np.flatnonzero(live)
        if len(i)<N*.002: break
        O,Dd=o[i],d[i]; den=Dd[:,None,0]*e[None,:,1]-Dd[:,None,1]*e[None,:,0]; w=a[None]-O[:,None]
        with np.errstate(all="ignore"): s=(w[:,:,0]*e[None,:,1]-w[:,:,1]*e[None,:,0])/den; u=(w[:,:,0]*Dd[:,None,1]-w[:,:,1]*Dd[:,None,0])/den
        s=np.where((s>1e-6)&(u>=-1e-9)&(u<=1+1e-9),s,np.inf); k=s.argmin(1); sm=s[np.arange(len(i)),k]; gone=~np.isfinite(sm)
        out[i[gone]]=Dd[gone]; live[i[gone]]=False; i,k,sm,O,Dd=i[~gone],k[~gone],sm[~gone],O[~gone],Dd[~gone]
        m=nn[k]; c1=(Dd*m).sum(1); m=np.where(c1[:,None]>0,-m,m); c1=np.abs(c1); r=np.where(inside[i],n_,1/n_); s2=r*r*(1-c1*c1); tir=s2>=1; c2=np.sqrt(np.maximum(0,1-s2)); n1=np.where(inside[i],n_,1); n2=np.where(inside[i],1,n_)
        R=np.where(tir,1,.5*(((n1*c1-n2*c2)/(n1*c1+n2*c2))**2+((n1*c2-n2*c1)/(n1*c2+n2*c1))**2)); refl=rng.random(len(i))<R
        new=np.where(refl[:,None],Dd+2*c1[:,None]*m,r[:,None]*Dd+(r*c1-c2)[:,None]*m); new/=np.linalg.norm(new,axis=1)[:,None]; inside[i]^=~refl; o[i]=O+sm[:,None]*Dd; d[i]=new; x=o[i,0]; o[i,0]=x-np.floor(x/P)*P
    ok=~live; T=ok&(out[:,1]>0); th=np.degrees(np.arctan2(out[:,0],out[:,1])); return T.mean(),(T&(np.abs(th-angle)<4)).mean(),np.std(th[T]),live.mean()
def line(y,P,m=72): x=np.linspace(0,P,m+1); return np.stack([x,np.full(m+1,float(y))],1)
def wave(P,amp,kind,m=72):
    x=np.linspace(0,P,m+1); s=np.cos(2*np.pi*x/P) if kind=="sine" else 2/np.pi*np.arcsin(.985*np.cos(2*np.pi*x/P))/(2/np.pi*np.arcsin(.985)); return np.stack([x,21.5+amp*s],1)
if sys.argv[1]=='0':
    R0=((n_-1)/(n_+1))**2; r1=2*R0/(1+R0); print("check, one sheet straight on: T %.3f, formula %.3f"%(trace([line(1.5,60)],60,0)[0],1-r1)); print("three flat sheets: T %.3f, formula %.3f"%(trace([line(1.5,60),line(19.5,60),line(41.5,60)],60,0)[0],(1-r1)/(1+2*r1)))
F,B=line(1.5,1),line(41.5,1)
CASES=[("flat second wall",60,None)]+[(f"{k} wave {P} mm",P,wave(P,16.9,k)) for k in("sine","soft triangle") for P in(60,80,110)]
j=int(sys.argv[1])
for nme,P,core in CASES[j:j+1]:
    res=[trace([line(1.5,P),core if core is not None else line(19.5,P),line(41.5,P)],P,a_) for a_ in(0,20,40,60)]
    L=np.linalg.norm(np.diff(core,axis=0),axis=1).sum()/P if core is not None else 1; k_=""
    if core is not None: q=np.gradient(core,axis=0); g=np.degrees(np.arctan(np.abs(q[:,1]/q[:,0]))).max(); k_=f"steepest {g:.0f} deg"
    print(f"{nme:22s} length {L:.2f} {k_:16s} | let through "+" ".join(f"{r[0]:.0%}" for r in res)+" | straight through "+" ".join(f"{r[1]:.0%}" for r in res)+" | spread "+" ".join(f"{r[2]:.0f}" for r in res)+f" deg | lost {max(r[3] for r in res):.1%}")
