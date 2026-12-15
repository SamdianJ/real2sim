import numpy as np
import newton as nt
import warp as wp
from .soft import timeline,read_input,prescribed,collision_cfg,run_soft,interp_pose
from .engine import T
def ramp(t,lo,hi):
    u=np.clip((t-lo)/(hi-lo),0.,1.)
    return u**3*(10.-15.*u+6.*u*u)
def trajectory(p,c,t,j):
    if c['drive']=='archive':return interp_pose(p['t'],p['tool'][:,j],t)
    side=j//2
    if c['mode']=='direct':
        x=.182
        z=.51-.173*ramp(t,.35,2.35)
    else:
        a=ramp(t,.35,1.18);b=ramp(t,*( (1.18,1.75) if side==0 else (1.76,2.35) ))
        x=.182-.019*a+.019*b
        z=.510-.076*a-.097*b
    gap=c['closed_gap_m']+(c['open_gap_m']-c['closed_gap_m'])*ramp(t,2.4,2.78)
    withdraw=ramp(t,2.78,3.28)
    q=np.broadcast_to(p['tool'][0,j],(len(t),7)).copy()
    q[:,0]=(-1 if side==0 else 1)*(x+.055*withdraw)
    q[:,1]=0
    q[:,2]=z+.047*withdraw+(1 if j%2==0 else -1)*(.003+gap*.5)
    return q

def run(case,c,device='cuda:0',**opt):
    p=read_input('06-'+c['mode']);t=timeline(c)
    b=nt.ModelBuilder(gravity=(0,0,-9.81))
    drives={};fg={}
    half=p['pad_half'];deck=p['deck_half'];sph=p['sphere']
    fg['cap']=[b.add_shape_sphere(-1,xform=T(sph[:3]),radius=float(sph[3]),cfg=collision_cfg(b,c))]
    fg['deck']=[b.add_shape_box(-1,xform=T((0,0,float(p['deck'])-deck[2])),hx=deck[0],hy=deck[1],hz=deck[2],cfg=collision_cfg(b,c))]
    for j in range(4):
        q=trajectory(p,c,t,j)
        body=prescribed(b,drives,q,'pad-'+str(j))
        fg[f'pad{j}']=[b.add_shape_box(body,hx=half[0],hy=half[1],hz=half[2],cfg=collision_cfg(b,c,c['jaw_mu']))] if c['jaws'] else []
    b.add_cloth_mesh(pos=(0,0,0),rot=wp.quat_identity(),scale=1.,vel=(0.,0.,0.),
        vertices=p['rest'],indices=p['faces'].ravel().tolist(),density=c['density_kg_m2'],
        tri_ke=c['tri_ke_N_m'],tri_ka=c['tri_ka_N_m'],tri_kd=c['tri_kd'],tri_lift=0.,tri_drag=0.,
        edge_ke=c['edge_ke_N'],edge_kd=c['edge_kd'],particle_radius=c['thick_m']*.5)
    assert b.particle_count==325 and min(b.particle_mass)>0 and b.tri_count==576
    extra={k:p[k] for k in ['rest','faces','pad_half','deck_half','deck','sphere']}
    extra['masses']=np.asarray(b.particle_mass)
    return run_soft(b,c,device,drives,fg,extra,**opt)
