"""Sample the entire ribbon and fixtures; separate lid/pad and lid/sheet reactions."""
import numpy as np
from .metrics_soft import balance,boxgap,norm,localvec,sample_indices,samples
def overlap(x,d,bodies,tips,c):
    f=d['faces'];edges=sample_indices(f);ref=d['rest'][f]
    area=norm(np.cross(ref[:,1]-ref[:,0],ref[:,2]-ref[:,0]))
    ratios=[];fo=[];bo=[];po=[];w=[]
    r=c['thick_m']*.5
    for i in range(0,len(x),48):
        a=x[i:i+48].astype(float)
        tri=a[:,f]
        ratios.extend((norm(np.cross(tri[:,:,1]-tri[:,:,0],tri[:,:,2]-tri[:,:,0]))/area).min(axis=1))
        pts=samples(a,f,edges)
        pad=tips[i:i+len(a)]
        local=localvec(pts,bodies[i:i+len(a)])
        bo.extend(r-boxgap(local-[-.004,0.,0.],[.004,.01415,.00048]).min(axis=1))
        po.extend(r+.012-np.minimum.reduce([norm(pts-pad[:,k:k+1]).min(axis=1) for k in range(3)]))
        fo.extend(r-np.minimum.reduce([boxgap(pts-p,h).min(axis=1) for p,h in d['fixed']]))
        w.extend(.012-np.minimum.reduce([boxgap(pad-p,h).min(axis=1) for p,h in d['fixed']]))
    return [np.array(ratios),*[np.maximum(0.,z) for z in (fo,bo,po,w)]]
def summarize(case,d,c):
    t=d['time_s'];x=d['particle_q'];y=d['body_q']
    bar=y[:,int(d['lid_id'])];tips=y[:,d['tip_ids'],:3]
    pre=np.argmin(abs(t-1.08))
    hold=t>=2.56
    pull=[np.argmin(abs(t-k)) for k in (1.86,2.08)]
    feed=(t>.34)&(t<1.01)
    press=(t>1.09)&(t<1.75)
    v,s=balance(d,c,d['masses'],hold)
    edge=x[:,-11:]
    depth=edge[:,:,0]+.0025
    r,fo,bo,po,w=overlap(x,d,bar,tips,c)
    angle=np.rad2deg(np.unwrap(2*np.arctan2(bar[:,4],bar[:,6])))
    pivot=norm(bar[:,:3]-d['hinge'])
    F=d['force_N'];rig=d['rigid_force_N'];pad=F-rig
    grip=np.minimum(pad[:,0,2],-pad[:,1,2])
    fbar=pad[:,3,2]
    # Only the dynamic lid can contribute to the rigid contact signal on this kinematic fingertip.
    index=norm(rig[:,2])
    padgap=norm(tips[:,0]-tips[:,1])-.024
    v.update(time_s=t,min_depth_m=depth.min(axis=1),mean_depth_m=depth.mean(axis=1),
        skew_m=np.ptp(depth,axis=1),lid_angle_deg=angle,tip_grip_N=grip,lid_sheet_z_N=fbar,
        index_lid_N=index,pivot_error_m=pivot,area_ratio_min=r,pad_gap_m=padgap,
        overlap_fixed_m=fo,overlap_lever_m=bo,overlap_hand_m=po,pad_fixture_overlap_m=w,
        index_total_N=norm(F[:,2]),left_x_m=np.mean(tips[:,:2,0],axis=1))
    close=np.where((t>=1.09)&(angle<4))[0]
    s.update(min_pad_gap_m=padgap.min(),pad_fixture_overlap_m=w.max(),depth_before_m=depth[pre].min(),
        skew_press_m=np.ptp(depth[press],axis=1).max(),grip_min_N=grip[feed].min(),
        free_tip_peak_N=norm(F[hold,:3]).max(),free_depth_m=depth[hold].min(),free_angle_deg=abs(angle[hold]).max(),
        lid_min_reaction_N=fbar[hold].min(),index_peak_N=index[press].max(),index_total_peak_N=norm(F[press,2]).max(),
        pre_angle_deg=angle[pre],min_area_ratio=r.min(),fixture_overlap_m=fo.max(),lid_overlap_m=bo.max(),
        pad_overlap_m=po.max(),lateral_m=abs(edge[hold,:,1]).max(),hold_zlow_m=edge[hold,:,2].min(),
        hold_zhigh_m=edge[hold,:,2].max(),pivot_error_m=pivot.max(),list_overflow=int(d['body_list_overflow'].max()),
        retreat_under_pull_m=np.mean(depth[pull[0]]-depth[pull[1]]),
        actual_pad_pull_m=np.mean(tips[pull[0],:2,0]-tips[pull[1],:2,0]),
        grip_peak_N=grip[feed].max(),release_drift_m=np.ptp(depth[hold],axis=0).max(),
        angle_end_deg=angle[-1],free_end_depth_edges_m=depth[-1,[-1,0]],
        first_closed_s=t[close[0]] if len(close) else None,peak_index_s=t[index.argmax()],
        open_control_ok=int(depth[pre].min()>.007 and angle[hold].min()>45 and
           abs(fbar[hold]).max()<.004 and norm(F[hold,:3]).max()<.004))
    return v,s
