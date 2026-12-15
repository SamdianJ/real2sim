"""R25 zipper coupon with two elastic tapes and a force-driven Y slider.
The 27 individual teeth and the slider are free in all 6 DOFs. No lock state is written.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation,Slerp
import newton as nt
import warp as wp
from .engine import T,simulate
from .soft import read_input,timeline
@wp.func
def _rotvec(delta:wp.quat):
    v=wp.vec3(delta[0],delta[1],delta[2])
    w=delta[3]
    if w<0.:
        w=-w
        v=-v
    n=wp.length(v)
    return v*(2.*wp.atan2(n,w)/wp.max(n,1.e-12))
@wp.func
def _sat(v:wp.vec3,a:float):
    return v*wp.min(1.,a/wp.max(wp.length(v),1.e-12))
@wp.func
def _local(i:int,q:wp.array(dtype=wp.transform),s:wp.array(dtype=wp.vec3),r:wp.array(dtype=wp.quat)):
    return wp.quat_rotate_inv(r[i],wp.transform_get_translation(q[i+1])-s[i])
@wp.kernel(enable_backward=False)
def _drive_teeth(counter:wp.array(dtype=int),q:wp.array(dtype=wp.transform),qd:wp.array(dtype=wp.spatial_vector),
             sup:wp.array(dtype=wp.vec3),fabric:wp.array(dtype=wp.quat),mount:wp.array(dtype=wp.quat),
             slider:wp.array(dtype=wp.transform),proof:wp.array(dtype=float),n:int,
             scale:float,pull_cap:float,
             f:wp.array(dtype=wp.spatial_vector),saved:wp.array2d(dtype=wp.vec3)):
    i=wp.tid()
    t=counter[0]
    pos=wp.transform_get_translation(q[i])
    rot=wp.transform_get_rotation(q[i])
    v=wp.spatial_top(qd[i])
    w=wp.spatial_bottom(qd[i])
    F=wp.vec3(0.)
    torque=wp.vec3(0.)
    if i==0:
        dp=wp.transform_get_translation(slider[t])-pos
        dq=wp.transform_get_rotation(slider[t])*wp.quat_inverse(rot)
        F=_sat(1700.*dp-1.1*v,pull_cap)
        torque=_sat(.035*_rotvec(dq)-.00040*w,.028)
    else:
        j=i-1
        u=_local(j,q,sup,fabric)
        vl=wp.quat_rotate_inv(fabric[j],v)
        d=wp.cw_mul(wp.vec3(-1900.,-14.*scale,-480.),u)-wp.cw_mul(wp.vec3(1.1,.42,.72),vl)
        sign=wp.where(j<n,1.,-1.)
        d[1]=d[1]+sign*proof[t]
        k=wp.vec3(110.,48.,70.)
        if j>0 and j!=n:
            d+=wp.cw_mul(k,_local(j-1,q,sup,fabric)-u)
        if j<2*n and j!=n-1:
            d+=wp.cw_mul(k,_local(j+1,q,sup,fabric)-u)
        F=wp.quat_rotate(fabric[j],d)
        torque=.0027*_rotvec(mount[j]*wp.quat_inverse(rot))-.000021*w
    f[i]=wp.spatial_vector(F,torque)
    saved[t,i]=F
def ease(x):
    v=np.clip(x,0,1)
    return v*v*(3-2*v)
def commands(t,p,c):
    s=p['path'][0]+(p['path'][-1]-p['path'][0])*(ease(t-.06)-ease(t-1.43))
    load=c['proof_N']*ease((t-1.12)/.035)*(1-ease((t-1.37)/.035))
    return np.c_[CubicSpline(p['path'],p['guide'])(s),Slerp(p['path'],Rotation.from_quat(p['orientation']))(s).as_quat()],s,load
def build_mesh(p,j,c,device):
    z=nt.Mesh(vertices=p[f'v{j}'].astype('f'),indices=p[f'f{j}'].astype(np.int32).ravel(),compute_inertia=False)
    if c['sdf_res']:
        z.build_sdf(device=device,max_resolution=c['sdf_res'],margin=.001,narrow_band_range=(-.003,.003),
               texture_format='float32',sign_method='winding')
    return z
def run(case,c,device='cuda:0',**opt):
    t=timeline(c);p=read_input('01')
    n=(len(p['station'])-1)//2
    restart=c.get('loaded_restart',False)
    goal,abscissa,load=commands(t if not restart else np.full_like(t,1.29),p,c)
    initial=read_input('01-hold')['initial'] if restart else np.vstack((goal[0],np.c_[p['support'],p['mount']]))
    b=nt.ModelBuilder(gravity=(0,0,0))
    cfg=b.ShapeConfig(density=0.,ke=c['ke_N_m'],kd=c['kd_Ns_m'],mu=c['mu'],
            gap=c['gap_m'],margin=c['margin_m'],has_particle_collision=False)
    inj=lambda x:wp.diag(wp.vec3(x,x,x))
    slider=b.add_body(xform=T(initial[0,:3],initial[0,3:]),mass=.022,inertia=inj(4.e-6),label='puller')
    wall=[b.add_shape_mesh(slider,mesh=build_mesh(p,k,c,device),cfg=cfg) for k in range(3,8)]
    fg={'slider':wall}
    tooth=build_mesh(p,int(c['plain']),c,device)
    welt=build_mesh(p,2,c,device)
    teeth=[];welts=[]
    for j,pose in enumerate(initial[1:]):
        i=b.add_body(xform=T(pose[:3],pose[3:]),mass=.0018,inertia=inj(6.e-8),label='tooth_'+str(j))
        assert i==j+1
        teeth.append(b.add_shape_mesh(i,mesh=tooth,cfg=cfg))
        welts.append(b.add_shape_mesh(i,mesh=welt,cfg=cfg))
        fg[f'T{j:02d}']=[teeth[-1],welts[-1]]
    def exclude(idx,jdx):
        b.shape_collision_filter_pairs.append((min(idx,jdx),max(idx,jdx)))
    for j,y in enumerate(welts):
        for other in teeth+welts[:j]+[wall[0],wall[1],wall[-1]]:exclude(y,other)
        for k in range(j):
            if abs(p['station'][j]-p['station'][k])>1.51*p['pitch'] or not c['tooth_contact']:exclude(teeth[j],teeth[k])
    def arr(x,dtype):return wp.array(x,dtype=dtype,device=device)
    fixed=[arr(p['support'],wp.vec3),arr(Rotation.from_matrix(p['fabric']).as_quat(),wp.quat),arr(p['mount'],wp.quat),
                 arr(goal,wp.transform),arr(load,float),n,float(c['tape_ky_scale']),float(c['pull_limit_N'])]
    saved=wp.zeros((len(t),2*n+2),dtype=wp.vec3,device=device)
    def drive(counter,m,s,u):
        wp.launch(_drive_teeth,dim=2*n+2,inputs=[counter,s.body_q,s.body_qd,*fixed,s.body_f,saved])
    result,stats=simulate(builder=b,cfg=c,device=device,force_groups=fg,custom_drive=drive,
        collision=dict(rigid_contact_max=c['capacity'],broad_phase='explicit',reduce_contacts=c['reduce']),
        vbd=dict(rigid_body_contact_buffer_size=c['per_body'],friction_epsilon=.01),**opt)
    result.update(**{k:p[k] for k in ('guide','station','side','fabric','path','support')},
        slider_goal=goal,command_s_m=abscissa,load_N=load,external_N=saved.numpy())
    return result,stats
