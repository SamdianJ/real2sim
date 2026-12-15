"""Retain the original 05p checks; independently compare the fork input to the exact schedule."""
from .metrics_scene05p import summarize as base
import numpy as np
def summarize(case,d,c):
    v,m=base(case,d,c)
    t=d['time_s'] if c['press'] else np.zeros_like(d['time_s'])
    assert c['rise'] in ('original','quintic')
    a=np.clip(t/c['approach_s'],0.,1.)
    b=np.clip((t-.15)/.31,0.,1.);r=np.clip((t-1.5)/.72,0.,1.)
    initial=(1.-a)**2 if c['rise']=='original' else 1.-(6.*a**5-15.*a**4+10.*a**3)
    z=.0095+.0128*initial-.0073*(3*b*b-2*b**3)+.103*(3*r*r-2*r**3)
    err=float(np.max(abs(v['tool_z_m']-z)))
    if err>3e-7:raise ValueError('wrong drive shape')
    m.update(drive_error_m=err)
    return v,m
