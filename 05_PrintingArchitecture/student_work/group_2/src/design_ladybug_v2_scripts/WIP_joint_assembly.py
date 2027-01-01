# Stage 8d-1 study, off the canvas (2027-01-01): stability of the bolted assembly. Reads exported arrays; env mas26_t1.
"""Is one M4 bolt per joint safe? Trays = rigid bodies; a bolt = a ball joint with springs (it does not stop turning: the
unfavourable assumption); M4 rods every 500 mm; plaster walls anchored every 500 mm. Own weight x 1.35."""
import sys,pickle,time,numpy as np,scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
S,t=sys.argv[1:3]; T0=time.time(); g={k:v for k,v in np.load(f"{S}/o2_{t}.npz").items()}; c=np.load(f"{S}/cut2_{t}.npz"); walls=pickle.load(open(S+"/walls2.pkl","rb"))
V,Q,N,M,Ar,iw=[g[k] for k in("V","Q","normal","mid","area","is_wall")]; lab,ax,up,kg=[c[k] for k in("label","axis","up","kg")] if np.ndim(c["kg"]) else (c["label"],c["axis"],c["up"],None)
n=len(ax); A=np.bincount(lab,Ar,n); kg=A*16.2; F=len(Q); cen=np.stack([np.bincount(lab,M[:,k]*Ar,n) for k in range(3)],1)/A[:,None]
E=np.sort(np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]),1); f=np.tile(np.arange(F),4); o=np.lexsort((E[:,1],E[:,0])); E,f=E[o],f[o]; s=(E[1:]==E[:-1]).all(1); fa,fb,ed=f[1:][s],f[:-1][s],E[1:][s]
m=lab[fa]!=lab[fb]; fa,fb,ed=fa[m],fb[m],ed[m]; sw=lab[fa]>lab[fb]; fa[sw],fb[sw]=fb[sw],fa[sw].copy(); a,b=lab[fa],lab[fb]
L=np.linalg.norm(V[ed[:,1]]-V[ed[:,0]],axis=1); mp=(V[ed[:,0]]+V[ed[:,1]])/2; nn=N[fa]+N[fb]; nn/=np.linalg.norm(nn,axis=1)[:,None]; fc=cKDTree(M); free=np.ones(len(L),bool)
for h in range(40,181,20):
    X=mp+nn*h; dd,ii=fc.query(X,k=6); side=((X[:,None]-M[ii])*N[ii]).sum(2); free&=~((side<20)&(dd<75)).any(1)
pid,pi=np.unique(a*n+b,return_inverse=True); od=np.argsort(pi,kind="stable"); parts=np.split(od,np.flatnonzero(np.diff(pi[od])>0)+1); ln=np.bincount(pi,L)
def layout(two):
    B=[]
    for k,e in enumerate(parts):
        q=e[free[e]]
        if ln[k]<50 or not len(q): continue
        D=np.linalg.norm(mp[q][:,None]-mp[q][None],axis=2)
        if two and ln[k]>=90:
            i,j=np.unravel_index(D.argmax(),D.shape)
            if D[i,j]>=40: B+=[q[i],q[j]]; continue
        B.append(q[np.linalg.norm(mp[q]-mp[e].mean(0),axis=1).argmin()])
    return np.array(B)
# supports
def grid(pts,k): return np.unique(np.round(pts/500).astype(int),axis=0,return_index=True)[1] if len(pts) else np.zeros(0,int)
cl=np.flatnonzero(~iw); hang=cl[grid(M[cl][:,:2],2)]
best=np.full(F,1e9); wn=np.full(F,-1); sd=np.zeros(F)
for k,w in enumerate(walls):
    s_,p_=[(M[:,0]-w["A"][0])*w[z][0]+(M[:,1]-w["A"][1])*w[z][1] for z in("u","n")]; d=np.hypot(p_,np.maximum(0,np.maximum(-s_,s_-w["length"]))); q=iw&(d<best); best[q]=d[q]; wn[q]=k; sd[q]=np.sign(p_[q])
