"""Independent geometric reduction; no Newton import. Coordinates in m, xyzw."""
import numpy as np

def norm(x): return np.linalg.norm(x,axis=-1)
def material_points(q,rest):
    """Return discontinuous segment endpoints and continuous node estimates."""
    r=q[...,3:7].astype(float)
    r/=np.linalg.norm(r,axis=-1,keepdims=True)
    x,y,z,w=np.moveaxis(r,-1,0)
    axis=np.stack([2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y)],axis=-1)
    L=norm(np.diff(rest,axis=0))
    starts=q[...,:3]-.5*L[:,None]*axis
    ends=q[...,:3]+.5*L[:,None]*axis
    nodes=np.concatenate([starts[:,:1],(ends[:,:-1]+starts[:,1:])/2,ends[:,-1:]],axis=1)
    gap=starts[:,1:]-ends[:,:-1]
    jump=norm(gap)/(.5*(L[:-1]+L[1:]))
    edge=abs(norm(np.diff(nodes,axis=1))/L-1)
    return starts,ends,nodes,jump.max(axis=1),edge.max(axis=1)
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def segdist(pt,a,b):
    d=b-a
    h=((pt-a)*d).sum(axis=-1)/np.maximum(1e-25,(d*d).sum(axis=-1))
    return norm(pt-a-np.clip(h,0,1)[...,None]*d)
def planar_gap(starts,ends,radius,skip=2):
    """Exact XZ segment distance; projection is a lower bound on 3D clearance."""
    a=starts[...,[0,2]];b=ends[...,[0,2]]
    i,j=np.triu_indices(a.shape[1],skip)
    # Cull by bounding box with a valid finite upper bound from a near-neighbour pair.
    out=[]
    for t in range(0,len(a),64):
        s,e=a[t:t+64],b[t:t+64]
        lower=np.minimum(s,e);upper=np.maximum(s,e)
        ub=norm(e[:,i[0]]-s[:,j[0]])
        dx=np.maximum(lower[:,i,0]-upper[:,j,0],lower[:,j,0]-upper[:,i,0])
        dz=np.maximum(lower[:,i,1]-upper[:,j,1],lower[:,j,1]-upper[:,i,1])
        k,r=np.nonzero(np.maximum(dx,dz)<=ub[:,None]+1e-10)
        p,q,u,v=s[k,i[r]],e[k,i[r]],s[k,j[r]],e[k,j[r]]
        crossed=(cross(q-p,u-p)*cross(q-p,v-p)<0)&(cross(v-u,p-u)*cross(v-u,q-u)<0)
        gaps=np.minimum.reduce([segdist(p,u,v),segdist(q,u,v),segdist(u,p,q),segdist(v,p,q)])
        gaps[crossed]=0
        np.minimum.at(ub,k,gaps)
        out.append(ub-2*radius)
    return np.concatenate(out)
def side_clear(pts,center,side):
    dz=pts[...,2]-center[2]
    x=pts[...,0]-center[0]
    forwards=(x[:,:-1]<=0)&(x[:,1:]>0)
    backwards=(x[:,:-1]>0)&(x[:,1:]<=0)
    good=(np.sum(forwards,axis=1)==1)&(~np.any(backwards,axis=1))
    out=np.full(len(x),-1.)
    i,j=np.nonzero(forwards&good[:,None])
    out[i]=side*(dz[i,j]-x[i,j]*(dz[i,j+1]-dz[i,j])/(x[i,j+1]-x[i,j]))
    return out
def first(t,mask):
    i=np.flatnonzero(mask)
    return float(t[i[0]]) if len(i) else None
def peak(t,v):
    i=int(np.argmax(v));return float(t[i])
def summarize(case,d,c):
    t=d['time_s'];rest=d['rest'];radius=c['radius_m']
    q=d['body_q'][:,d['rod_ids']]
    a,b,x,jump,edge=material_points(q,rest)
    z=np.minimum(a[...,2],b[...,2]).min(axis=1)-radius
    v=dict(time_s=t,lowest_m=z,max_joint_jump_ratio=jump,max_edge_strain=edge)
    s=dict(max_edge_strain=edge.max(),max_joint_jump_ratio=jump.max(),
           peak_jump_s=peak(t,jump),peak_strain_s=peak(t,edge))
    if case=='03':
        targets=np.broadcast_to(rest[[0,1,-2,-1]],(len(t),4,3)).copy()
        targets[:,2:,0]+=d['shift'][:,None]
        measured=np.stack([a[:,0],b[:,0],a[:,-1],b[:,-1]],axis=1)
        stroke=np.ptp(x[:,-1,0])
        anchor=norm(measured-targets).max(axis=1)
        v.update(anchor_error_m=anchor,carriage_x_m=x[:,-1,0],clearance_m=z-c['deck_z_m'])
        s.update(anchor_error_m=anchor.max(),stroke_m=stroke,stroke_error_m=abs(stroke-.58),
             bottom_excursion_m=np.ptp(z),min_clearance_m=z.min()-c['deck_z_m'],
             bottom_tail_range_m=np.ptp(z[t>=5.5]),peak_height_s=peak(t,z),
             tail_return_error_m=np.mean(z[t>=5.8])-np.mean(z[(t>.4)&(t<.6)]))
    elif case=='04':
        ctr=d['centers'];load=norm(d['force_N'].astype(float))
        hold=t>6.5
        penetration=[];hit=[];side=[]
        for j in range(3):
            p=ctr[j]
            gap=np.minimum.reduce([segdist(c0,a,b).min(axis=1) for c0 in p])-c['peg_radius_m']-radius
            pen=np.maximum(-gap,0)
            needed=(c['peg_radius_m']**2-c['waist_m']**2)**.5
            margin=side_clear(x,p.mean(axis=0),[1,-1,1][j])-needed
            v[f'load_{j+1}_N']=load[:,j];v[f'peg{j+1}_overlap_m']=pen;v[f'pin{j+1}_margin_m']=margin
            penetration.append(float(pen.max()));hit.append(first(t,load[:,j]>.05))
            side.append(margin[hold].min())
        op=np.maximum(abs(a[...,1]-ctr[0,:,1].mean()),abs(b[...,1]-ctr[0,:,1].mean())).max(axis=1)
        anchor=norm(x[:,[0,-1]]-d['control']).max(axis=1)
        gap=planar_gap(a,b,radius)
        v.update(nonadjacent_gap_m=gap,anchor_error_m=anchor,out_of_plane_m=op,contacts=d['contact_counts'][:,0])
        s.update(anchor_error_m=anchor.max(),out_of_plane_m=op.max(),min_hold_N=load[hold].min(),
            ordered=int(None not in hit and hit[0]<hit[1]<hit[2]),side_margin_m=min(side),
            peg_penetration_m=max(penetration),nonadjacent_gap_m=gap.min(),
            first_load_s=hit,hold_min_N=load[hold].min(axis=0).tolist(),hold_mean_N=load[hold].mean(axis=0).tolist(),
            hold_sd_N=load[hold].std(axis=0).tolist(),peak_load_N=load.max(axis=0).tolist(),
            capacity_hit=int(np.max(v['contacts'])>=d['capacities'][0]),contacts_max=v['contacts'].max(),
            peak_penetration_s=[peak(t,v[f'peg{j+1}_overlap_m']) for j in range(3)])
    return v,s
