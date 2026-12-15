"""Full circumference, crest section topology, material slip and force balance."""
import numpy as np
from scipy.spatial.transform import Rotation
from .metrics_soft import solid_signals,norm,sample_indices,samples,signed_profile,boxgap
def barbs(p,inner):
    tris=p[inner]; angle=[];margin=[]
    for X,R in ((.0125,.01095),(.0255,.01145)):
        crossing=tris[(tris[:,:,0].min(1)<=X)&(tris[:,:,0].max(1)>X)]
        if len(crossing)==0:angle.append(0.);margin.append(None);continue
        nxt=np.roll(crossing,-1,axis=1)
        up=(crossing[:,:,0]<=X)&(nxt[:,:,0]>X)
        dn=(crossing[:,:,0]>X)&(nxt[:,:,0]<=X)
        seg=[]
        for mask in (up,dn):
            a,b=crossing[mask],nxt[mask]
            q=(X-a[:,0])/(b[:,0]-a[:,0])
            seg.append(a[:,1:]+q[:,None]*(b[:,1:]-a[:,1:])-[0,.287])
        a,b=seg;delta=b-a
        theta=np.arctan2(a[:,0]*b[:,1]-a[:,1]*b[:,0],(a*b).sum(axis=-1)).sum()
        s=np.clip(-(a*delta).sum(axis=1)/np.maximum(1e-24,(delta*delta).sum(axis=1)),0,1)
        angle.append(abs(theta))
        margin.append(float(np.min(norm(a+s[:,None]*delta))-R))
    return np.abs(np.array(angle)-2*np.pi)<1e-4,margin
def summarize(case,d,c):
    t=d['time_s'];x=d['particle_q'];pad=d['body_q'].astype(float);f=d['force_N'][:,2:].astype(float)
    hold=t>=2.38;push=(t>=.32)&(t<=1.53)
    start=np.flatnonzero(push)[0];j1,j2=np.searchsorted(t,[1.53,1.70])
    v,s=solid_signals(d,c,hold)
    sec=int(d['sectors'])
    center=x.reshape(len(x),-1,sec*2,3).mean(2,dtype=float)
    rim=x[:,:2*sec].astype(float)
    gap=.038-rim[:,:,0].min(1)
    gap_mean=.038-rim[:,:,0].mean(1)
    jaw_pos=pad[:,:,:3].reshape(len(x),2,4,3).mean(axis=2)[:,1]
    spacing=d['spacing'];off=float(d['grip_offset'])
    pos=np.searchsorted(spacing,off)
    u=(off-spacing[pos-1])/(spacing[pos]-spacing[pos-1])
    target=(1-u)*center[:,pos-1]+u*center[:,pos]
    slip=target[:,0]-jaw_pos[:,0]
    slip-=slip[start]
    path=np.concatenate([center[:,:pos],target[:,None]],axis=1)
    length=norm(np.diff(path,axis=1)).sum(axis=1)
    axis=target-center[:,0];axis/=np.maximum(1.e-20,norm(axis)[:,None])
    bow=norm(np.cross(path-center[:,:1],axis[:,None])).max(axis=1)
    axial=-f[:,:,0].sum(axis=1); grip=abs(f[:,:,1]).min(axis=1)
    faces=d['faces']
    inner=faces[((faces//sec)%2==0).all(axis=1)]
    held=[];margins=[]
    for points in x[hold]:
        ok,mm=barbs(points.astype(float),inner)
        held.append(ok)
        margins.extend([q for q in mm if q is not None])
    all_held=np.stack(held).all(0)
    edges=sample_indices(faces)
    n=len(x); overlap=np.zeros((n,3))
    rot=Rotation.from_quat(pad[:,:,3:].reshape(-1,4)).as_matrix().reshape(n,8,3,3)
    bot=pad[:,:,2]-np.sum(abs(rot[:,:,2,:])*d['pad_half'],axis=-1)
    jaw_gap=bot.min()-d['deck'][2]-d['deck_half'][2]
    for ii in range(0,n,12):
        pts=samples(x[ii:ii+12].astype(float),faces,edges)
        cut=(pts[:,:,0]>-.005)&(pts[:,:,0]<.061)
        mask=np.where(cut)
        near=pts[mask]
        if len(near):
            g=signed_profile(norm(near[:,1:]-[0,.287]),near[:,0],d['profile'])
            np.maximum.at(overlap[:,0],mask[0]+ii,-g)
        overlap[ii:ii+len(pts),1]=np.maximum(0,-np.min(boxgap(pts-d['deck'],d['deck_half']),axis=1))
        if c['jaws']:
            for j in range(8):
                # Sphere bound has radius greater than the pad half-diagonal.
                delta=pts-pad[ii:ii+len(pts),j,None,:3]
                subset=np.nonzero(np.sum(delta*delta,axis=-1)<.018**2)
                if len(subset[0]):
                    local=np.einsum('ti,tik->tk',delta[subset],rot[subset[0]+ii,j])
                    np.maximum.at(overlap[:,2],ii+subset[0],-boxgap(local,d['pad_half']))
    v.update(gap_max_m=gap,gap_mean_m=gap_mean,axial_N=axial,min_grip_N=grip,
        peak_jaw_N=norm(f).max(axis=1),shortening_m=length[start]-length,slip_m=slip,bow_m=bow,
        fit_overlap_m=overlap[:,0],floor_overlap_m=overlap[:,1],pad_overlap_m=overlap[:,2],
        jaw_x_m=jaw_pos[:,0],mouth_x_m=.038-gap_mean)
    s.update(best_push_gap_m=gap[push].min(),end_gap_m=gap[-1],hold_max_gap_m=gap[hold].max(),
        barbs_held=int(all_held.sum()),crest_margin_m=min(margins) if margins else None,
        free_jaw_N=norm(f[hold]).max(),peak_push_N=axial[push].max(),max_slip_m=abs(slip[push]).max(),
        max_shortening_m=(length[start]-length[push]).max(),max_bow_m=bow[push].max(),
        actual_pull_m=jaw_pos[j1,0]-jaw_pos[j2,0],mouth_retraction_m=gap_mean[j2]-gap_mean[j1],
        min_grip_N=grip[push].min(),jaw_deck_clearance_m=jaw_gap,
        fit_overlap_m=overlap[:,0].max(),floor_overlap_m=overlap[:,1].max(),
        pad_overlap_m=overlap[:,2].max(),peak_pad_overlap_s=t[overlap[:,2].argmax()])
    return v,s
