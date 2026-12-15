"""Command line entry point for this scenario. Run with --help."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from bench.case_io import simulate_cli
if __name__=="__main__": raise SystemExit(simulate_cli(HERE))
