"""Dynamic clip verification. All geometry is computed in the local working clip frame."""
from pathlib import Path
import json
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from .metrics_rods import first,norm,material_points
def closest(a,b,c,d):
    def project(p,start,end):
        w=end-start
        s=np.sum((p-start)*w,axis=-1)/np.maximum(1.e-25,np.sum(w*w,axis=-1))
        return start+w*np.clip(s[:,None],0,1)
    l=np.stack([a,b,project(c,a,b),project(d,a,b)],axis=1)
    r=np.stack([project(a,c,d),project(b,c,d),c,d],axis=1)
    ij=np.arange(len(a)),np.argmin(norm(r-l),axis=1)
    return l[ij],r[ij]
def throat(t,xyz,phi,lips,pivots,origins,radius):
    surfaces=[]
    for j in range(2):
        r=Rotation.from_rotvec(phi[:,j,None]*np.array([1.,0.,0.])).as_matrix()
        local=lips[j]-pivots[j,1:]
        surfaces.append(np.einsum('tij,kj->tki',r[:,1:,1:],local)+origins[:,j,None,1:])
    (p,q),(a,b)=[np.moveaxis(item,1,0) for item in surfaces]
    l,r=closest(a,b,p,q)
    span=r-l;width=norm(span)
    nhat=np.stack([-span[:,1],span[:,0]],axis=1)/np.maximum(1.e-14,width[:,None])
    hs=[];tops=[];along=[];y=[];zs=[];valid=[]
    for pp,base,u,n in zip(xyz,l,span,nhat):
        half=.004+radius
        valid.append(np.all(np.diff(pp[:,0])>0) and pp[0,0]<-half and pp[-1,0]>half)
        xx=np.r_[0.,-half,half,pp[abs(pp[:,0])<half,0]]
        yz=np.stack([np.interp(xx,pp[:,0],pp[:,k]) for k in [1,2]],axis=1)
        signed=(yz-base)@n
        hs.append(signed[0]); tops.append(signed.max()+radius)
        along.append((yz[0]-base)@u/max(1.e-20,u@u))
        y.append(yz[0,0]);zs.append(yz[0,1])
    return dict(height_m=np.array(hs),jacket_top_m=np.array(tops),fraction=np.array(along),
                throat_m=width,y_m=np.array(y),z_m=np.array(zs),valid_axis=np.array(valid,dtype=int))
