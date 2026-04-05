# 三实例复现执行指南

## 1. 环境
请使用你指定的虚拟环境：

```powershell
conda activate dfjsp-ga-ts
```

如果你的环境还没安装绘图库，先安装：

```powershell
python -m pip install numpy matplotlib pandas
```

## 2. 运行三实例复现 + 出图
在仓库根目录执行：

```powershell
python scripts/reproduce_three_instances.py `
  --instances la01 la02 la03 `
  --data-dir data `
  --factory-count 2 `
  --runs 10 `
  --seed-base 42 `
  --pop-size 40 `
  --pc 0.8 `
  --pm 0.2 `
  --max-iter 4000 `
  --tabu-limit-max 4000 `
  --use-lb-stop `
  --trend-runs 1 `
  --out-dir reports/three_instance_reproduction
```

说明：
- `--use-lb-stop`：达到已知 LB 后提前停止（la01/02/03 已内置 LB）。
- `--trend-runs`：参数趋势图每个参数水平做几次独立运行；`1` 更快，`3` 更稳定但更慢。
- 默认会输出简洁中间日志（当前实例、run进度、每次run结果、画图进度）。
- 若你不想看中间日志，可加：`--quiet`。

## 3. 输出文件
输出目录：`reports/three_instance_reproduction`

主要结果：
- `run_results.csv`：三实例 10 次独立运行明细。
- `best_fitness_summary.csv`：每实例的 best/mean/std 汇总。
- `histories.json`：每次运行的收敛历史。
- `convergence_la01.png` / `convergence_la02.png` / `convergence_la03.png`：每实例收敛曲线图。
- `boxplot_best_la01.png` / `boxplot_best_la02.png` / `boxplot_best_la03.png`：每实例 10 次最优适应度箱线图。
- `parameter_trend.csv`：参数趋势原始统计。
- `parameter_trend.png`：参数趋势图（PS、Pc、Pm、maxIter）。

## 4. 只跑主实验，不画参数趋势（更快）

```powershell
python scripts/reproduce_three_instances.py `
  --instances la01 la02 la03 `
  --data-dir data `
  --factory-count 2 `
  --runs 10 `
  --seed-base 42 `
  --pop-size 40 `
  --pc 0.8 `
  --pm 0.2 `
  --max-iter 4000 `
  --tabu-limit-max 4000 `
  --use-lb-stop `
  --skip-trend `
  --out-dir reports/three_instance_reproduction
```

## 5. 论文级（LA01~LA20）批量运行
如果你要按论文参数口径批跑 20 个实例（2/3/4 工厂、每实例 10 次），请使用：

`paper_benchmark_execution_guide.md`
