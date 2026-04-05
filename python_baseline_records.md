# Python Baseline Records

> 说明：本文件用于记录 `la01/la02/la03` 在固定参数下的 Python 基线结果。
> 本轮不自动运行，请按下方命令在本地执行后回填。

## 已有阶段性基线（paper 风格，2 factories，来自 `reports/three_instance_reproduction`）
| instance | best_of_10 | mean_of_10 | std_of_10 | source_file | record_date |
|---|---:|---:|---:|---|---|
| la01 | 413.0 | 413.0 | 0.0 | reports/three_instance_reproduction/best_fitness_summary.csv | 2026-04-05 |
| la02 | 394.0 | 394.0 | 0.0 | reports/three_instance_reproduction/best_fitness_summary.csv | 2026-04-05 |
| la03 | 349.0 | 349.0 | 0.0 | reports/three_instance_reproduction/best_fitness_summary.csv | 2026-04-05 |

## 固定参数
- `lite` 模板：
  `python -m dfjsp_ga_ts_py.main --profile lite --file data\\{instance}.txt --factory-count 3 --pop-size 40 --termination-times 30 --seed 42 --trace --trace-every 5 --assert-chains`
- `full` 模板：
  `python -m dfjsp_ga_ts_py.main --profile full --file data\\{instance}.txt --factory-count 3 --pop-size 40 --termination-times 30 --seed 42 --trace --trace-every 5 --assert-chains`

## 结果记录（lite）
| instance | bestFitness | factoryArr | jobArr | machineIndexArr | record_date |
|---|---|---|---|---|---|
| la01 | TODO | TODO | TODO | TODO | TODO |
| la02 | TODO | TODO | TODO | TODO | TODO |
| la03 | TODO | TODO | TODO | TODO | TODO |

## 结果记录（full）
| instance | bestFitness | factoryArr | jobArr | machineIndexArr | record_date |
|---|---|---|---|---|---|
| la01 | TODO | TODO | TODO | TODO | TODO |
| la02 | TODO | TODO | TODO | TODO | TODO |
| la03 | TODO | TODO | TODO | TODO | TODO |

## 对照备注
- 若 Java 与 Python 数值不一致，先比 `decode` 层（单工厂 makespan）再比 TS move 估值。
- 记录是否开启了 `--trace-tabu` 或 `--trace-tabu-brief`，以免日志级别影响排查路径。
