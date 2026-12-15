"""Load this frozen case, call the common adapter; no path or solver hidden in this file."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from bench.case_io import load_case, simulate
def load(): return load_case(HERE)
def run(output,protocol=None,variant='nominal',device=None,use_graph=True):
    return simulate(HERE,output,protocol,variant,device,use_graph)
