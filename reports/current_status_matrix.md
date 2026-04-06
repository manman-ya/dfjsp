# Current Status Matrix (Paper Reproduction, LA01-LA20 Scope)

## Algorithm Level
| Item | Paper Requirement | Current Status | Notes |
|---|---|---|---|
| Critical-factory-guided crossover | Required | Done | `ga.py` has critical-factory-aware factory/job/machine crossover |
| Critical-factory-guided mutation | Required | Done | `ga.py` has factory/job/machine mutation constrained by critical factory |
| TS on critical factory only | Required | Done | `tabu_search_pop` applies TS to critical factory per individual |
| N8/Nk style neighborhood | Required | Done | operation move + machine move implemented in `tabu_search.py` |

## Execution Protocol
| Item | Paper Requirement | Current Stage Target | Status |
|---|---|---|---|
| Profile and defaults | PS=40, Pc=0.8, Pm=0.2, maxIter=4000 | same | In progress (implemented `paper` profile in `main.py`) |
| Termination condition | LB reached or maxIter reached | run to maxIter (no LB early stop) | Implemented in `paper` profile |
| Benchmark scope | 69 instances | LA01-LA20 (20 instances) | Scoped down intentionally |
| Independent runs | 10 runs per instance | same | Supported in `run_paper_benchmark.py` |

## Reporting
| Item | Paper Requirement | Current Stage Target | Status |
|---|---|---|---|
| Run-level CSV | Required | yes | Ready (`paper_benchmark_runs.csv`) |
| Instance summary (Best/Mav/Tav) | Required | yes | Ready (`paper_benchmark_summary.csv`) |
| Table 5/6/7 style outputs | Required | LA01-LA20 overlap only | Ready (`table5/6/7_la01_la20_reproduced`) |
| Comparison report | Required | yes | Ready (`paper_comparison_report.md`) |

## Progress Monitoring
| Artifact | Purpose |
|---|---|
| `progress_status.json` | overall progress ratio and timestamp |
| `progress_snapshot.csv` | aggregated partial summary during run |
| `progress_tail.csv` | latest run records for quick inspection |
