from .metrics_scene06 import summarize as inherited
from scipy.spatial.transform import Rotation
import numpy as np
def summarize(case,d,c):
    y=d['body_q'].astype(float)
    pads=y[:,d['pad_ids']];parents=y[:,d['parents']]
    v,s=inherited(case,d|dict(body_q=pads),c)
    P=pads.reshape(len(pads),2,2,7)
    R=Rotation.from_quat(pads[:,:,3:].reshape(-1,4)).as_matrix().reshape(len(y),2,2,3,3)
    size=d['pad_half'][[2,0,1]]
    h=np.sum(abs(R[:,:,:,2,:])*size,axis=-1)
    min_gap=(P[:,:,0,2]-P[:,:,1,2]-h.sum(axis=2)).min(axis=1)
    axis=np.linalg.norm((pads-parents)[:,:,:2],axis=2).max(axis=1)
    v.update(physical_min_gap_m=min_gap,axis_error_m=axis,pad_target_m=d['control'][:,0])
    t=d['time_s'];use=(t>=.15)&(t<=2.35)
    for k in range(4):
        v['jaw_z'+str(k)+'_N']=d['force_N'][:,k+2,2]
    s.update(max_axis_error_m=axis.max(),physical_min_gap_m=min_gap.min(),
        grip_median_N=np.median(v['opposing_min_N'][use]),
        max_pad_angle_deg=np.rad2deg(Rotation.from_quat(pads[:,:,3:].reshape(-1,4)).magnitude().max()),
        list_overflow=int(d['body_list_overflow'].max()))
    return v,s