plaster=np.array([w["plain"]!="screens" or w["name"]=="booth_divider" for w in walls]); anchor=[]; ties=[]
for k,w in enumerate(walls):
    for s_ in(1,-1):
        q=np.flatnonzero((wn==k)&(sd==s_)); 
        if not len(q): continue
        al=(M[q][:,:2]-w["A"])@w["u"]; r=q[np.unique(np.round(np.stack([al,M[q][:,2]],1)/500).astype(int),axis=0,return_index=True)[1]]
        if plaster[k]: anchor+=list(r)
        elif s_==1:
            o_=np.flatnonzero((wn==k)&(sd==-1)); 
            if len(o_): tr=cKDTree(M[o_]); ties+=[(x,o_[j]) for x,(d,j) in zip(r,zip(*tr.query(M[r]-N[r]*0))) if d<600]
floor=np.flatnonzero(iw&(M[:,2]<110)); floor=floor[np.unique(lab[floor],return_index=True)[1]]
KN,KT=300.,500.
def arm(p,tr): r=p-cen[tr]; z=np.zeros((len(r),3,6)); z[:,0,0]=z[:,1,1]=z[:,2,2]=1; z[:,0,4]=r[:,2];z[:,0,5]=-r[:,1];z[:,1,3]=-r[:,2];z[:,1,5]=r[:,0];z[:,2,3]=r[:,1];z[:,2,4]=-r[:,0]; z[:,:,3:]/=100; return z   # rotations in units of 1/100 rad
def spring(kn,kt,nv): return kt*np.eye(3)[None]+(kn-kt)*nv[:,:,None]*nv[:,None,:]
def nested(x,y):
    """Nested dissection by position: split the trays in two, number the ones on the cut last."""
    nb=[[] for _ in range(n)]
    for p,q in zip(x.tolist(),y.tolist()): nb[p].append(q); nb[q].append(p)
    def go(ids):
        if len(ids)<40: return list(ids)
        c_=cen[ids]; d=np.ptp(c_,axis=0).argmax(); v=c_[:,d]; half=v<=np.median(v)
        if half.all(): half=np.arange(len(ids))<len(ids)//2
        left=set(ids[half].tolist()); right=ids[~half]; cut=np.array([any(q in left for q in nb[i]) for i in right.tolist()])
        if cut.all(): return list(ids)
        return go(ids[half])+go(right[~cut])+right[cut].tolist()
    return np.array(go(np.arange(n)))
