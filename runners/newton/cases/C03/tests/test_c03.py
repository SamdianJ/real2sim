"""synthetic_fixture: protocol bookkeeping and rule edges only. No physical claim."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE.parents[1]))
from bench.case_io import load_case, synthetic_checks
def test_contract():
    synthetic_checks(load_case(HERE))
if __name__=="__main__": test_contract()
