# Stage 8d-1 study, off the canvas (2027-01-01). Run with env mas26_t1.
"""Stage 8d-1: tongue joints. Every seam between two trays gets M4 bolts from the room side, through the back of one tray
into the tongue of the other. Side seams and end seams of trays built the same way: tongue is part of the tray; others: loose strip."""
import sys,pickle,numpy as np
from scipy.spatial import cKDTree
S,t=sys.argv[1:3]; g={k:v for k,v in np.load(f"{S}/op_{t}_a.npz").items()}; c=np.load(f"{S}/cutlab_{t}.npz"); walls=pickle.load(open(S+"/walls.pkl","rb"))
V,Q,N,M,Ar,cav=[g[k] for k in("V","Q","normal","mid","area","cavity")]; lab,ax,up,sz=[c[k] for k in("label","axis","up","sizes")]; n=len(ax); F=len(Q)
E=np.sort(np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]),1); f=np.tile(np.arange(F),4); o=np.lexsort((E[:,1],E[:,0])); E,f=E[o],f[o]; s=(E[1:]==E[:-1]).all(1); fa,fb,ed=f[1:][s],f[:-1][s],E[1:][s]
m=lab[fa]!=lab[fb]; fa,fb,ed=fa[m],fb[m],ed[m]; a,b=lab[fa],lab[fb]; sw=a>b; fa[sw],fb[sw]=fb[sw],fa[sw].copy(); a,b=lab[fa],lab[fb]
ev=V[ed[:,1]]-V[ed[:,0]]; L=np.linalg.norm(ev,axis=1); mp=(V[ed[:,0]]+V[ed[:,1]])/2; nn=N[fa]+N[fb]; nn/=np.linalg.norm(nn,axis=1)[:,None]
fc=cKDTree(M); free=np.ones(len(L),bool)
for h in range(40,181,20):
    X=mp+nn*h; dd,ii=fc.query(X,k=6); side=((X[:,None]-M[ii])*N[ii]).sum(2); free&=~((side<20)&(dd<75)).any(1)
pid,pi=np.unique(a*n+b,return_inverse=True); K=len(pid); pa,pb=pid//n,pid%n; ln=np.bincount(pi,L)
along=np.bincount(pi,np.abs((ev*up[a]).sum(1)))/ln; same=ax[pa]==ax[pb]; kind=np.where(~same,2,np.where(along>.5,0,1))
want=np.where(ln<60,0,np.where(ln<170,1,np.where(ln<400,2,3))); got=np.zeros(K,int); bolts=[]
order=np.argsort(pi,kind="stable"); st=np.flatnonzero(np.r_[True,np.diff(pi[order])>0]); parts=np.split(order,st[1:])
for k,e in enumerate(parts):
    q=e[free[e]]; 
    if not want[k] or not len(q): continue
    pick=[]; d=V[ed[e]].reshape(-1,3); far=mp[q][:,None]-mp[q][None]
    if want[k]==1: pick=[q[np.linalg.norm(mp[q]-mp[e].mean(0),axis=1).argmin()]]
    else:
        D=np.linalg.norm(far,axis=2); i,j=np.unravel_index(D.argmax(),D.shape); pick=[q[i]]+([q[j]] if D[i,j]>80 else [])
        if want[k]==3 and len(pick)==2:
            r=np.minimum(D[i],D[j]); 
            if r.max()>120: pick.append(q[r.argmax()])
    got[k]=len(pick); bolts+=[(k,x) for x in pick]
bolts=np.array(bolts); joined=np.bincount(pa,got>0,n)+np.bincount(pb,got>0,n); per=np.bincount(pa,got,n)+np.bincount(pb,got,n)
deg=np.array([0]); import networkx as nx
G=nx.Graph(); G.add_nodes_from(range(n)); G.add_edges_from(zip(pa[got>0],pb[got>0])); comp=sorted((len(x) for x in nx.connected_components(G)),reverse=True)
A=np.bincount(lab,Ar,n)
names=("side seams, tongue","end seams, tongue","mixed, loose strip")
print(f"== {t}: {n} trays, {len(bolts)} bolts ({len(bolts)/n:.1f} per tray), screwdriver reaches {free.mean():.0%} of all seam length"); 
for k in range(3): q=(kind==k)&(want>0); print(f"   {names[k]:20s} {q.sum():6d} seams, {got[q].sum():6d} bolts, seams without a reachable spot {np.mean(got[q]==0):.1%}")
print(f"   bolts at a tray: min {per.min()}, median {np.median(per):.0f}; trays held by fewer than 3 bolts {np.mean(per<3):.1%} ({(per<3).sum()}), by fewer than 2 neighbours {np.mean(joined<2):.1%} | connected groups {comp[:5]}{'...' if len(comp)>5 else ''} loose trays {sum(x==1 for x in comp)}")
cen=np.stack([np.bincount(lab,M[:,k]*Ar,n) for k in range(3)],1)/A[:,None]; w=[w for w in walls if w["name"]=="model"][0]; s_=(cen[:,0]-w["A"][0])*w["u"][0]+(cen[:,1]-w["A"][1])*w["u"][1]; p_=(cen[:,0]-w["A"][0])*w["n"][0]+(cen[:,1]-w["A"][1])*w["n"][1]; al=-s_ if not w["joined"][0] else s_-w["length"]
sec=(al>-700)&(al<700)&(np.abs(p_)<800)&(cen[:,2]>1900); q=sec[pa]&sec[pb]; print(f"   corner section: {sec.sum()} trays, {got[q].sum()} bolts inside it, loose strips {((kind==2)&q&(got>0)).sum()}, trays with fewer than 3 bolts {(per[sec]<3).sum()}")
