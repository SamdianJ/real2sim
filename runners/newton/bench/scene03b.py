"""Fixed material length at both clamps, independent of free-rod discretization."""
import numpy as np
import newton as nt
from .engine import simulate
from .rods import clamp,ramp,make_rod
def rest(n,end):
    L=.49+np.pi*.19
    s=np.r_[0.,np.linspace(end,L-end,n-1),L]
    assert n>=6 and 0<end<.245
    theta=np.clip((s-.245)/.19,0,np.pi)
    x=-.33-.19*np.cos(theta)
    z=.72-np.minimum(s,.245)-.19*np.sin(theta)+np.maximum(s-.245-.19*np.pi,0)
    return np.c_[x,np.full_like(x,-.09),z]
def run(case,c,device='cuda:0',**opt):
    p=rest(c['segments'],c['clamp_length_m'])
    hz=c['steps_per_s'];t=np.arange(round(c['duration_s']*hz)+1)/hz
    b=nt.ModelBuilder(gravity=(0.,0.,-c['gravity_m_s2']))
    ids,_=make_rod(b,p,c,b.ShapeConfig(collision_group=0))
    stroke=c['stroke_m']*(ramp((t-.6)/c['travel_s'])-ramp((t-3.25)/c['travel_s']))
    drives={};mass=np.asarray([b.body_mass[i] for i in ids],dtype=float)
    for idx in (ids[0],ids[-1]):
        clamp(b,idx)
        tr=np.broadcast_to(np.asarray(b.body_q[idx]),(len(t),7)).copy()
        if idx==ids[-1]:tr[:,0]+=stroke
        drives[idx]=tr
    y,stats=simulate(builder=b,cfg=c,device=device,body_drives=drives,**opt)
    y.update(rest=p,rod_ids=np.asarray(ids),shift=stroke,segment_mass_kg=mass)
    return y,stats
