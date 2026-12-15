"""Audit the first outward crossing per particle in the moving body frame.
Use chord interpolation only for post-processing. No particle positions are overwritten.
"""
import numpy as np
from scipy.spatial.transform import Rotation
from .metrics_scene02w import summarize as inherited, norm
def local(x,rig):
    return (x.astype(float)-rig[:3])@Rotation.from_quat(rig[3:].astype(float)).as_matrix()
def summarize(case,d,c):
    v,s=inherited(case,d,c)
    x=d['particle_q'];rig=d['body_q'][:,0];sp=c['spacing_m']; t=d['time_s']
    path=np.zeros(x.shape[1],bool);loose=path.copy();total=np.zeros(len(t))
    a=local(x[0],rig[0])
    for k in range(1,len(x)):
        b=local(x[k],rig[k])
        hit=(a[:,2]<.172)&(b[:,2]>=.172)
        p=a[hit]
        u=b[hit]-p
        r=norm(p[:,:2]+u[:,:2]*((.172-p[:,2])/u[:,2])[:,None])
        path[hit]|=(r<=.0127)
        loose[hit]|=(r<=.0125+sp)
        total[k]=path.sum()
        a=b
    cup=(norm(x[-1,:,:2]-[c['cup_x_m'],0.])<=.055)&(x[-1,:,2]>=.0035)&(x[-1,:,2]<=.093)
    profile=d['profile']
    rz=np.interp(a[:,2],profile[:,1],profile[:,0])
    inside=(norm(a[:,:2])<=rz+.0002)&(a[:,2]>=.0018)&(a[:,2]<=.1722)
    assert inside.sum()==v['in_carrier'][-1] and cup.sum()==v['in_cup'][-1]
    v['outward_audited']=total
    s.update(initial_outside=len(path)-s['initial_inside'],static_loss_count=len(path)-s['min_inside_static'],
             stop_age_s=s['stop_s']-.5,cup_without_crossing=int((~path&cup).sum()),
             cup_no_loose_crossing=int((~loose&cup).sum()),untracked_spill_fraction=(~cup&~path&~inside).mean(),
             rest_level_cells=s['rest_level_change_m']/sp,strict_crossed=int(path.sum()),
             init_offset_mm=norm(local(x[0],rig[0])[:,:2].mean(axis=0))*1000)
    return v,s
