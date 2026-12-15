"""Check topological carry and unloading without using camera images or drive state as outcome."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
def norm(v):return np.linalg.norm(v,axis=-1)
def lock_state(q,fabric,scale=1.):
    n=(len(fabric)-1)//2
    rot=Rotation.from_quat(q[:,1:,3:].reshape(-1,4))
    b=q[:,1:,:3]+rot.apply([0.,scale*.00215,scale*.0001]).reshape(q.shape[0],-1,3)
    nbr=n+np.arange(n)[:,None]+np.array([0,1])
    u=np.einsum('tnep,npk->tnek',b[:,nbr]-b[:,:n,None],fabric[:n])
    l=(u[:,:,0,0]<0)&(u[:,:,1,0]>0)&(u[:,:,:,1]>.00012*scale).all(axis=2)&(abs(u[:,:,:,0])<.00289*scale).all(axis=2)&(abs(u[:,:,:,2])<.0018*scale).all(axis=2)
    return l,u[:,:,:,1]
def events(cond,coord,t,sign):
    ok=cond.any(axis=0)
    first=np.argmax(cond,axis=0)
    order=int(ok.all() and (sign*np.diff(first)>0).all() and (np.diff(coord[first])>0).all())
    return order,[t[i] if valid else None for valid,i in zip(ok,first)]
def summarize(case,d,c):
    t=d['time_s'];hold=(t>=1.22)&(t<=1.36);late=t>=2.52
    restart=c.get('loaded_restart',False)
    if restart:hold=t>=.1;late=t>=.18
    q=d['body_q'];contact=d['force_N'];ext=d['external_N'];f=d['fabric']
    n=(len(f)-1)//2
    lock,y=lock_state(q,f)
    count=lock.sum(axis=1)
    err,idx=cKDTree(d['guide']).query(q[:,0,:3]);coord=d['path'][idx]
    F=norm(contact[:,0])
    carry=-np.einsum('tnj,nj->tn',contact[:,1:].astype(float),f[:,:,1])*d['side']
    R=Rotation.from_quat(q[hold,0,3:]).as_matrix()
    tang=R[:,:,0];side=R[:,:,1];ref=np.array([0.,1.,0.])-tang*tang[:,1:2]
    ref/=norm(ref)[:,None]
    dot=lambda x,y:np.sum(x*y,axis=-1)
    roll=np.rad2deg(np.arctan2(dot(tang,np.cross(ref,side)),dot(ref,side)).mean())
    hdg=np.rad2deg(np.arccos(np.clip(Rotation.from_quat(q[0,0,3:]).as_matrix()[:,0]@tang.mean(axis=0),-1,1)))
    close,t_close=events(lock&(t[:,None]<1.12),coord,t,1)
    opening,t_open=events((y.max(axis=2)<-.0001)&(t[:,None]>=1.43),coord,t,-1)
    m=np.r_[.022,np.full(2*n+1,.0018)]
    i,j=np.where(hold)[0][[0,-1]]
    dx=np.diff(q[:,:,:3].astype(float),axis=0,prepend=q[:1,:,:3])
    delta=m[:,None]*(dx[j]-dx[i])*c['steps_per_s']/(t[j]-t[i])
    defect=norm(delta-(ext+contact)[i+1:j+1].mean(axis=0,dtype=float))
    hit=int(np.any((d['contact_counts']>=d['capacities'])&(d['capacities']>0)))
    feed=y[t<=1.12].min(axis=2).max(axis=0).min()
    s=dict(initial_engaged=count[0],proof_ok=int(np.allclose(d['load_N'][hold],.06)),drop_m=q[0,0,2]-q[:,0,2].min(),
        heading_deg=hdg,roll_deg=roll,max_track_error_m=err.max(),min_exit_m=coord[hold].min()-d['station'][n-1],
        slider_hold_peak_N=F[hold].max(),min_peak_insertion_m=feed,
        min_hold=count[hold].min(),max_hold=count[hold].max(),max_engaged=count.max(),
        weakest_mean_N=carry[hold].mean(axis=0).min(),mean_hold_N=carry[hold].mean(),
        close_order=close,open_order=opening,first_close_s=t_close,first_open_s=t_open,
        max_late=count[late].max(),late_cross_m=y[late].max(),return_error_m=norm(q[-1,0,:3]-d['guide'][0]),
        capacity_hit=hit,list_overflow=int(d['body_list_overflow'].max()),
        hold_defect_over_proof=defect[1:].max()/.06,max_tooth_step_m=norm(dx[:,1:]).max(),
        slider_peak_N=F.max(),pull_peak_N=norm(ext[:,0]).max(),max_hold_cross_m=y[hold].max(),
        min_hold_cross_m=y[hold].min(),plain_control_ok=int(feed>.00015 and count[hold].max()==0 and y[hold].max()<-.0002),
        peak_contacts=d['contact_counts'][:,0].max())
    v=dict(time_s=t,control_m=d['command_s_m'],proof_N=d['load_N'],slider_s_m=coord,track_error_m=err,
        locked=count,min_cross_m=y.min(axis=(1,2)),max_cross_m=y.max(axis=(1,2)),slider_reaction_N=F,
        weakest_reaction_N=carry.min(axis=1),mean_tooth_N=carry.mean(axis=1),pull_N=norm(ext[:,0]),
        contacts=d['contact_counts'][:,0])
    if restart:
        for key in ('close_order','open_order','first_close_s','first_open_s','return_error_m','min_peak_insertion_m','drop_m','heading_deg','max_late','late_cross_m','plain_control_ok'):
            s.pop(key,None)
        early=(t>0)&(t<=.05)
        s.update(first50_min=count[early].min(),first50_weakest_N=carry[early].mean(axis=0).min(),
                 first50_max_slider_N=F[early].max(),plain_held=int(count[hold].max()>0),end_locked=count[-1])
    return v,s
