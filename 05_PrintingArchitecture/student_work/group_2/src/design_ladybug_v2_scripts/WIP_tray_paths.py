# Stage 8b study, off the canvas (2026-12-30): one path per layer for three test trays. Reads exported arrays; run with env mas26_t1.
"""Three test trays (flat, wall-to-ceiling curve, deepest relief): one open path per layer = face, shared side wall, back
with U ribs. Checks: one piece, turns, step between layers (overhang), clearances, weight and hours."""
import sys, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
S,t=sys.argv[1],sys.argv[2]; LH,BW,RHO=1.3,3.0,1.27e-6
g=np.load(f"{S}/sb_{t}.npz"); L=np.load(f"{S}/lab_{t}.npz"); V,Q,N,mid,area,iw,cav=[g[k] for k in("V","Q","normal","mid","area","is_wall","cavity")]
lab,b,bad,sz,up=[L[k] for k in("label","b","bad","sizes","up")]; n=len(b); A=np.bincount(lab,area,n)
cen=np.stack([np.bincount(lab,mid[:,k]*area,n) for k in range(3)],1)/A[:,None]; nn=np.stack([np.bincount(lab,N[:,k]*area,n) for k in range(3)],1)/A[:,None]
flat=np.linalg.norm(nn,axis=1); wall=np.bincount(lab,iw*area,n)/A; tilt=np.abs(nn[:,2])/flat
ok=(bad<.01)&(sz[:,2]>150)&(A>.045)
edge=(cen[:,0]>1200)&(cen[:,0]<14400)&(cen[:,1]>1200)&(cen[:,1]<13200)
pick={}
pick["flat"]=int(np.argmax(np.where(ok&edge&(wall<.1),flat,0)))
near=np.hypot(np.maximum(0,np.abs(cen[:,0]-12600)-0),np.maximum(0,np.abs(cen[:,1]-6900)-2300))
pick["wall-to-ceiling curve"]=int(np.argmin(np.where(ok&(near<500)&(cen[:,2]>2500),np.abs(tilt-.7)+(1-np.clip(1-flat,0,.08)*5),9)))
pick["deepest relief"]=int(np.argmin(np.where(ok&edge&(wall<.1)&(b==0),flat,9)))
RN={}
T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); fT=np.tile(np.arange(len(Q)),2)
def slice_(tri,o,u):
    d=(V[tri]-o)@u; d=np.where(np.abs(d)<1e-6,1e-6,d); hit=(d.min(1)<0)&(d.max(1)>0); tri,d=tri[hit],d[hit]; seg=[]
    for i,j in((0,1),(1,2),(2,0)):
        m=(d[:,i]<0)!=(d[:,j]<0); w=(d[:,i]/(d[:,i]-d[:,j]))[:,None]; p=V[tri[:,i]]*(1-w)+V[tri[:,j]]*w; seg.append((m,p))
    M=np.stack([s[0] for s in seg],1); P=np.stack([s[1] for s in seg],1)
    return P[M].reshape(-1,2,3)
def chain(seg,c):
    k=np.round(seg*50).astype(np.int64); u_,inv=np.unique(k.reshape(-1,k.shape[2]),axis=0,return_inverse=True); inv=inv.reshape(-1,2); pts=np.zeros((len(u_),seg.shape[2])); pts[inv.reshape(-1)]=seg.reshape(-1,seg.shape[2])
    nb={}
    for a,b_ in inv.tolist():
        if a!=b_: nb.setdefault(a,[]).append(b_); nb.setdefault(b_,[]).append(a)
    s0=int(np.argmin(np.linalg.norm(pts-c,axis=1))); out=[s0]
    for side in(0,1):
        if side>=len(nb[s0]): continue
        prev,cur=s0,nb[s0][side]; part=[]
        while cur is not None and cur!=s0: 
            part.append(cur); nx=[q for q in nb[cur] if q!=prev]; prev,cur=cur,(nx[0] if nx else None)
        out=out+part if side==0 else part[::-1]+out
        if side==0 and cur==s0: break
    return pts[out]
