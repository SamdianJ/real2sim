"""Area quadrature on P1 shell triangles, checked without rendering or smoothing."""
import numpy as np
from .metrics_soft import norm,balance
BARY=np.full((3,3),1/6)+.5*np.eye(3)
def areas(x,f):
    a=x[...,f[:,1],:]-x[...,f[:,0],:]
    b=x[...,f[:,2],:]-x[...,f[:,0],:]
    return np.cross(a,b)*.5
def coverage(x,ref,faces,sphere,deck,thick,half):
    tri=ref[faces]
    aw=norm(areas(ref,faces))
    w=np.repeat(aw/3,3)
    uv=np.einsum('bv,fvj->fbj',BARY,tri).reshape(-1,3)
    zone=abs(uv[:,1])<.046
    masks={'middle':zone&(abs(uv[:,0])<.045),
           'left':zone&(uv[:,0]<-.076)&(uv[:,0]>-.14),
           'right':zone&(uv[:,0]>.076)&(uv[:,0]<.14),
           'all':np.ones(len(w),bool)}
    out={k:[] for k in [*masks,'gap_m','sample_penetration_m','outside','sign_min']}
    for i in range(0,len(x),48):
        pt=x[i:i+48].astype(float)
        area=areas(pt,faces)
        out['sign_min'].extend(np.min(area[:,:,2]/areas(ref,faces)[:,2],axis=1))
        s=np.einsum('bv,tfvj->tfbj',BARY,pt[:,faces]).reshape(len(pt),-1,3)
        gap=np.minimum(norm(s-sphere[:3])-sphere[3],s[:,:,2]-deck)-thick/2
        out['gap_m'].extend(np.average(np.maximum(0,gap),weights=w,axis=1))
        out['sample_penetration_m'].extend(np.maximum(0,-np.min(gap,axis=1)))
        out['outside'].extend(np.any(abs(s[:,:,:2])>half[:2],axis=(1,2)).astype(int))
        for k,mask in masks.items():
            out[k].extend(np.average(abs(gap[:,mask])<=.002,weights=w[mask],axis=1))
    return {k:np.asarray(v) for k,v in out.items()}
def zone_onsets(tr,t):
    # Match source's 24 Hz, 3-frame window even after changing physics timestep.
    reference=np.arange(round(24*t[-1])+1)/24
    onset={}
    for key in ('middle','left','right','all'):
        valid=(np.interp(reference,t,tr[key])>=.20).astype(int)
        hits=np.where(np.convolve(valid,np.ones(3,dtype=int),mode='valid')==3)[0]
        onset[key]=float(reference[hits[0]]) if len(hits) else None
    return onset
def summarize(case,d,c):
    t=d['time_s'];x=d['particle_q'];ref=d['rest'];faces=d['faces'];pad=d['body_q']
    hold=(t>=.15)&(t<=2.35);release=t>=3.28
    v,s=balance(d,c,d['masses'],t>=3.95)
    tr=coverage(x,ref,faces,d['sphere'],float(d['deck']),c['thick_m'],d['deck_half'])
    onset=zone_onsets(tr,t)
    force=d['force_N'][:,2:,:]
    # Force on upper pad points up, on lower pad down.
    opposing=(force[:,:,2]*np.array([1.,-1.,1.,-1.])).min(axis=1)
    pair=pad[:,:,:3].reshape(len(t),2,2,3)
    gap=np.min(pair[:,:,0,2]-pair[:,:,1,2]-2*d['pad_half'][1],axis=1)
    center=pair.mean(axis=2)
    edge=[]
    clearance=[]
    for j,side in enumerate((-1,1)):
        edge_nodes=(ref[:,0]*side>.19)&(abs(ref[:,1])<.055)
        offset=x[:,edge_nodes]-center[:,j,None,:]
        edge.append(np.max(abs(offset[:,:,0]),axis=1))
        clearance.append(np.min(side*pair[:,j,:,0],axis=1)-d['pad_half'][2]-np.max(side*x[:,:,0],axis=1))
    edge_max=np.max(edge,axis=0)
    clear=np.min(clearance,axis=0)
    speed=norm(np.diff(x[-2:].astype(float),axis=0)*c['steps_per_s']).max()
    v.update(time_s=t,opposing_min_N=opposing,edge_axial_max_m=edge_max,opening_m=gap,clearance_x_m=clear,
            max_pad_N=norm(force).max(axis=1),**tr)
    s.update(min_pad_gap_m=gap.min(),min_opposing_jaw_N=opposing[hold].min(),
        min_edge_retained=int(edge_max[hold].max()<d['pad_half'][2]),max_underpad_offset_m=edge_max[hold].max(),
        release_force_N=norm(force[release]).max(),release_clearance_m=clear[release].min(),
        middle_confirmed=int(onset['middle'] is not None),first_20pct_3frames_s=onset,
        near_end=tr['all'][-1],mean_gap_end_m=tr['gap_m'][-1],tool_overlap_m=tr['sample_penetration_m'].max(),
        min_signed_area_ratio=tr['sign_min'].min(),outside_platen=tr['outside'].max(),
        last_max_speed_m_s=speed,peak_pad_N=norm(force).max())
    return v,s
