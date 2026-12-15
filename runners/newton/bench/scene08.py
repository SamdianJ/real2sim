import numpy as np
import newton as nt
from .engine import T
from .soft import timeline,read_input,prescribed,profile_mesh,collision_cfg,add_tets,run_soft,interp_pose

def run(case,c,device='cuda:0',**opt):
    p=read_input('08-'+c['mode']);t=timeline(c)
    b=nt.ModelBuilder(gravity=(0,0,-9.81))
    drives={};fg={}
    half=np.array([.011,.002,.0044])
    deck=np.array([-.16,0,.265])
    sizes=np.array([.158,.087,.008])
    mesh=profile_mesh(p['profile'],c['mesh_sectors'],axis=0)
    fg['fitting']=[b.add_shape_mesh(-1,xform=T((0,0,.287)),mesh=mesh,cfg=collision_cfg(b,c))]
    fg['deck']=[b.add_shape_box(-1,xform=T(deck),hx=sizes[0],hy=sizes[1],hz=sizes[2],cfg=collision_cfg(b,c,c['deck_mu']))]
    for j in range(8):
        q=interp_pose(p['t'],p['tool'][:,j],t)
        body=prescribed(b,drives,q,'V-jaw-'+str(j))
        group=fg.setdefault('finger'+str(j//2),[])
        if c['jaws']:
            group.append(b.add_shape_box(body,hx=half[0],hy=half[1],hz=half[2],cfg=collision_cfg(b,c,c['jaw_mu'])))
    add_tets(b,p,c)
    extra={k:p[k] for k in ['rest','tets','faces','profile','sectors','grip_offset','spacing']}
    extra.update(pad_half=half,deck=deck,deck_half=sizes)
    return run_soft(b,c,device,drives,fg,extra,**opt)
