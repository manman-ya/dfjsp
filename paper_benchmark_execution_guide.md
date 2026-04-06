# Paper Benchmark Execution Guide (LA01-LA20)

## 1. Environment
```powershell
conda activate dfjsp-ga-ts
python -m pip install matplotlib numpy
```

## 2. Run A-F Pipeline (No Code Modification Needed)
From repository root:

```powershell
python scripts/run_paper_benchmark.py `
  --data-dir data `
  --manifest reports/benchmark_manifest_la20.csv `
  --factory-counts 2 3 4 `
  --runs 10 `
  --seed-base 42 `
  --pop-size 40 `
  --pc 0.8 `
  --pm 0.2 `
  --max-iter 4000 `
  --tabu-limit-max 4000 `
  --tabu-every 1 `
  --heartbeat-every 20 `
  --preview-rows 6 `
  --out-dir reports/paper_la20_benchmark
```

说明：
- 当前脚本按论文停止条件执行：达到实例 `LB` 或达到 `maxIter` 即结束单次 run。

## 3. Resume If Interrupted
```powershell
python scripts/run_paper_benchmark.py `
  --data-dir data `
  --manifest reports/benchmark_manifest_la20.csv `
  --factory-counts 2 3 4 `
  --runs 10 `
  --seed-base 42 `
  --pop-size 40 `
  --pc 0.8 `
  --pm 0.2 `
  --max-iter 4000 `
  --tabu-limit-max 4000 `
  --tabu-every 1 `
  --resume `
  --heartbeat-every 20 `
  --preview-rows 6 `
  --out-dir reports/paper_la20_benchmark
```

## 4. What Intermediate Progress Looks Like
Console heartbeat sample:

```text
[RUN 21/600 3.5%] f=2, la03, run=1/10, seed=42, best=349.000, iter=2, elapsed=110.23s
[SNAPSHOT] completed=20/600 (3.3%)
  f=2, la01, runs=10, best=413.000, mav=413.000, tav=136.40s
  f=2, la02, runs=10, best=394.000, mav=394.000, tav=165.35s
```

## 5. Monitor Progress From Another Terminal
Live status:
```powershell
Get-Content reports/paper_la20_benchmark/progress_status.json
```

Latest partial summary:
```powershell
Get-Content reports/paper_la20_benchmark/progress_snapshot.csv -TotalCount 20
```

Latest run records:
```powershell
Get-Content reports/paper_la20_benchmark/progress_tail.csv -Tail 20
```

## 6. Final Outputs
- `reports/paper_la20_benchmark/paper_benchmark_runs.csv`
- `reports/paper_la20_benchmark/paper_benchmark_histories.jsonl`
- `reports/paper_la20_benchmark/paper_benchmark_summary.csv`
- `reports/paper_la20_benchmark/table5_la01_la20_reproduced.csv` and `.md`
- `reports/paper_la20_benchmark/table6_la01_la20_reproduced.csv` and `.md`
- `reports/paper_la20_benchmark/table7_la01_la20_reproduced.csv` and `.md`
- `reports/paper_la20_benchmark/paper_comparison_report.md`
- `reports/paper_la20_benchmark/plots/` (convergence + boxplot pngs)
- `reports/paper_la20_benchmark/plots_index.md`
