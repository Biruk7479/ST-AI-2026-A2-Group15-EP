#!/bin/sh
# Reproduce every number of the paper from scratch (resumable: an interrupted run continues where it stopped).
# DM-EP runs are kept in their own folders (results/runs_v2, results/runs_highdim_v2), because the analysis
# reads DM-EP only from there; the baselines go to results/runs and results/runs_highdim.
set -e
cd "$(dirname "$0")/.."
LIST="import sys; sys.path[:0] = ['experiments', 'src']"
DMEP=$(python -c "$LIST; import run_all; print(' '.join(run_all.DMEP_VARIANTS))")
BASE=$(python -c "$LIST; import run_all; print(' '.join(m for m in run_all.METHODS if m not in run_all.DMEP_VARIANTS))")
HD_BASE=$(python -c "$LIST; import highdim; print(' '.join(m for m in highdim.QUALITY_METHODS if not m.startswith('dmep')))")

python -m pytest -q                                                   # unit tests
python experiments/walkthrough_ep.py                                  # worked example of Section 3
python experiments/run_all.py --methods $BASE --seeds 0-29 --workers 7                     # baselines, 15 datasets x 30 seeds
python experiments/run_all.py --methods $DMEP --seeds 0-29 --workers 7 --out results/runs_v2   # DM-EP + ablations + sensitivity
python experiments/dynmsc_baseline.py --workers 7                     # DynMSC baselines
python experiments/highdim.py quality --methods $HD_BASE --workers 7  # high-dimensional sets, baselines (+ DynMSC)
python experiments/highdim.py quality --methods dmep dmep_true_k --no-dynmsc --workers 7 --out results/runs_highdim_v2
python experiments/abc_hybrid.py --workers 2                          # ABC hybrid at N = 60,000
python experiments/scaling.py                                         # Covertype N = 2k..50k, one job at a time
python experiments/highdim.py scaling                                 # Moons-D, N = 2k..50k, one job at a time
python analysis/paper_results.py                                      # paper/tables/*.tex, paper/figures/*
python analysis/dynmsc_ms.py                                          # paper/tables/dynmsc.tex
python analysis/highdim_results.py                                    # paper/tables/highdim_*.tex, figures/highdim.pdf
python analysis/pool_distortion.py                                    # paper/tables/pool_distortion.tex (Proposition 2)
python analysis/abc_results.py                                        # paper/tables/abc.tex, figures/abc.pdf
python analysis/make_results.py --allow-incomplete                    # extra CSV summaries (results/tables)

# Journal version: density-valley objective, held-out suite, NN-Descent scaling (paper/journal)
BENCH=data/benchmark
if [ ! -d "$BENCH" ]; then
  git clone https://github.com/gagolews/clustering-data-v1.git "$BENCH"
  git -C "$BENCH" checkout -q 1f187014a812470156d0c7443c33adc077b8c130
fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1
python experiments/suite.py --bench "$BENCH" --group told quick ours heavy ablation --workers 6    # 96 datasets, 5 groups
if [ ! -f results/big_scaling.csv ]; then                              # one process per run; appends a row each
  for s in covertype moons200; do for n in 10000 50000 100000; do for b in nnd exact; do python experiments/big_scaling.py $s $n $b 0; done; done; done
  for a in "covertype 200000" "moons200 200000" "covertype 581012" "moons200 500000"; do python experiments/big_scaling.py $a nnd 0; done
fi
python analysis/journal_results.py                                    # paper/journal/tables, figures/held.pdf
python analysis/journal_extras.py --bench "$BENCH"                    # worked example, failure cases, ablation by k
