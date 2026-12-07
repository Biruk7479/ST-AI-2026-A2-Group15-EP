#!/bin/sh
# Reproduce every number of the paper from scratch (about 4-5 h on a 4-core laptop; the runner is resumable).
set -e
python -m pytest -q                                                  # unit tests
python experiments/walkthrough_ep.py                                 # numbers of Sec. 3.8
METHODS=$(python -c "import sys; sys.path[:0]=['experiments','src']; import run_all; print(' '.join(run_all.METHODS))")
python experiments/run_all.py --methods $METHODS --seeds 0-29 --workers 7     # 15 datasets x 24 methods x 30 seeds
python experiments/dynmsc_baseline.py --workers 7                  # DynMSC baseline (added later), 900 runs
python experiments/scaling.py                                        # Covertype N = 2k..50k, one job at a time
python analysis/paper_results.py                                     # paper/tables/*.tex, paper/figures/*.pdf|svg
python analysis/dynmsc_ms.py                                         # paper/tables/dynmsc.tex
python analysis/make_results.py --allow-incomplete                   # extra CSV summaries (results/tables)
