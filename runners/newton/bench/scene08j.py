"""Retain 4 free jaw DOFs and a pressure command. The hose is never position driven."""
import numpy as np
import warp as wp
import newton as nt
from scipy.spatial.transform import Rotation
from .engine import T,wxyz,simulate
from .soft import timeline,read_input,prescribed,profile_mesh,collision_cfg,add_tets
@wp.kernel(enable_backward=False)
def _pressure(counter:wp.array(dtype=int),finger:wp.array(dtype=int),parent:wp.array(dtype=int),
              sign:wp.array(dtype=float),joint:wp.array(dtype=int),
              q:wp.array(dtype=wp.transform),m:wp.array(dtype=float),qstart:wp.array(dtype=int),qdstart:wp.array(dtype=int),
              program:wp.array(dtype=wp.vec3),force:float,ke:float,
              target:wp.array(dtype=float),target_v:wp.array(dtype=float),external:wp.array(dtype=wp.spatial_vector)):
    j=wp.tid()
    v=program[counter[0]]
    y=sign[j]*(wp.transform_get_translation(q[finger[j]])[1]-wp.transform_get_translation(q[parent[j]])[1])
    target[qstart[joint[j]]]=(1.-v[2])*v[0]+v[2]*(y-force/ke)
    target_v[qdstart[joint[j]]]=(1.-v[2])*v[1]
    external[finger[j]]=wp.spatial_vector(0.,0.,9.81*m[finger[j]],0.,0.,0.)
def ramp(t,a,b):
    u=np.clip((t-a)/(b-a),0.,1.)
    return u**3*(10.-15.*u+6.*u*u)
def command(t,c):
    x=.038*ramp(t,.32,1.38)-.0015*ramp(t,1.53,1.70)
    z=.045*ramp(t,2.08,2.38)
    y=.0144-.0044*ramp(t,0.,.19)+.019*ramp(t,1.82,2.05)
    alpha=ramp(t,.10,.22)*(1.-ramp(t,1.82,1.93))
    return x,z,np.c_[y,np.diff(y,prepend=y[0])*c['steps_per_s'],alpha]
def run(case,c,device='cuda:0',**opt):
    p=read_input('08j');t=timeline(c)
    b=nt.ModelBuilder(gravity=(0.,0.,-9.81));drives={};fg={}
    half=np.array([.011,.002,.0044])
    deck=np.array([-.16,0.,.265]);sizes=np.array([.158,.087,.008])
    mesh=profile_mesh(p['profile'],c['mesh_sectors'],axis=0)
    fg['fitting']=[b.add_shape_mesh(-1,xform=T((0,0,.287)),mesh=mesh,cfg=collision_cfg(b,c))]
    fg['deck']=[b.add_shape_box(-1,xform=T(deck),hx=sizes[0],hy=sizes[1],hz=sizes[2],cfg=collision_cfg(b,c,c['deck_mu']))]
    x,z,program=command(t,c)
    off=.053 if c['mode']=='near' else .148
    ids=[];parents=[];sy=[];js=[];pads=[]
    for a,d in enumerate((.192,off)):
        cart=wxyz(len(t));cart[:,0]=.004-d+x;cart[:,1]=d*.018;cart[:,2]=.287+z
        base=b.add_link(xform=T(cart[0,:3]),is_kinematic=True,label=f'cart_{a}')
        drives[base]=cart
        joints=[b.add_joint_free(base)]
        for k in range(2):
            j=2*a+k
            s=(-1.,1.,1.,-1.)[j]
            pos=cart[0,:3]+[0,s*.0144,0]
            mass=c['finger_mass_kg']
            idx=b.add_link(xform=T(pos),mass=mass,inertia=wp.diag(wp.vec3(1.6e-6,2.4e-6,1.3e-6)*(mass/.018)),label=f'jaw_{j}')
            ji=b.add_joint_prismatic(base,idx,axis=(0.,s,0.),target_ke=c['kp_N_m'],target_kd=c['kd_Ns_m'],
                target_q=.0144,armature=0.,damping=0.,friction=0.,limit_lower=.002,limit_upper=.04,
                limit_ke=2.e5,limit_kd=30.,actuator_mode=nt.JointTargetMode.POSITION_VELOCITY)
            b.joint_q[b.joint_q_start[ji]]=.0144
            joints.append(ji);ids.append(idx);parents.append(base);js.append(ji);sy.append(s)
            group=fg.setdefault(f'finger{j}',[])
            for sz in (-1.,1.):
                normal=np.array([0.,s*np.cos(np.pi/6),sz*.5])
                local=.016*normal-[0.,s*.014,0.]
                basis=np.column_stack(([1.,0.,0.],normal,np.cross([1.,0.,0.],normal)))
                quat=Rotation.from_matrix(basis).as_quat()
                pads.append(np.r_[local,quat])
                group.append(b.add_shape_box(idx,xform=T(local,quat),hx=half[0],hy=half[1],hz=half[2],cfg=collision_cfg(b,c,c['jaw_mu'])))
        b.add_articulation(joints)
    add_tets(b,p,c)
    constants=[wp.array(v,dtype=tp,device=device) for v,tp in [(ids,int),(parents,int),(sy,float),(js,int)]]
    series=wp.array(program,dtype=wp.vec3,device=device)
    def setup(m):
        m.soft_contact_mu=1.
        m.soft_contact_ke=float(c['contact_ke_N_m'])
        m.soft_contact_kd=float(c['contact_kd_Ns_m'])
    def load(counter,m,s,u):
        wp.launch(_pressure,dim=4,inputs=[counter,*constants,s.body_q,m.body_mass,m.joint_target_q_start,m.joint_qd_start,
                  series,float(c['pinch_N']),float(c['kp_N_m']),u.joint_target_q,u.joint_target_qd,s.body_f])
    cp=dict(soft_contact_max=c['capacity'],soft_contact_gap=c['gap_m'],rigid_contact_max=64,
        enable_rigid_soft_full_surface_contact=c['full_surface'])
    vbd=dict(friction_epsilon=c['eps_m_s'],rigid_joint_linear_ke=c['carrier_k'],rigid_joint_angular_ke=c['carrier_ka'],
        rigid_body_particle_contact_buffer_size=4096)
    result,stats=simulate(builder=b,cfg=c,device=device,body_drives=drives,force_groups=fg,setup_model=setup,
        vbd=vbd,custom_drive=load,collision=cp,**opt)
    result.update(**p,pad_half=half,deck=deck,deck_half=sizes,grip_offset=np.asarray(off),pad_local=np.asarray(pads),
                  finger_ids=np.asarray(ids),parents=np.asarray(parents),sign=np.asarray(sy),program=program)
    return result,stats
