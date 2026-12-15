"""Independent geometric discretization of the same torus, with an explicit material sampling phase."""
import numpy as np
import newton as nt
from .soft import timeline,read_input,prescribed,profile_mesh,collision_cfg,add_tets,run_soft,interp_pose

def torus(sections=48,cross=10,phase_deg=0.):
    assert sections in (48,96) and cross in (10,16)
    # Circumference and the section radius are analytic inputs, not reconstructed from the motion.
    angles=np.arange(sections)*(2*np.pi/sections)+np.deg2rad(phase_deg)
    edge=np.arange(cross)*(2*np.pi/cross)
    radius=.024+.004*np.r_[0.,np.cos(edge)]
    z=.184+.004*np.r_[0.,np.sin(edge)]
    x=np.stack((np.outer(np.cos(angles),radius),np.outer(np.sin(angles),radius),
                np.broadcast_to(z,(sections,cross+1))),axis=-1).reshape(-1,3)
    fan=np.c_[np.zeros(cross,dtype=int),1+np.arange(cross),1+(np.arange(cross)+1)%cross]
    # Consistent prism diagonals chosen by sorted local vertex labels, including the seam.
    left=((cross+1)*np.arange(sections)[:,None,None]+np.sort(fan,axis=-1)).reshape(-1,3)
    prism=np.c_[left,(left+cross+1)%len(x)]
    cells=prism[:,[[0,1,2,5],[0,1,4,5],[0,3,4,5]]].reshape(-1,4).astype(np.int32)
    vol=np.linalg.det(x[cells[:,1:]]-x[cells[:,:1]])
    assert abs(vol).min()>1.e-12
    cells[vol<0]=cells[vol<0][:,[0,2,1,3]]
    tri=cells[:,[[0,2,1],[0,1,3],[1,2,3],[2,0,3]]].reshape(-1,3)
    _,indices,count=np.unique(np.sort(tri,axis=-1),axis=0,return_counts=True,return_index=True)
    surf=tri[indices[count==1]]
    assert count.max()==2 and len(surf)==2*sections*cross
    exact=2*np.pi**2*.024*.004**2
    ratio=np.sinc(2/cross)*np.sinc(2/sections)
    assert np.isclose(abs(vol).sum()/6/exact,ratio,rtol=1.e-9,atol=1.e-9)
    return dict(rest=x,tets=cells,faces=surf)
def run(case,c,device='cuda:0',**opt):
    p=read_input('07m')
    for k,arr in torus().items():
        if k=='rest':assert abs(p[k]-arr).max()<1.e-15 and np.array_equal(p[k].astype('f'),arr.astype('f'))
        else:assert np.array_equal(p[k],arr),k
    p.update(torus(c['ring_sectors'],c['cross_sides'],c['phase_deg']))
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
