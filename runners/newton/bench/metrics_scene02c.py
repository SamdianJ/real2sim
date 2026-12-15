"""Independent geometric inventory for a moving shell and paired impulse checks."""
import numpy as np
from .metrics_soft import norm
def radii(x,faces,p,rest):
    # Intersect horizontal radial half rays at particle heights with the actual wall facets.
    # Index culling is disabled when the deformed nodes move more than one ring/sector.
    angle=np.arctan2(p[:,1],p[:,0])
    z=np.clip(p[:,2],x[0,2],x[-1,2])
    a0=np.arctan2(rest[:,1],rest[:,0]);a=np.arctan2(x[:,1],x[:,0])
    levels=rest[::24,2]
    zerr=abs(x[:,2]-rest[:,2]).max()
    use=bool(np.max(abs(np.angle(np.exp(1j*(a-a0)))))<2*np.pi/24 and zerr<np.min(np.diff(levels)))
    if use:
        col=(np.floor(angle/(2*np.pi)*24).astype(int)[:,None]+np.arange(-1,2))%24
        row=np.clip(np.searchsorted(levels,z,side='right')[:,None]+np.arange(-2,1),0,12)
        ids=(48*row[:,:,None,None]+2*col[:,None,:,None]+np.arange(2)).reshape(len(p),-1)
        tri=x[faces[ids]]
    else:
        if len(p)>120:
            return np.concatenate([radii(x,faces,p[i:i+120],rest) for i in range(0,len(p),120)])
        tri=np.broadcast_to(x[faces],(len(p),len(faces),3,3))
    c=np.cos(angle);s=np.sin(angle)
    # Three vertex weights solve: sum=1, tangential position=0, vertical position=z.
    u=-tri[:,:,:,0]*s[:,None,None]+tri[:,:,:,1]*c[:,None,None]
    v=tri[:,:,:,2]-z[:,None,None]
    w=np.cross(u,v)
    D=w.sum(axis=2,keepdims=True)
    w/=np.where(abs(D)>1.e-15,D,1.)
    r=np.sum(w*(tri[:,:,:,0]*c[:,None,None]+tri[:,:,:,1]*s[:,None,None]),axis=2)
    inter=(abs(D[:,:,0])>1.e-15)&(w.min(axis=2)>=-1.e-6)&(r>0.)
    return np.where(inter,r,-1.).max(axis=1)
def summarize(case,d,c):
    t=d['time_s'];dt=t[1];ns=len(d['rest'])
    x=d['particle_q'][:,:ns].astype(float);water=d['particle_q'][:,ns:].astype(float)
    n=water.shape[1];mg=n*float(d['dm_kg'])*9.81
    q=d['rest'].astype(float);f=d['faces'];fixed=d['fixed'].astype(bool)
    support=-d['impulse_Ns']/dt
    net=support.copy();net[1:,2]-=mg
    residual=np.diff(d['fluid_momentum_Ns'],axis=0,prepend=d['fluid_momentum_Ns'][:1])-net*dt
    H=d['harvest_N'].astype(float);A=d['applied_N'].astype(float)
    defect=H.sum(axis=1)+support
    tau=np.cross(x,H).sum(axis=1)
    terr=tau-d['moment_Nms']/dt
    step=np.zeros(len(t));step[1:]=norm(np.diff(water,axis=0)).max(axis=1)
    trans=np.zeros(len(t));trans[1:]=norm(A[1:]-H[:-1]).sum(axis=1)
    xyz=norm(water[:,:,:2])
    rwall=np.stack([radii(xx,f,w,q) for xx,w in zip(x,water,strict=True)])
    mis=(rwall<0)
    leaked=(xyz>rwall+.0002)|(water[:,:,2]<.0018)|(water[:,:,2]>.1722)
    nleak=leaked.sum(axis=1)
    near=nleak[t>=.32]
    q99=np.percentile(water[:,:,2],99,axis=1)
    tri=x[:,f]
    area=np.cross(tri[:,:,1]-tri[:,:,0],tri[:,:,2]-tri[:,:,0])
    ar=norm(area)
    orient=np.sum(area*area[:1],axis=2)/(ar*ar[:1]+1.e-30)
    displacement=norm(x-q)
    radial=norm(x[:,:,:2])-norm(q[:,:2]); use=t>=.32
    face_motion=displacement[:,~fixed].max(axis=1)
    moving=norm(A[:,~fixed]).sum(axis=1)
    v=dict(time_s=t,support_N=support[:,2],wall_harvest_z_N=H[:,:,2].sum(1),vbd_applied_z_N=A[:,:,2].sum(1),
        clamped_mapped_N=A[:,fixed,2].sum(1),liquid_error_N=norm(residual)/dt,surface_impulse_error_N=norm(defect),
        lag_error_N=trans,moment_error_Nm=norm(terr),max_wall_motion_m=face_motion,water_level_m=q99,leaked_count=nleak,
        mobile_load_l1_N=moving,peak_step_m=step,
        deformation_min_m=radial.min(axis=1),deformation_max_m=radial.max(axis=1),speed_m_s=d['fluid_max_v'])
    s=dict(n_water=n,total_mass_kg=n*float(d['dm_kg']),fluid_weight_N=mg,
        support_relative_error=abs(support[use,2].mean()/mg-1),mean_support_N=support[use,2].mean(),
        mean_applied_over_water_weight=-A[use,:,2].sum(axis=1).mean()/mg,
        mobile_vertex_transfer_N=moving[use].mean(),max_leak_count=int(nleak.max()),end_leaked=int(near[-1]),
        failed_radial_intersections=int(mis.sum()),peak_speed_m_s=float(d['fluid_max_v'].max()),
        liquid_impulse_defect=norm(residual[1:]).mean()/dt/mg,harvest_defect=norm(defect[1:]).mean()/mg,
        lagged_transfer_defect=trans[1:].mean()/mg,moment_defect_over_weight_radius=norm(terr[1:]).mean()/(mg*.03),
        max_particle_one_step_m=step.max(),late_level_change_m=abs(q99[use]-q99[0]).max(),
        area_ratio_min=np.min(ar/ar[:1]),orientation_min=orient.min(),fixed_error_m=displacement[:,fixed].max(),
        max_wall_motion_m=face_motion.max(),press_min_radial_m=radial.min(),late_mean_wall_motion_m=face_motion[use].mean(),
        peak_mobile_transfer_N=moving.max(),clamped_mapped_fraction=-A[use][:,fixed,2].sum(axis=1).mean()/mg)
    return v,s
