"""C03/04: reuse rest geometry + controls, never the deformable trajectory."""
from pathlib import Path
import itertools
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
import newton as nt
import warp as wp
from .engine import simulate,T,wxyz,HERE

def ramp(t):
    a=np.clip(t,0,1)
    return a*a*a*(10+a*(-15+6*a))
def rest03(n):
    s=np.linspace(0,.49+np.pi*.19,n+1)
    theta=np.clip((s-.245)/.19,0,np.pi)
    x=-.33-.19*np.cos(theta)
    z=.72-np.minimum(s,.245)-.19*np.sin(theta)+np.maximum(s-.245-.19*np.pi,0)
    return np.c_[x,np.full_like(x,-.09),z]

def centers04(data,c):
    g=data['guides']; centers=np.empty((3,2,3))
    centers[:,:,0]=g[:,0,None]
    centers[:,:,1]=float(data['y'])+np.array([-1.,1.])*c['waist_m']
    centers[:,:,2]=g[:,1,None]+float(data['z0'])
    return centers
def make_rod(builder,points,c,cfg=None):
    rod=nt.Rod(points,radius=c['radius_m'],stretch_rigidity=c['EA_N'],
               shear_rigidity=c['kGA_N'],bend_rigidity=c['EI_Nm2'],twist_rigidity=c['GJ_Nm2'])
    mass=c['rhoL_kg_m']*np.linalg.norm(np.diff(points,axis=0),axis=1).sum()
    return builder.add_rod(rod=rod,total_mass=float(mass),cfg=cfg,label='jacket')
def clamp(builder,i):
    builder.body_mass[i]=0.0
    builder.body_inv_mass[i]=0.0
    builder.body_inertia[i]=wp.mat33(0.)
    builder.body_inv_inertia[i]=wp.mat33(0.)
def run(case,c,device='cuda:0',**opt):
    hz=c['steps_per_s'];t=np.arange(round(c['duration_s']*hz)+1)/hz
    b=nt.ModelBuilder(gravity=(0.,0.,-c['gravity_m_s2']))
    fg={};collision=None;vbd={};extra={};drives={}
    if case=='03':
        rest=rest03(c['segments'])
        ids,_=make_rod(b,rest,c,b.ShapeConfig(collision_group=0))
        stroke=c['stroke_m']*(ramp((t-.6)/2.05)-ramp((t-3.25)/2.05))
        for idx in (ids[0],ids[-1]):
            clamp(b,idx)
            tr=np.broadcast_to(np.asarray(b.body_q[idx]),(len(t),7)).copy()
            if idx==ids[-1]:tr[:,0]+=stroke
            drives[idx]=tr
        extra.update(shift=stroke)
    elif case=='04':
        with np.load(HERE/'inputs/04.npz') as p:
            tc=np.arange(len(p['controls']))/int(p['substeps']*p['fps'])
            ends=CubicSpline(tc,p['controls'],axis=0)(t)
            centers=centers04(p,c)
        rest=np.linspace(*ends[0],c['segments']+1)
        cfg=b.ShapeConfig(ke=c['contact_ke_N_m'],kd=0.,mu=c['mu'],margin=0.,gap=.001)
        ids,_=make_rod(b,rest,c,cfg)
        rod_shapes=list(range(b.shape_count))
        b.shape_collision_filter_pairs.extend(itertools.combinations(rod_shapes,2))
        lengths=np.linalg.norm(np.diff(rest,axis=0),axis=1)
        for j,idx in enumerate([ids[0],ids[-1]]):
            pos=ends[:,j]
            anchor=b.add_body(xform=T(pos[0]),is_kinematic=True,label=f'grip{j}')
            tr=wxyz(len(t));tr[:,:3]=pos;drives[anchor]=tr
            half=(-.5 if j==0 else .5)*lengths[0 if j==0 else -1]
            b.add_joint_ball(parent=anchor,child=idx,child_xform=T((0,0,half)),label=f'end{j}')
        for j,pair in enumerate(centers):
            fg[f'pin{j+1}']=[b.add_shape_sphere(-1,xform=T(pt),radius=c['peg_radius_m'],
                  cfg=cfg) for pt in pair] if c['guides'] else []
        collision=dict(rigid_contact_max=512)
        vbd=dict(rigid_joint_linear_ke=c['joint_ke_N_m'])
        extra.update(control=ends,centers=centers)
    else:raise ValueError(case)
    result,stats=simulate(builder=b,cfg=c,device=device,body_drives=drives,
         force_groups=fg,collision=collision,vbd=vbd,**opt)
    result.update(rest=rest,rod_ids=np.asarray(ids),**extra)
    return result,stats
