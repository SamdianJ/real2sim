import numpy as np
import newton as nt
from .soft import timeline,read_input,prescribed,profile_mesh,collision_cfg,add_tets,run_soft,interp_pose

def run(case,c,device='cuda:0',**opt):
    p=read_input('07')
    t=timeline(c)
    traj=interp_pose(p['t'],p['tool'],t)
    if not c['press']:traj[:]=traj[0]
    b=nt.ModelBuilder(gravity=(0,0,-9.81))
    drives={};fg={}
    body=prescribed(b,drives,traj,'sleeve')
    for key,id0 in [('shaft',-1),('sleeve',body)]:
        mesh=profile_mesh(p[key],c['mesh_sectors'])
        k=b.add_shape_mesh(id0,mesh=mesh,cfg=collision_cfg(b,c))
        fg[key]=[k]
    add_tets(b,p,c)
    extra={k:p[k] for k in ['rest','tets','faces','shaft','sleeve']}
    return run_soft(b,c,device,drives,fg,extra,**opt)
