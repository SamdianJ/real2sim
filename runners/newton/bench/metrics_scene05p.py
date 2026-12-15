"""Whole-cable initial assembly gate and a short-time impulse audit. Original 05 rules retained."""
from pathlib import Path
import json,itertools
import numpy as np
from .metrics_scene05 import summarize as original, distance_convex
from .metrics_rods import material_points,norm

def clearance(a,b,r,z):
    inp=Path(__file__).resolve().parent/'inputs'
    spec=json.loads((inp/'05.json').read_text(encoding='utf8'))
    with np.load(inp/'05.npz',allow_pickle=False) as db:
        solids=[db[o['key']]+(np.asarray(spec['flaps'][o['body']]['pivot']) if o['body']>=0 else 0.) for o in spec['pieces']]
        tags=[p['holder']+'/'+p['key'] for p in spec['pieces']]
    signs=np.array(list(itertools.product([-1.,1.],repeat=3)))
    solids+=[np.array([x,0.,z+.009])+signs*[.0035,.0055,.009] for x in [-.012,.012]]
    solids.append(np.array([.068,.04675,-.0177])+signs*[.1905,.1905,.005])
    tags.extend(['left-prong','right-prong','plate'])
    rows=[]
    for tag,geom in zip(tags,solids,strict=True):
        j=np.flatnonzero(np.all(np.maximum(np.minimum(a,b)-geom.max(0),geom.min(0)-np.maximum(a,b))<r+.001,axis=1))
        if not len(j):continue
        g=distance_convex(a[j],b[j],geom)-r
        rows.extend((float(d),int(seg),tag) for d,seg in zip(g,j,strict=True))
    return sorted(rows)
def summarize(case,d,c):
    v,s=original(case,d,c)
    t=d['time_s'];rod=d['rod_ids']
    x,y,nodes,jump,strain=material_points(d['body_q'][:,rod],d['rest'])
    initial=d['placed']
    gap=clearance(x[0],y[0],c['radius_m'],v['tool_z_m'][0])
    support=norm(d['force_N'][:,3].astype(float))
    u=t<=.010
    j=np.argmax(jump)
    speed=norm(np.diff(nodes,axis=0,prepend=nodes[:1]))*c['steps_per_s']
    dif=norm(nodes[0]-initial)
    l1=norm(np.diff(d['rest'],axis=0));l2=norm(np.diff(initial,axis=0))
    s.update(all_initial_gap_m=gap[0][0],initial_pair=gap[0][2],initial_segment=gap[0][1],
       initial_overlaps=sum(a<0 for a,b,z in gap),placement_error_m=dif.max(),requested_length_error_m=abs(l1-l2).max(),
       initial_gate_error_m=norm(nodes[0,d['window']]-d['rest'][d['window']]).max(),
       clamp_initial_error_m=norm(nodes[0,[0,1,-2,-1]]-d['rest'][[0,1,-2,-1]]).max(),
       max_reference_change_m=norm(d['undeformed']-d['rest']).max(),guide_peak_N=support.max(),
       guide_10ms_impulse_Ns=float((support[u]).sum()/c['steps_per_s']),max_jump_s=t[j],
       max_speed_first10ms_m_s=speed[u].max(),max_axial_10ms=strain[u].max(),
       jump_after10ms=jump[~u].max(),list_overflow=int(d['body_list_overflow'].max()))
    v.update(guide_reaction_N=support,max_speed_m_s=speed.max(axis=1),strain_max=strain)
    return v,s
