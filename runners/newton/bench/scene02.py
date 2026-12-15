"""Bottle-frame four-finger squeeze. The liquid load here is hydrostatic, not the pour."""
import numpy as np
from scipy.interpolate import PchipInterpolator
import newton as nt
import warp as wp
from .engine import T,wxyz,simulate
from .soft import timeline,read_input,prescribed,collision_cfg
@wp.kernel(enable_backward=False)
def _weight_drag(v:wp.array(dtype=wp.vec3),mass:wp.array(dtype=float),gamma:float,load:wp.array(dtype=wp.vec3)):
    i=wp.tid()
    load[i]=mass[i]*(wp.vec3(0.,0.,-9.81)-gamma*v[i])
@wp.kernel(enable_backward=False)
def _hydrostatic(q:wp.array(dtype=wp.vec3),tri:wp.array2d(dtype=int),density:float,level:float,load:wp.array(dtype=wp.vec3)):
    j=wp.tid()
    a=tri[j,0]
    b=tri[j,1]
    c=tri[j,2]
    z=(q[a][2]+q[b][2]+q[c][2])/3.
    p=density*9.81*wp.max(0.,level-z)
    value=(p/6.)*wp.cross(q[b]-q[a],q[c]-q[a])
    wp.atomic_add(load,a,value)
    wp.atomic_add(load,b,value)
    wp.atomic_add(load,c,value)
def trajectories(p,c,t):
    tips=p['tips']
    y=PchipInterpolator(p['t'],tips,axis=0)(np.clip(t,0.,4.4))
    if not c['extra']:
        m=(t>1.35)&(t<3.65)
        u=(t[m]-1.35)/2.30
        y[m]=(1-u)[:,None,None]*y[np.argmin(abs(t-1.35))]+u[:,None,None]*y[np.argmin(abs(t-3.65))]
    # Extra unloading segment for elastic recovery, independent of original feed.
    u=np.clip((t-4.4)/.62,0,1)
    y+=(u*u*(3-2*u))[:,None,None]*(tips[0]-tips[-1])
    if not c['pads']:y[:]=tips[0]
    return y
def shell(b,p,c):
    E=c['E_Pa'];nu=c['nu'];h=c['thick_m'];rho=c['rho_kg_m3']
    mu=E*h/(2*(1+nu));lam=E*h*nu/(1-nu*nu)
    D=E*h**3/(12*(1-nu*nu))
    b.add_cloth_mesh(pos=(0.,0.,0.),rot=wp.quat_identity(),scale=1.,vel=(0.,0.,0.),
        vertices=p['rest'],indices=p['faces'].ravel().tolist(),density=rho*h,
        tri_ke=mu,tri_ka=lam,tri_kd=0.,tri_lift=0.,tri_drag=0.,
        edge_ke=D/.010*c['bend_scale'],edge_kd=0.,particle_radius=h/2)
    mass=np.asarray(b.particle_mass,dtype=float)
    for j,m in enumerate(mass):
        if p['fixed'][j]:
            b.particle_flags[j]=0
            b.particle_mass[j]=0.
        else:
            b.particle_mass[j]=m*(1.+c['gamma_s']/c['steps_per_s'])
    assert b.particle_count==336 and b.tri_count==624
    return mass
def run(case,c,device='cuda:0',**opt):
    p=read_input('02');t=timeline(c);tips=trajectories(p,c,t)
    b=nt.ModelBuilder(gravity=(0.,0.,0.))
    drives={};fg={}
    for j in range(4):
        q=wxyz(len(t));q[:,:3]=tips[:,j]
        i=prescribed(b,drives,q,'tip_'+str(j))
        fg[f'tip{j}']=[b.add_shape_sphere(i,radius=.012,cfg=collision_cfg(b,c))]
    mass=shell(b,p,c)
    physical_mass=wp.array(mass,dtype=float,device=device)
    faces=wp.array(p['faces'],dtype=int,device=device)
    def setup(m):
        m.soft_contact_mu=1.
        m.soft_contact_ke=float(c['contact_ke_N_m'])
        m.soft_contact_kd=float(c['contact_kd_Ns_m'])
    def load(counter,m,s,u):
        wp.launch(_weight_drag,dim=336,inputs=[s.particle_qd,physical_mass,float(c['gamma_s']),s.particle_f])
        wp.launch(_hydrostatic,dim=624,inputs=[s.particle_q,faces,float(c['fluid_rho_kg_m3']),float(p['fill_z']),s.particle_f])
    cp=dict(soft_contact_max=c['capacity'],soft_contact_gap=c['gap_m'],rigid_contact_max=64,
        enable_rigid_soft_full_surface_contact=c['full_surface'])
    result,stats=simulate(builder=b,cfg=c,device=device,body_drives=drives,force_groups=fg,setup_model=setup,
        custom_drive=load,collision=cp,**opt)
    result.update(rest=p['rest'],faces=p['faces'],fixed=p['fixed'],fill_z=p['fill_z'],masses=mass)
    return result,stats