def resample(p,step):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; m=max(2,int(np.ceil(d[-1]/step))+1); s=np.linspace(0,d[-1],m); return np.stack([np.interp(s,d,p[:,k]) for k in range(p.shape[1])],1)
def smooth(p,k):   # the design surface is smooth; the 60 mm facets are not
    if len(p)<2*k+3: return p
    q=np.vstack([2*p[0]-p[k:0:-1],p,2*p[-1]-p[-2:-k-2:-1]]); w=np.hanning(2*k+3)[1:-1]; w/=w.sum(); return np.stack([np.convolve(q[:,i],w,"valid") for i in range(2)],1)
def back(face,D):
    lo,hi=face.min(0)-D-15,face.max(0)+D+15; h=1.5; xs,ys=np.arange(lo[0],hi[0],h),np.arange(lo[1],hi[1],h); X,Y=np.meshgrid(xs,ys)
    dist,idx=cKDTree(face).query(np.stack([X.ravel(),Y.ravel()],1)); tan=np.gradient(face,axis=0); dv=np.stack([X.ravel(),Y.ravel()],1)-face[idx]
    side=tan[idx,0]*dv[:,1]-tan[idx,1]*dv[:,0]
    f=np.where((side<0)|(idx==0)|(idx==len(face)-1),-1.,1.); sd=(dist*f).reshape(X.shape)
    fig=plt.figure(); cs=plt.contour(X,Y,np.where(sd<0,0,sd),[D]); segs=cs.allsegs[0]; plt.close(fig)
    p=max(segs,key=len)
    ix=cKDTree(face).query(p)[1]
    if ix[ix.size//4]>ix[-ix.size//4]: p=p[::-1]
    ix=cKDTree(face).query(p)[1]; m=(ix>1)&(ix<len(face)-2); q=np.flatnonzero(m); p=p[q[0]:q[-1]+1]
    return resample(p,2.0)
def turns(p):
    d=np.diff(p,axis=0); d=d[np.linalg.norm(d,axis=1)>.05]; a=np.arctan2(d[:,1],d[:,0]); return np.degrees(np.abs((np.diff(a)+np.pi)%(2*np.pi)-np.pi))
fig,ax=plt.subplots(1,3,figsize=(16,5)); print("==",t)
for col,(name,k) in enumerate(pick.items()):
    u=up[k]/np.linalg.norm(up[k]); d=nn[k]-u*(nn[k]@u); d/=np.linalg.norm(d); w=np.cross(d,u); c=cen[k]
    f=np.flatnonzero(lab==k); pw=(V[Q[f]].reshape(-1,3)-c)@w; we=np.percentile(pw,[3,97]); D=float(np.average(cav[f],weights=area[f])); H=min(200.,sz[k,2])
    loc=np.linalg.norm(mid-c,axis=1)<650; tri=T[loc[fT]]
    lay=[]; al=[]; tot=0; ribs_n=None; worst=[0,0,0,9e9]; lens=[]; fl=[]
    # every 4th layer is enough for lengths and checks; the step between layers is scaled to one layer
    step=4; hs=np.arange(-H/2+LH/2,H/2,LH*step); prev=None; hs=np.r_[hs[len(hs)//2],hs]; first=True
    for h in hs:
        seg=slice_(tri,c+u*h,u)-c; s2=np.stack([seg@w,seg@d],2); s2=s2[(np.abs(s2[:,:,0]).max(1)<we.max()+260)]
        p=chain(s2,np.zeros(2)); p=smooth(resample(p,2.5),9)
        if p[0,0]>p[-1,0]: p=p[::-1]
        own=lab[cKDTree(mid[loc]).query(c+p[:,:1]*w+p[:,1:]*d+u*h)[1].astype(int)] if False else lab[np.flatnonzero(loc)[cKDTree(mid[loc]).query(c+p[:,:1]*w+p[:,1:]*d+u*np.clip(h,-H/2+30,H/2-30))[1]]]==k
        r_=np.flatnonzero(np.diff(np.r_[0,own.astype(int),0])); run=[(r_[q+1]-r_[q],r_[q],r_[q+1]) for q in range(0,len(r_),2)]
        if not run: continue
        # one tray = one stretch of the line: gaps under 90 mm come from the coarse faces
        big=max(run); lo,hi=big[1],big[2]-1
        for l_,a0,a1 in run[::-1]:
            if a1<=lo and lo-a1<36: lo=a0
        for l_,a0,a1 in run:
            if a0>hi and a0-hi<36: hi=a1-1
        face=p[lo:hi+1]
        # back is on the solid side: away from the room (face normal d points into the room); side<0 of a left-to-right run
        bk=back(face,D); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(bk,axis=0),axis=1))]
        ribs_n=RN.setdefault(k,max(1,int(round(s[-1]/110))))
        tr=cKDTree(face); path=[]; at=[(j+.5)/ribs_n*s[-1] for j in range(ribs_n)]; j0=0
        for q in at:
            a_,b_=np.searchsorted(s,[q-BW/2,q+BW/2]); m_=np.array([np.interp(q,s,bk[:,0]),np.interp(q,s,bk[:,1])]); r,ix=tr.query(m_); dr=(face[ix]-m_)/r; tb=np.array([-dr[1],dr[0]]); tb*=np.sign(tb@(bk[min(b_,len(bk)-1)]-bk[a_-1])); reach=r-BW
            A1,B1=m_-tb*BW/2,m_+tb*BW/2
            path+=[bk[j0:a_],resample(np.array([A1,A1+dr*reach]),2.5),resample(np.array([B1+dr*reach,B1]),2.5)]; j0=b_
        path.append(bk[j0:]); bkr=np.vstack(path)
        side=resample(np.array([face[-1],bkr[-1]]),2.5)
        full=np.vstack([face,side[1:-1],bkr[::-1]]); lens.append(np.linalg.norm(np.diff(full,axis=0),axis=1).sum())
        tn=turns(full); worst[0]=max(worst[0],tn.max()); worst[1]=max(worst[1],np.linalg.norm(np.diff(full,axis=0),axis=1).max())
        if prev is not None:
            ov=cKDTree(prev).query(face[4:-4])[0]/step; al.append(np.degrees(np.arctan(ov/LH)))
        prev=None if first else resample(p,.5)
        if first: first=False; lens.pop(); continue
        lay.append(full); fl.append(np.linalg.norm(np.diff(face,axis=0),axis=1).sum())
    al=np.concatenate(al); worst[2]=np.percentile(al,99); m=np.mean(lens); layers=int(H/LH); foot=np.ptp(np.vstack(lay),axis=0)
    base=3*np.mean([0.5*abs(np.dot(q[:,0],np.roll(q[:,1],1))-np.dot(q[:,1],np.roll(q[:,0],1))) for q in lay])*LH   # 3 solid layers close the end
    kg=(m*layers*BW*LH+base)*RHO; hr=[(m*layers+base/(BW*LH))/v/3600 for v in(20,10)]
    fa=lay[len(lay)//2]; ar=A[k]
    # today's tray: same face, flat back behind its deepest point, four side walls
    P=V[np.unique(Q[f])]-c; e=nn[k]/np.linalg.norm(nn[k]); dp=P@e; ext=[np.ptp(P@w),np.ptp(P@u)]; deep=(dp-dp.min()).mean()+20
    old=(ar*1e6+ext[0]*ext[1]+2*(ext[0]+ext[1])*deep)*BW*RHO
    print(f"{name}: tray {k}, face {ar:.3f} m2, footprint {foot.max():.0f} x {foot.min():.0f}, {H:.0f} high = {layers} layers, cavity {D:.0f}, {ribs_n} ribs, path {m:.0f} mm/layer | max turn {worst[0]:.0f}, max gap {worst[1]:.1f} mm, lean 99 % {worst[2]:.0f} deg, over 30: {np.mean(al>30):.1%} | sliced face {np.mean(fl)*H/1e6:.3f} m2 | {kg:.2f} kg ({kg/ar:.1f} kg/m2), {hr[0]:.1f}-{hr[1]:.1f} h | today's tray {old:.2f} kg")
    ax[col].plot(*fa.T,lw=2.2,color="#2b6ca3",solid_capstyle="round"); ax[col].set_aspect("equal"); ax[col].set_title(f"{t}: {name}\n{kg:.2f} kg, {layers} layers"); ax[col].grid(alpha=.3)
plt.tight_layout(); plt.savefig(f"{S}/paths_{t}.png",dpi=70)
