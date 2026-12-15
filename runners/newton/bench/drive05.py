"""Only for the C05 boundary study. Keep the post-approach trajectory fixed."""
import numpy as np
def approach(times,params):
    from .scene05 import tcp_z
    t=times if params['press'] else np.zeros_like(times)
    mode=params['rise']
    dur=float(params['approach_s'])
    if not (0.<dur<=.15):raise ValueError('approach outside preload window')
    if mode=='original':return tcp_z(t)
    if mode!='quintic':raise ValueError('invalid approach')
    u=np.clip(t/dur,0.,1.)
    s=u**3*(10.+u*(-15.+6.*u))
    return np.where(t<dur,.0223-.0128*s,tcp_z(t))
