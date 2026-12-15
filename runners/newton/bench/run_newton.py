"""Run registered probes, generating immutable directories for each variant."""
import argparse,traceback,shutil,sys,importlib,time,json
from pathlib import Path
from importlib.metadata import version
from .score import HERE,ROOT,read,dump,sha,safe_assess,name,get_config
import numpy as np

def launch(case,variant,target,device='cuda:0',use_graph=True,study=''):
    target=Path(target)
    target.mkdir(exist_ok=False,parents=True)
    proto=HERE/'protocols'/(case+study+'.json')
    frozen=target/'protocol.json'
    shutil.copyfile(proto,frozen)
    p=read(frozen); c=get_config(p,variant)
    run={'schema_version':'1.0','run_id':target.name,'id':case,'variant':variant,'study':study,
         'source_kind':'simulation','origin':p['kind'],'config':c,'case_sha256':sha(frozen),
         'solver':{'name':p.get('solver','SolverVBD'),'version':version('newton'),'warp':version('warp-lang'),'device':device,
         'dt_s':1/c['steps_per_s']},'scene_representation':p['motion'],'object_motion_mode':'forward_dynamics',
         'seed':None,'status':'started','files':{}}
    for x in [Path(__file__),HERE/'engine.py',HERE/'soft.py',HERE/(name(case)+'.py'),*sorted((HERE/'inputs').glob(case+'*'))]:
        if x.is_file():run['files'][x.relative_to(ROOT).as_posix()]=sha(x)
    dump(target/'run.json',run)
    start=time.perf_counter()
    try:
        sim=importlib.import_module('bench.'+name(case))
        state,stats=sim.run(case,c,device=device,use_graph=use_graph)
        run['sim_elapsed_s']=time.perf_counter()-start
        run['stats']=stats
        np.savez_compressed(target/'raw.npz',**state)
        run['raw_sha256']=sha(target/'raw.npz')
        run['status']='completed'
    except Exception as err:
        run['status']='crashed'
        run['reason']=f'{type(err).__name__}: {err}'
        (target/'traceback.txt').write_text(traceback.format_exc(),encoding='utf-8')
        traceback.print_exc()
    dump(target/'run.json',run)
    score=safe_assess(target,generate_trace=True)
    dump(target/'score.json',score)
    print(case,variant,score.get('verdict'),score.get('reason') or score.get('metrics'),flush=True)
    return score
def cli(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('cases',nargs='+')
    p.add_argument('--variants',nargs='+',default=['nominal'])
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--study',default='')
    p.add_argument('--device',default='cuda:0');p.add_argument('--no-graph',action='store_true')
    args=p.parse_args(argv)
    error=False
    for case in args.cases:
        proto=read(HERE/'protocols'/(case+args.study+'.json'))
        variants=['nominal',*proto['variations']] if args.variants==['all'] else args.variants
        for v in variants:
            score=launch(case,v,args.out/(case+'-'+v),args.device,not args.no_graph,args.study)
            if score['verdict'] not in ('pass','fail'):error=True
    return 2 if error else 0
if __name__=='__main__': raise SystemExit(cli())
