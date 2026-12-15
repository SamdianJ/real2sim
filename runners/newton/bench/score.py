"""Deterministic offline reduction. Never substitutes simulation for a real validation set."""
import argparse,csv,hashlib,importlib,io,json,operator,pathlib,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'bench'
OPS={'<':operator.lt,'>':operator.gt,'==':operator.eq,'<=':operator.le,'>=':operator.ge}
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def normjson(val):
    if isinstance(val,dict):return {k:normjson(v) for k,v in val.items()}
    if isinstance(val,(list,tuple)):return [normjson(v) for v in val]
    if isinstance(val,np.ndarray):return normjson(val.tolist())
    if isinstance(val,np.generic):return normjson(val.item())
    if isinstance(val,float) and not np.isfinite(val):return None
    return val
def dump(p,v):
    v=normjson(v)
    Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def name(case):
    if case in ('03','04'):return 'rods'
    return 'scene'+case
def get_config(p,variant):
    if variant=='nominal':return dict(p['nominal'])
    return p['nominal']|p['variations'][variant]
def gate(rules,metrics):
    rows=[]
    for g,k,op,v in rules:
        x=metrics.get(k)
        if x is None or v is None or not np.isfinite(x):result='inconclusive'
        else:result='pass' if OPS[op](x,v) else 'fail'
        rows.append(dict(group=g,metric=k,value=x,op=op,threshold=v,result=result))
    def aggregate(rs):
        if any(r['result']=='fail' for r in rs):return 'fail'
        return 'pass' if rs and all(r['result']=='pass' for r in rs) else 'inconclusive'
    groups={g:aggregate([r for r in rows if r['group']==g]) for g in ['protocol','behavior','numerical_guard']}
    return dict(rules=rows,groups=groups,verdict=aggregate(rows) if all(v!='inconclusive' for v in groups.values()) else ('fail' if 'fail' in groups.values() else 'inconclusive'))
def validate_data(d,hz,duration):
    t=d['time_s']
    if t.ndim!=1 or len(t)!=int(round(hz*duration))+1 or not np.all(np.isfinite(t)) or np.any(np.diff(t)<=0):
        raise ValueError("invalid time axis or missing samples")
    if np.max(abs(t-np.arange(len(t))/hz))>1e-8:
        raise ValueError("wrong step size or initial/final time")
    for key in d:
        if np.issubdtype(d[key].dtype,np.number) and not np.all(np.isfinite(d[key])):
            raise FloatingPointError(f'nonfinite values in {key}')
    for key in ('particle_q','body_q','force_N','contact_counts'):
        if key in d and len(d[key])!=len(t):raise ValueError(f'wrong length: {key}')
    if 'body_q' in d and np.max(abs(np.linalg.norm(d['body_q'][:,:,3:],axis=-1)-1))>.001:
        raise FloatingPointError("invalid body orientation")
def bytes_csv(cols):
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow(cols)
    for row in zip(*cols.values(),strict=True):
        w.writerow('' if v is None else ('%.10g'%v) for v in row)
    return s.getvalue().encode()
def reduce_data(case,d,c):
    mod=importlib.import_module('bench.metrics_'+name(case))
    return mod.summarize(case,d,c)
def assess(folder,generate_trace=False):
    folder=Path(folder)
    rp=folder/'run.json';run=read(rp)
    case=run['id'];source=HERE/'protocols'/(case+run.get('study','')+'.json')
    frozen=folder/'protocol.json';raw=folder/'raw.npz'
    module=HERE/('metrics_'+name(case)+'.py')
    base=dict(id=case,variant=run['variant'],real_validation='inconclusive',rl_validation='not_tested',
        source_kind=run['source_kind'],evidence_level='provisional_requirements',
        hashes={'run':sha(rp),'case':sha(frozen),'scorer':sha(__file__),'metric_code':sha(module) if module.exists() else None})
    if case in ('06','07','08','09','02') and (HERE/'metrics_soft.py').exists():
        base['hashes']['metrics_soft']=sha(HERE/'metrics_soft.py')
    if run['status']!='completed':
        return base|dict(verdict=run['status'],reason=run.get('reason',''))
    if sha(frozen)!=run['case_sha256'] or sha(source)!=sha(frozen):
        raise ValueError('case definition changed')
    if sha(raw)!=run['raw_sha256']:raise ValueError('raw trajectory changed')
    p=read(frozen)
    if p['id']!=case or get_config(p,run['variant'])!=run['config']:
        raise ValueError("case parameters differ from the frozen definition")
    c=run['config']
    with np.load(raw,allow_pickle=False) as z:
        d={k:z[k] for k in z.files}
    base['hashes']['raw']=sha(raw)
    validate_data(d,c['steps_per_s'],c['duration_s'])
    v,s=reduce_data(case,d,c)
    if 'residual_J' in d:
        v['solver_residual_J']=d['residual_J']
        s['max_residual_J']=float(np.max(d['residual_J'][1:]))
        s['p95_residual_J']=float(np.percentile(d['residual_J'][1:],95))
        s['peak_residual_s']=float(d['time_s'][np.argmax(d['residual_J'])])
    if 'time_s' not in v or not np.array_equal(v['time_s'],d['time_s']):raise ValueError('incomplete summary time axis')
    encoded=bytes_csv(v); trace=folder/'trace.csv'
    if generate_trace and not trace.exists():trace.write_bytes(encoded)
    if not trace.exists() or trace.read_bytes()!=encoded:raise ValueError('trace differs from independent reconstruction')
    base['hashes']['trace']=sha(trace)
    base.update(metrics=normjson(s))
    base.update(gate(p['rules'],base['metrics']))
    return normjson(base)
def safe_assess(folder,generate_trace=False):
    try:return assess(folder,generate_trace)
    except FloatingPointError as err:
        return dict(verdict='fail',reason=str(err),groups={'numerical_guard':'fail'},real_validation='inconclusive')
    except (KeyError,TypeError,ValueError,OSError,IndexError,ImportError) as err:
        return dict(verdict='inconclusive',reason=str(err),real_validation='inconclusive')
def cli(argv=None):
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--out',type=Path)
    args=p.parse_args(argv)
    result=safe_assess(args.folder)
    if args.out:dump(args.out,result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return {'pass':0,'fail':1,'unsupported':3}.get(result['verdict'],2)
if __name__=='__main__':raise SystemExit(cli())
