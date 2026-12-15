import numpy as np
from scipy.spatial.transform import Rotation
from .metrics_soft import solid_signals,localvec,norm,sample_indices,samples,signed_profile
def summarize(case,d,c):
    t=d['time_s'];x=d['particle_q'];tool=d['body_q'][:,0].astype(float)
    hold=t>=2.12;start=np.flatnonzero(hold)[0]
    v,s=solid_signals(d,c,hold)
    n=c['ring_sectors'];nc=c['cross_sides']+1
    sec=x.reshape(len(x),n,nc,3).astype(float)
    center=sec[:,:,0];z=sec[...,2];r=norm(sec[...,:2])
    circumference=norm(np.roll(center,-1,axis=1)-center).sum(axis=1)
    stretch=circumference/circumference[0]-1
    zlo=z.min(axis=2)-.1405
    zhi=.1515-z.max(axis=2)
    catch=(zlo>=0)&(zhi>=0)&(r.min(axis=2)<.0250)
    captured=catch.sum(axis=1)
    missed=np.flatnonzero(captured!=n); onset=missed[-1]+1 if len(missed) else 0
    tilt=norm(Rotation.from_quat(tool[:,3:]).apply([0,0,1])[:,:2])
    clearance=.02645*np.sqrt(1-tilt**2)-.0255-norm(tool[:,:2])-tilt*.053
    gap=tool[:,2]-.032*tilt-z.max(axis=(1,2))
    drift=norm(center[hold]-center[start]).max()
    push=d['force_N'][:,1,2].astype(float)
    # Actual undeformed meridian. Neither penalty radius nor triangle sagitta is subtracted.
    edges=sample_indices(d['faces'])
    penetration=[]
    for i in range(0,len(x),24):
        a=samples(x[i:i+24].astype(float),d['faces'],edges)
        b=localvec(a,tool[i:i+24])
        rows=[]
        for coords,key in ((a,'shaft'),(b,'sleeve')):
            vals=signed_profile(norm(coords[:,:,:2]),coords[:,:,2],d[key])
            rows.append(np.maximum(0,-vals.min(axis=1)))
        penetration.append(np.stack(rows,axis=1))
    pen=np.concatenate(penetration)
    v.update(stretch=stretch,sections=catch[:,::n//48].sum(axis=1),sections_all=captured,lower_margin_m=zlo.min(axis=1),upper_margin_m=zhi.min(axis=1),
        push_N=push,sleeve_height_m=tool[:,2],overlap_shaft_m=pen[:,0],overlap_tool_m=pen[:,1])
    s.update(stretch_peak=stretch.max(),stretch_final=stretch[-1],recovery=stretch.max()-stretch[-1],
        captured_min=captured[hold].min(),sect_count=n,captured_fraction=captured[hold].min()/n,seated_from_s=t[onset] if onset<len(t) else None,
        lower_margin_m=zlo[hold].min(),upper_margin_m=zhi[hold].min(),
        peak_push_N=push.max(),peak_push_s=t[push.argmax()],peak_push_10ms_N=np.max(np.convolve(push,np.ones(max(1,round(.010*c['steps_per_s'])))/max(1,round(.010*c['steps_per_s'])),mode='valid')),
        free_gap_m=gap[hold].min(),released_peak_N=np.abs(push[hold]).max(),drift_m=drift,
        bore_clearance_m=clearance.min(),overlap_m=pen.max(),peak_overlap_s=t[pen.max(axis=1).argmax()],shaft_sleeve_overlap_m=pen.max(axis=0))
    # Separate unit-mass and geometry sensitivity: retain same density, record analytic volume deficit.
    s.update(mass_fraction=s['mass_kg']/(c['rho_kg_m3']*2*np.pi**2*.024*.004**2),
             sagitta_land_m=.0255*(1-np.cos(np.pi/c['mesh_sectors'])),
             sagitta_cross_m=.004*(1-np.cos(np.pi/c['cross_sides'])),
             sagitta_major_m=.024*(1-np.cos(np.pi/n)),
             overflow_max=int(np.max(d['body_list_overflow'])))
    return v,s
