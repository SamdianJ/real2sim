"""Cap/bottle dynamics audited from independently logged generalized loads and velocities."""
import numpy as np
def summarize(case,d,c):
    t=d['time_s'];step=t[1]
    q=d['q'];v=d['v']
    if q.shape!=(len(t),3) or v.shape!=q.shape:raise ValueError('missing coordinates')
    if np.any(q[0]) or np.any(v[0]):raise ValueError('nonzero initial state')
    phi,angle,z=q.T
    yaw,theta=np.rad2deg(phi),np.rad2deg(angle)
    L,R,friction,load,_,_=d['actuators'].T
    tau=d['qfrc_applied'];C=d['qfrc_constraint'];eq=d['eq_record']
    h=c['lead_m']/(2.*np.pi)
    F=eq[:,1]
    # Generalized constraint load on the cap is -h*F plus any end-stop torque.
    # Reaction on the bottle is minus the total torque on the cap from the thread.
    stop=C[:,1]+h*F
    thread=friction-C[:,1]
    active=abs(thread)>.015
    def win(x,y):return (t>=x)&(t<=y)
    re=[win(1.98,2.49),win(6.58,7.09)]
    opened=win(4.50,4.60);closed=win(9.2,9.4)
    drive=np.column_stack([L+R,R-friction,load])
    valid=bool((abs(drive-tau)<1.e-6).all() and (abs(R)<=c['right_cap_Nm']*np.r_[0.,d['command'][:-1,2]]+1.e-10).all() and
         (abs(L)<=c['left_cap_Nm']+1.e-10).all() and (eq[1:,0]==int(c['screw'])).all() and not d['runtime_armature'].any())
    a=np.diff(v,axis=0,prepend=v[:1])/step
    maxerr=abs(z-.006/(2.*np.pi)*angle)
    err=abs(z-angle*h)
    formula=np.column_stack([c['bottle_I_kgm2']*a[:,0],c['cap_I_kgm2']*(a[:,0]+a[:,1]),c['axial_mass_kg']*a[:,2]])
    defect=formula-np.column_stack([L+thread,R-thread,load+C[:,2]])
    rot_err=abs(defect[:,:2]).sum()/(abs(L).sum()+abs(R).sum()+2*abs(thread).sum()+1.e-12)
    z_err=abs(defect[:,2]).sum()/(abs(load).sum()+abs(C[:,2]).sum()+1.e-12)
    # Isolate the pure equality row away from active mechanical stops.
    inside=(theta>5.)&(theta<265.)
    reciprocity=abs(C[:,2]-F)*h+abs(C[:,0])
    reciprocity[inside]+=abs(stop[inside])
    stroke=[]
    for start,sign in [(.25,1.),(2.91,1.),(4.85,-1.),(7.51,-1.)]:
        m=theta[win(start,start+1.30)]
        stroke.append(float(sign*(m[-1]-m[0])))
    dq=np.diff(q,axis=0,prepend=q[:1])
    eqwork=np.cumsum(F*(dq[:,2]-h*dq[:,1]))
    fwork=np.cumsum(-friction*dq[:,1])
    extwork=np.cumsum(L*dq[:,0]+R*(dq[:,0]+dq[:,1])+load*dq[:,2])
    stopwork=np.cumsum(stop*dq[:,1])
    energy=.5*(c['bottle_I_kgm2']*v[:,0]**2+c['cap_I_kgm2']*(v[:,0]+v[:,1])**2+c['axial_mass_kg']*v[:,2]**2)
    mask=(abs(load)>1.e-3)&inside
    s=dict(correct_drive=int(valid),regrip_max_Nm=abs(R[re[0]|re[1]]).max(),regrip_slip_deg=max(np.ptp(theta[m]) for m in re),
       open_min_deg=theta[opened].min(),open_max_deg=theta[opened].max(),open_lift_error_m=abs(z[opened]-.0045).max(),
       open_lift_m=z[opened].mean(),close_max_deg=abs(theta[closed]).max(),close_lift_m=z[closed].mean(),
       brace_max_deg=abs(yaw).max(),left_opposes_fraction=float((L[active]*thread[active]<0).mean()) if active.any() else 0.,
       stroke_count=int(np.sum(np.array(stroke)>110)),stroke_deg=stroke,peak_overtravel_deg=max(float(theta.max()-270),float(-theta.min()),0.),
       algorithm_lead_error_m=err.max(),lead_residual_m=maxerr.max(),state_projection_error=d['state_error'].max(),
       transfer_imbalance_Nm=reciprocity.max(),angular_impulse_rel=rot_err,axial_impulse_rel=z_err,
       thread_peak_Nm=abs(thread).max(),right_peak_Nm=abs(R).max(),left_peak_Nm=abs(L).max(),
       coupling_torque_Nm=np.median(h*F[mask]) if mask.any() else None,
       max_equality_work_J=abs(eqwork).max(),friction_work_J=fwork[-1],ext_work_J=extwork[-1],limit_work_J=stopwork[-1],
       max_work_defect_J=abs(energy-eqwork-extwork-stopwork-fwork).max(),
       stop_peak_Nm=abs(stop).max(),movement_deg=theta.max(),warnings=int(d['warning_count'].sum()))
    trace=dict(time_s=t,cap_deg=theta,cap_lift_m=z,bottle_deg=yaw,cap_world_deg=yaw+theta,omega_rel_rad_s=v[:,1],
        lead_error_m=z-.006/(2*np.pi)*angle,right_Nm=R,left_Nm=L,thread_Nm=thread,stop_Nm=stop,drag_Nm=friction,
        axial_N=load,equality_N=F,screw_torque_Nm=h*F,eq_work_J=eqwork,friction_work_J=fwork,ext_work_J=extwork,kinetic_J=energy)
    return trace,s
