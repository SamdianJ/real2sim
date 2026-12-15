"""Recover physical pad poses and servo authority, then apply the same assembly test as the replay."""
import numpy as np
from scipy.spatial.transform import Rotation
from .metrics_scene08 import summarize as original
def reconstruct(d):
    qty=d['body_q'].astype(float)
    tips=qty[:,d['finger_ids']]
    centers=qty[:,d['parents']]
    delta=tips[:,:,:3]-centers[:,:,:3]
    angles=Rotation.from_quat(tips[:,:,3:].reshape(-1,4)).magnitude()
    opening=delta[:,:,1]*d['sign'][None,:]
    misalignment=np.linalg.norm(delta[:,:,[0,2]],axis=2)
    pads=[]
    for k,p in enumerate(d['pad_local']):
        finger=tips[:,k//2]
        R=Rotation.from_quat(finger[:,3:])
        pads.append(np.c_[finger[:,:3]+R.apply(p[:3]),(R*Rotation.from_quat(p[3:])).as_quat()])
    return np.stack(pads,axis=1),opening,misalignment,np.rad2deg(angles).reshape(len(qty),4)
def summarize(case,d,c):
    pads,opening,misalignment,angles=reconstruct(d)
    v,s=original(case,d|dict(body_q=pads),c)
    normal=d['force_N'][:,2:,1]*d['sign'][None,:]
    t=d['time_s']
    use=(t>=.4)&(t<=1.38)
    median=np.median(normal[use],axis=0)
    v.update(axis_error_m=misalignment.max(axis=1),angular_error_deg=angles.max(axis=1),
        min_opening_m=opening.min(axis=1),control_blend=d['program'][:,2])
    for k in range(4):
        v[f'normal{k}_N']=normal[:,k]
        v[f'opening{k}_m']=opening[:,k]
    s.update(min_opening_m=opening.min(),max_servo_axis_error_m=misalignment.max(),max_jaw_angular_error_deg=angles.max(),
             median_lateral_force_N=median,grip_relative_error=np.max(abs(median-c['pinch_N']))/c['pinch_N'],
             list_overflow=int(d['body_list_overflow'].max()))
    return v,s