def solve(B):
    rows=[]; e1=[(mp[B],lab[fa[B]],lab[fb[B]],spring(KN,KT,nn[B]))]
    if ties: x,y=np.array(ties).T; e1.append(((M[x]+M[y])/2,lab[x],lab[y],spring(KN,KT,N[x])))
    zv=np.tile([0,0,1.],(len(hang),1)); sup=[(M[hang],lab[hang],spring(KN,5.,zv)),(M[anchor],lab[anchor],spring(KN,KT,N[anchor])),(M[floor],lab[floor],spring(KN,KN,N[floor]))]
    P=np.concatenate([x[0] for x in e1]+[x[0] for x in sup]); ia=np.concatenate([x[1] for x in e1]+[x[1] for x in sup]); ib=np.concatenate([x[2] for x in e1]+[np.full(len(x[0]),-1) for x in sup]); k=np.concatenate([x[3] for x in e1]+[x[2] for x in sup])
    ne=len(P); nb=len(B); Ja,Jb=arm(P,ia),-arm(P,np.maximum(ib,0)); Jb[ib<0]=0
    r=np.repeat(np.arange(ne*3),12); ca=(ia[:,None]*6+np.arange(6)); cb=(np.maximum(ib,0)[:,None]*6+np.arange(6)); col=np.concatenate([ca,cb],1); col=np.repeat(col[:,None,:],3,1).ravel(); J=sp.csr_matrix((np.concatenate([Ja,Jb],2).ravel(),(r,col)),shape=(ne*3,n*6))
    K=(J.T@(sp.bsr_matrix((k,np.arange(ne),np.arange(ne+1)),shape=(ne*3,ne*3)).tocsr()@J)).tocsc(); print("   matrix",K.shape,K.nnz,round(time.time()-T0),flush=True) 
    own=np.zeros((n,6,6)); np.add.at(own,ia,np.einsum("eji,ejk,ekl->eil",Ja,k,Ja)); q=ib>=0; np.add.at(own,ib[q],np.einsum("eji,ejk,ekl->eil",Jb[q],k[q],Jb[q])); ev=np.linalg.eigvalsh(own)[:,0]
    perm=(nested(ia[ib>=0],ib[ib>=0])[:,None]*6+np.arange(6)).ravel(); lo_=splu((K+1e-3*sp.eye(n*6,format="csc"))[perm][:,perm].tocsc(),permc_spec="NATURAL",options=dict(SymmetricMode=True),diag_pivot_thresh=0.0); print("   solved",lo_.L.nnz,round(time.time()-T0),flush=True)
    class lo:
        @staticmethod
        def solve(f): x=np.zeros_like(f); x[perm]=lo_.solve(f[perm]); return x
    f=np.zeros(n*6); f[2::6]=-kg*9.81*1.35; u=lo.solve(f)
    force=lambda u:np.einsum("eij,ej->ei",k,(J@u).reshape(-1,3)); Fo=np.linalg.norm(force(u),axis=1); kind=np.r_[np.zeros(nb,int),np.ones(ne-nb-sum(len(x[0]) for x in sup),int),np.full(len(hang),2),np.full(len(anchor),3),np.full(len(floor),4)]
    free_=(ev<1.); print(f"   {nb} bolts | trays that could still turn or shift by themselves {free_.sum()} | sag median {np.median(-u[2::6]):.1f}, 99 % {np.percentile(-u[2::6],99):.1f} mm | bolt force median {np.median(Fo[:nb]):.0f}, 99 % {np.percentile(Fo[:nb],99):.0f}, 99.9 % {np.percentile(Fo[:nb],99.9):.0f} N, over 75 N {(Fo[:nb]>75).sum()} | rod median {np.median(Fo[kind==2]):.0f}, 99 % {np.percentile(Fo[kind==2],99):.0f} N",flush=True)
    # one part fails: the most loaded ones and random ones
    rng=np.random.default_rng(0)
    for nme,kd in(("bolt",0),("rod",2)):
        ids=np.flatnonzero(kind==kd); pick=np.unique(np.r_[ids[np.argsort(-Fo[ids])[:15]],rng.choice(ids,15)]); peak=[]; drop=[]; loose=0; rows_=(pick[:,None]*3+np.arange(3)).ravel(); JJ=J[rows_].toarray().T; XX=np.stack([lo.solve(c_+1e-7*rng.random(len(c_))) for c_ in JJ.T],1); print('      batch',round(time.time()-T0),flush=True)
        for i_,e in enumerate(pick):
            Je,X=JJ[:,3*i_:3*i_+3],XX[:,3*i_:3*i_+3]; Ci=np.linalg.inv(k[e])-Je.T@X
            if np.linalg.cond(Ci)>1e10: loose+=1; continue
            u2=u+X@np.linalg.solve(Ci,Je.T@u); F2=np.linalg.norm(force(u2),axis=1); F2[e]=0; near=(F2[:nb]>Fo[:nb]*1.05); peak.append(F2[:nb][near].max() if near.any() else 0); drop.append(np.abs(u2-u)[2::6].max())
        print(f"      one {nme} fails ({len(pick)} tried): bolts nearby median {np.median(peak):.0f}, worst {np.max(peak):.0f} N | extra sag median {np.median(drop):.1f}, worst {np.max(drop):.1f} mm, over 20 mm {np.sum(np.array(drop)>20)}, loose {loose}")
    z_=cen[free_]; print(f'      loose trays: {np.mean(z_[:,2]>2600):.0%} above 2.6 m, median area {np.median(A[free_])*1e4:.0f} cm2; bolts over 75 N: {np.sum(np.abs(nn[B][Fo[:nb]>75][:,2])<.7)} on walls or steep faces of {(Fo[:nb]>75).sum()}'); return free_
print(f"== {t}: {n} trays, {len(hang)} rods, {len(anchor)} wall anchors, {len(ties)} ties through free walls")
r={}
for two in((False,True) if len(sys.argv)<4 else (sys.argv[3]=='2',)): print("  two bolts where the joint is 90 mm or longer" if two else "  one bolt per joint"); r[two]=solve(layout(two))
nt=np.unique(np.r_[pid//n,pid%n]); print(f"   joints {np.sum(ln>=50)}, of which long enough for two bolts {np.mean(ln[ln>=50]>=90):.0%} | {time.time()-T0:.0f} s")
