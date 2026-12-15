"""Inventory by world-space geometry; weight and impulse closure in SI."""
import numpy as np
from scipy.spatial.transform import Rotation
def norm(a):return np.linalg.norm(a,axis=-1)
def inventory(x,rig,profile,c):
    local=np.einsum('tnk,tkj->tnj',x-rig[:,None,:3],Rotation.from_quat(rig[:,3:]).as_matrix())
    r=norm(local[:,:,:2]);z=local[:,:,2]
    rmax=np.interp(z,profile[:,1],profile[:,0])
    distance=np.maximum.reduce([r-rmax,.002-z,z-.172])
    bottle=distance<=.0002
    cup=(norm(x[:,:,:2]-[c['cup_x_m'],0.])<=.055)&(x[:,:,2]>=.0035)&(x[:,:,2]<=.093)
    bad=bottle&cup
    return np.c_[bottle.sum(axis=1),cup.sum(axis=1),np.sum(~(bottle|cup),axis=1),bad.sum(axis=1),
                 np.percentile(z,99,axis=1),distance.max(axis=1)]
def summarize(case,d,c):
    t=d['time_s'];hz=c['steps_per_s'];dt=1./hz;x=d['particle_q'];rig=d['body_q'][:,0]
    N=x.shape[1];mg=float(d['mass_kg'])*9.81
    values=np.concatenate([inventory(x[i:i+50].astype(float),rig[i:i+50],d['profile'],c) for i in range(0,len(t),50)])
    inside,cup,other,both,level,farthest=values.T
    F=d['force_N'];support=-F.sum(axis=1)
    net=support.copy()
    net[1:,2]-=mg
    P=d['momentum_Ns']
    defect=np.diff(P,axis=0,prepend=P[:1])-dt*net
    edit=d['project_Ns']
    angles=Rotation.from_quat(rig[:,3:]).as_rotvec()[:,1]
    static=(t>.25)&(t<=.50)
    change=abs(level[static]-level[0]).max()
    loss=d['through_mouth']
    excess=other/N-loss
    first=np.flatnonzero(loss>0)
    start=np.flatnonzero(cup>0)
    delta=np.max(norm(np.diff(x,axis=0)),axis=1)
    v=dict(time_s=t,in_carrier=inside,in_cup=cup,other=other,duplicate=both,
        outflow_fraction=loss,rate_s_inv=d['rate_s_inv'],deg=np.rad2deg(angles),q99_height_m=level,
        bottle_vertical_N=F[:,0,2],cup_vertical_N=F[:,1,2],support_N=support[:,2],residual_z_Ns=defect[:,2],
        max_pos_edit_m=d['correction_m'],Jp_mean=d['Jp_avg'],vmax_m_s=d['max_speed_m_s'],max_outside_m=farthest)
    s=dict(particle_count=N,initial_inside=int(inside[0]),min_inside_static=int(inside[t<=.5].min()),
        mass_kg=mg/9.81,weight_N=mg,mean_support_N=float(support[static,2].mean()),
        vertical_support_error=abs(support[static,2].mean()-mg)/mg,
        momentum_defect_over_weight=norm(defect[static].mean(axis=0))*hz/mg,
        adjusted_momentum_defect_over_weight=norm((defect-edit)[static].mean(axis=0))*hz/mg,
        episode_defect_over_weight=norm(defect.sum(axis=0))/t[-1]/mg,
        total_abs_residual_normalized=norm(defect).sum()/t[-1]/mg,
        peak_position_edit_m=d['correction_m'].max(),total_abs_impulse_edit_Ns=norm(edit).sum(),
        peak_step_m=delta.max(),peak_v_m_s=d['max_speed_m_s'].max(),
        rest_level_change_m=change,initial_q99_m=level[0],rest_q99_m=level[static][-1],
        initial_liquid_ml=N*c['spacing_m']**3*1e6,end_cup_ml=cup[-1]*c['spacing_m']**3*1e6,
        end_cup_fraction=cup[-1]/N,end_retained_fraction=inside[-1]/N,end_other_fraction=other[-1]/N,
        through_mouth=loss[-1],duplicate_max=both.max(),max_unexplained_outside=excess.max(),
        first_out_s=t[first[0]] if len(first) else None,first_cup_s=t[start[0]] if len(start) else None,
        max_tilt_deg=np.rad2deg(angles).max(),end_tilt_deg=np.rad2deg(angles[-1]),stop_s=float(d['stop_s']),
        inv_sum_error=np.max(abs((inside+cup+other)-N)))
    return v,s
