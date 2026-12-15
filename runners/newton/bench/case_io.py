"""Case boundary, reproducible run and explicit offline verdict.
Case launchers pin the declared scenario and protocol. Historical runs use a detached
catalog instead of overwriting the captured run. These are integrity checks, not signatures.
"""
import argparse,json,sys,math,operator,os,platform
from pathlib import Path
import numpy as np
from .score import ROOT,HERE,OPS,read,dump,sha,safe_assess,name,get_config
EXIT={'pass':0,'fail':1,'inconclusive':2,'crashed':2,'unsupported':3}
def checked(path,filehash,kind):
    if not path.is_file() or sha(path)!=filehash:raise ValueError(f'{kind} missing or changed: {path.name}')
def local(path):
    p=(ROOT/path).resolve()
    if not p.is_relative_to(ROOT.resolve()):raise ValueError('path outside package')
    return p
def load_case(folder,validate=True):
    folder=Path(folder)
    catalog=read(ROOT/'schema/catalog.json')
    schema=ROOT/'schema/case.schema.json'
    checked(schema,catalog['schema_sha256'],'schema')
    f=folder/'case.json'
    entry=[r for r in catalog['cases'] if local(r['path'])==f.resolve()]
    if len(entry)!=1:raise ValueError('case not registered')
    checked(f,entry[0]['sha256'],'case')
    c=read(f)
    if c['id']!=entry[0]['id']:raise ValueError('wrong case')
    if validate:
        from jsonschema import Draft202012Validator
        Draft202012Validator(read(schema)).validate(c)
        for p in c['probes']:checked(local(p['config_path']),p['sha256'],'protocol')
    return c
def protocol_of(c,tag=None):
    if tag is None:tag=c['id'][-2:]
    for p in c['probes']:
        if p['key']+p['study']==tag:return p
    raise ValueError(f'unregistered protocol {tag} for {c["id"]}')
def bindings(c,protocol):
    # Include transitive dependencies and all inputs for this task.
    d={}
    for path in [*HERE.glob('*.py'),*(HERE/'inputs').glob(c['id'][-2:]+'*')]:
        if path.is_file():d[path.relative_to(ROOT).as_posix()]=sha(path)
    return d
def simulate(folder,output,protocol=None,variant='nominal',device=None,use_graph=True):
    c=load_case(folder);p=protocol_of(c,protocol)
    if variant not in p['variants']:raise ValueError(f'{variant} not registered')
    if device is None:device='cpu' if p['key']=='02s' else 'cuda:0'
    out=Path(output)
    if out.exists():raise FileExistsError('choose a new run directory')
    # Reject an unintended upgrade or missing input before running.
    from importlib.metadata import version
    ref=read(ROOT/'evidence/audit/runtime.json')
    if version('newton')!=ref['packages']['newton'] or version('warp-lang')!=ref['packages']['warp-lang']:
        raise ValueError('Newton/Warp version mismatch. Use a separate version audit before comparing.')
    deps=bindings(c,p)
    from .run_newton import launch
    launch(p['key'],variant,out,device,use_graph,p['study'])
    stamp=dict(id=c['id'],version=c['version'],scenario_sha=sha(Path(folder)/'case.json'),
         protocol_sha=p['sha256'],run_sha=sha(out/'run.json'),score_sha=sha(out/'score.json'),
         solver_commit=ref['release'],python=platform.python_version(),dependencies=deps)
    dump(out/'binding.json',stamp)
    return score_run(folder,out)
def validate_stamp(casefile,c,p,run_dir,r):
    sf=Path(casefile)
    path=run_dir/'binding.json'
    if path.is_file():
        obj=read(path)
        if obj['id']!=c['id'] or obj['version']!=c['version'] or obj['protocol_sha']!=p['sha256']:raise ValueError('provenance mismatch')
        for name_,expected in [(sf,obj['scenario_sha']),(run_dir/'run.json',obj['run_sha']),(run_dir/'score.json',obj['score_sha'])]:
            checked(name_,expected,'binding')
        if obj['solver_commit']!=read(ROOT/'evidence/audit/runtime.json')['release']:raise ValueError('wrong solver revision')
        if not obj['dependencies'] or set(obj['dependencies'])!=set(bindings(c,p)):raise ValueError('incomplete dependency manifest')
        for k,expected in obj['dependencies'].items():checked(local(k),expected,'dependency')
        return 'registered_run'
    cat=ROOT/'evidence/analysis/trials.json'
    if cat.is_file():
        h=sha(run_dir/'run.json')
        rows=[v for v in read(cat) if v['run_sha']==h and v['probe']==p['key'] and v['protocol']==p['key']+p['study']]
        if rows:
            checked(run_dir/'score.json',rows[0]['score_sha'],'archived score')
            return 'archived_run'
    raise ValueError('no binding or matching historical trial; use the case launcher')