def distance_convex(A,B,v):
    """Euclidean line-segment distance to solid convex hull, for each row.

    SAT clipping for through-going segments, point-face and segment-edge
    distances for disjoint segments. A parallel face approach with both
    projected endpoints outside the face attains the same distance on an edge.
    """
    H=ConvexHull(v)
    N=H.equations[:,:3]; d=H.equations[:,3]
    D=B-A
    p=A@N.T+d; slope=D@N.T
    hits=-p/np.where(abs(slope)>1e-15,slope,1.)
    begin=np.maximum(0,np.max(np.where(slope<-1e-15,hits,-np.inf),axis=1))
    end=np.minimum(1,np.min(np.where(slope>1e-15,hits,np.inf),axis=1))
    in_hull=(end>=begin)&(~np.any((abs(slope)<=1e-15)&(p>0),axis=1))
    best=np.where(in_hull,0.,np.inf)
    for point in (A,B):
        signed=point@N.T+d
        proj=point[:,None,:]-signed[:,:,None]*N[None,:,:]
        inside=np.all(np.einsum('nfi,gi->nfg',proj,N)+d<1.e-12,axis=-1)
        best=np.minimum(best,np.min(np.where(inside,abs(signed),np.inf),axis=1))
    edges=np.unique(np.sort(H.simplices[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
    C=v[edges[:,0]]; E=v[edges[:,1]]-C
    W=A[:,None,:]-C
    aa=(D*D).sum(axis=1)[:,None];bb=D@E.T;cc=(E*E).sum(axis=1)
    dd=np.einsum('nki,ni->nk',W,D);ee=np.einsum('nki,ki->nk',W,E)
    den=aa*cc-bb*bb
    u=np.clip((bb*ee-cc*dd)/np.maximum(den,1e-30),0,1)
    w=np.clip((bb*u+ee)/cc,0,1)
    u=np.clip((bb*w-dd)/aa,0,1)
    edge=norm(W+u[...,None]*D[:,None,:]-w[...,None]*E)
    return np.minimum(best,edge.min(axis=1))
def base_gap(a,b,radius):
    """True minimum segment-to-convex-pieces distance minus radius, capped at 3 mm."""
    folder=Path(__file__).resolve().parent/'inputs'
    spec=json.loads((folder/'05.json').read_text())
    res=np.full(len(a),.003)
    lo=np.minimum(a,b);hi=np.maximum(a,b)
    with np.load(folder/'05.npz') as db:
        for item in spec['pieces']:
            if item['body']!=-1 or item['holder']!='CableHolder001_01':continue
            v=db[item['key']]
            pairs=np.where(np.all(np.maximum(lo-v.max(axis=0),v.min(axis=0)-hi)<radius+.003,axis=2))
            if not len(pairs[0]):continue
            A=a[pairs];B=b[pairs]
            for k in range(0,len(A),2048):
                bound=distance_convex(A[k:k+2048],B[k:k+2048],v)-radius
                np.minimum.at(res,pairs[0][k:k+2048],bound)
    return res
def summarize(case,d,c):
    t=d['time_s'];q=d['body_q'].astype(float);radius=c['radius_m']
    a,b,x,jump,edge=material_points(q[:,d['rod_ids']],d['rest'])
    hinge=q[:,d['hinge_ids']];piv=d['pivots']
    phi=2*np.arctan2(hinge[:,:,3],hinge[:,:,6]);phi=(phi+np.pi)%(2*np.pi)-np.pi
    ang=abs(np.rad2deg(phi)).max(axis=1)
    w=d['window'];i=w[0];j=w[-1]
    v=throat(t,x[:,w],phi,d['lips'],piv,hinge[:,:,:3],radius)
    base=base_gap(a[:,i:j],b[:,i:j],radius)
    z=q[:,int(d['tool_id']),2]
    press=norm(d['force_N'][:,-1]);active=np.flatnonzero(press>.001)
    open_at=np.flatnonzero(ang>2);cross=np.flatnonzero(v['height_m']<0)
    high=np.flatnonzero(v['jacket_top_m']>=0)
    clear=int(high[-1]+1) if len(high) else 0
    release=int(active[-1]+1) if len(active) else len(t)
    order=bool(len(active) and len(open_at) and len(cross) and active[0]<open_at[0]<cross[0]<=clear<release<len(t))
    passes=bool(len(cross) and 0<=v['fraction'][cross[0]]<=1 and v['throat_m'][cross[0]]>=.95*2*radius)
    valid=bool(np.all(v['valid_axis']))
    held=bool(release<len(t) and np.all(v['jacket_top_m'][release:]<0) and np.max(abs(v['y_m'][release:]))<.008)
    err=norm(np.stack([a[:,0],b[:,0],a[:,-1],b[:,-1]],1)-d['rest'][[0,1,-2,-1]]).max(axis=1)
    closed=(ang<=2)&(v['throat_m']<2*radius)
    moved=norm(x[:,[i,j]]-x[:1,[i,j]]).max(axis=0)
    drift=norm(hinge[:,:,:3]-piv).max(axis=1)
    v.update(time_s=t,tool_N=press,pivot_error_m=drift,angle1_deg=np.rad2deg(phi[:,0]),
        angle2_deg=np.rad2deg(phi[:,1]),base_gap_m=base,max_jump=jump,tool_z_m=z,capacity=d['contact_counts'][:,0])
    s=dict(clamp_error_m=err.max(),length_m=norm(np.diff(d['rest'],axis=0)).sum(),former_support_free_m=moved.min(),
        sequence=int(order and valid and v['height_m'][0]>0),passes_throat=int(passes),held_below=int(held),
        closed_025=int(np.all(closed[t>t[-1]-.25]) and np.any(~closed)),
        after_release_s=t[-1]-t[release] if release<len(t) else 0.,
        retract_m=z[-1]-z.min(),final_base_gap_m=base[-1],min_base_gap_m=base.min(),
        peak_flap_deg=ang.max(),hinge_pivot_error_m=drift.max(),peak_jump=jump.max(),max_edge_strain=edge.max(),
        capacity_hit=int(np.any(v['capacity']>=d['capacities'][0])),peak_tool_N=press.max(),peak_tool_s=t[press.argmax()],
        peak_angles_deg=abs(np.rad2deg(phi)).max(axis=0),first_load_s=t[active[0]] if len(active) else None,
        open_s=t[open_at[0]] if len(open_at) else None,center_cross_s=t[cross[0]] if len(cross) else None,
        throat_cross_m=v['throat_m'][cross[0]] if len(cross) else None,axis_valid=int(valid),
        clear_s=t[clear] if clear<len(t) and clear else None,throat_end_m=v['throat_m'][-1],
        margin_end_m=-v['jacket_top_m'][-1],peak_contacts=v['capacity'].max(),
        tool_release_s=t[release] if release<len(t) else None)
    return v,s