def check_conditions(c,p,r):
    runtime=read(ROOT/'evidence/audit/runtime.json')['packages']
    if r['source_kind']!='simulation' or r['object_motion_mode']!='forward_dynamics' or r['origin']!=read(local(p['config_path']))['kind']:
        raise ValueError('untrusted source or object-motion mode')
    engine=r['solver']
    if engine['name']!=p['engine'] or engine['version']!=runtime['newton'] or engine['warp']!=runtime['warp-lang']:
        raise ValueError('solver version or type mismatch')
    if r['id']!=p['key'] or r.get('study','')!=p['study']:raise ValueError('wrong probe')
    if p['key']=='02s' and engine['device']!='cpu':raise ValueError('wrong device')
    if r['variant'] not in p['variants'] or r['case_sha256']!=p['sha256']:raise ValueError('wrong scenario')
    if r['status']!='completed':return
    cfg=get_config(read(local(p['config_path'])),r['variant']);stats=r['stats']
    if r['config']!=cfg:raise ValueError('modified runtime configuration')
    if r['scene_representation']!=p['representation']:raise ValueError('motion description changed')
    if stats['iterations']!=cfg['iterations'] or stats['steps']!=round(cfg['duration_s']*cfg['steps_per_s']):raise ValueError('incomplete solver duration')
    for v in [stats['dt_s'],engine['dt_s']]:
        if not math.isclose(v,1./cfg['steps_per_s'],rel_tol=1.e-10):raise ValueError('dt mismatch')
def inline_rule(rule,value):
    if value is None or rule['threshold'] is None:return 'inconclusive'
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value):return 'inconclusive'
    return 'pass' if OPS[rule['op']](value,rule['threshold']) else 'fail'
def score_run(folder,run_dir):
    try:
        c=load_case(folder);run_dir=Path(run_dir)
        r=read(run_dir/'run.json');p=protocol_of(c,r['id']+r.get('study',''))
        check_conditions(c,p,r)
        provenance=validate_stamp(Path(folder)/'case.json',c,p,run_dir,r)
        score=safe_assess(run_dir)
        if score.get('rules'):
            if len(p['criteria'])!=len(score['rules']):raise ValueError('rule count drift')
            for a,b in zip(p['criteria'],score['rules'],strict=True):
                if a['metric']!=b['metric'] or a['group']!=b['group'] or inline_rule(a,b['value'])!=b['result']:
                    raise ValueError(f'compiled rule differs: {a["id"]}')
        if score.get('metrics') is not None:
            old=read(run_dir/'score.json')
            if any(score.get(k)!=old.get(k) for k in ['verdict','groups','rules']):raise ValueError('historical primary result differs')
        score.update(case_id=c['id'],verified_origin=provenance,scope='This probe only',full_scenario='inconclusive')
        return score
    except Exception as exc:
        return dict(verdict='inconclusive',reason=f'{type(exc).__name__}: {exc}',real_validation='inconclusive',rl_validation='not_tested')
def synthetic_checks(c):
    """synthetic_fixture. Exact binary64 strict/inclusive boundary equivalence."""
    assert c['kind']=='derived_probe' and c['status']['real_samples']==0
    assert len({q['key'] for q in c['channels']})==len(c['channels'])
    for p in c['probes']:
        origin=read(local(p['config_path']))
        assert len(p['criteria'])==len(origin['rules'])
        for a,b in zip(p['criteria'],origin['rules'],strict=True):
            assert [a['group'],a['metric'],a['original_op'],a['original_threshold']]==b
            assert inline_rule(a,None)=='inconclusive'
            assert inline_rule(a,float('nan'))=='inconclusive'
            val=b[-1]
            if val is None:continue
            for y in (math.nextafter(val,-math.inf),val,math.nextafter(val,math.inf)):
                assert inline_rule(a,y)==('pass' if OPS[b[2]](y,val) else 'fail')
def emit_score(r):
    print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
    return EXIT.get(r['verdict'],2)
def simulate_cli(folder):
    arg=argparse.ArgumentParser(description='Newton 1.9.0 独立动力学试验。输出目录必须为新目录。')
    arg.add_argument('--list',action='store_true')
    arg.add_argument('--protocol',help='例如 07-refine，默认本场景的第一份协议')
    arg.add_argument('--variant',default='nominal')
    arg.add_argument('--device',help='02s 默认 cpu，其他协议默认 cuda:0')
    arg.add_argument('--no-graph',action='store_true')
    arg.add_argument('--out',type=Path)
    opt=arg.parse_args()
    if opt.list:
        for p in load_case(folder)['probes']:print(p['key']+p['study'],p['engine'],' '.join(p['variants']))
        return 0
    if not opt.out:arg.error('--out is required unless --list')
    try:r=simulate(folder,opt.out,opt.protocol,opt.variant,opt.device,not opt.no_graph)
    except Exception as ex:r={'verdict':'inconclusive','reason':f'{type(ex).__name__}: {ex}'}
    return emit_score(r)
def score_cli(folder):
    par=argparse.ArgumentParser(description='离线重算原始轨迹，禁止以缓存分数代替核验。')
    par.add_argument('run_dir',type=Path)
    par.add_argument('--out',type=Path)
    opt=par.parse_args()
    if opt.out and opt.out.exists():par.error('output already exists')
    r=score_run(folder,opt.run_dir)
    if opt.out:dump(opt.out,r)
    return emit_score(r)
