# 论文完整复现计划（更新版，基于当前代码状态）

> 说明：本次结论基于论文提取文本与仓库静态检查，不运行代码。

## 1. 目标
- 目标：对齐论文 *A hybrid genetic tabu search algorithm for DFJSP (JMS 2023)*，完成“算法机制 + 实验协议 + 结果表格”三级复现。
- 范围：
1. 机制复现：关键工厂驱动交叉/变异、TS 邻域与禁忌策略。
2. 协议复现（当前阶段）：先使用 `data/` 下 20 个实例（`la01~la20`），每实例独立 10 次、统计 Best/Mav/Tav。
3. 结果复现（当前阶段）：先完成 LA 系列可对齐部分的同口径报表与差异分析，再扩展到 69 实例全量。

## 2. 论文要求与当前状态对照

### 2.1 已完成（当前代码已具备）
1. 已有完整 Python 主体实现与测试骨架：`data/decode/chrom/fsg/population/ga/tabu_search/main` 及 `tests/*`。
2. 关键工厂机制已落地：
- `GA.critical_factory_index` 已实现。
- 交叉算子 `cross_factory/cross_job/cross_machine` 已引入关键工厂约束。
- 变异算子 `mutate_factory/mutate_job/mutate_machine` 已基于关键工厂执行。
3. TS 作用范围已符合论文口径：`tabu_search_pop` 当前只对每个个体的关键工厂执行 TS。
4. TS 邻域框架已实现：含工序移动（对应 N8 类）与换机移动（对应 Nk 类）的候选生成与评估流程。
5. 已有论文参数风格的三实例复现实验脚本：`scripts/reproduce_three_instances.py`，支持 `PS/Pc/Pm/maxIter`、10 次独立运行、CSV 与图表输出。
6. 已生成三实例结果产物：`reports/three_instance_reproduction/*`，包含 `run_results.csv`、`best_fitness_summary.csv`、收敛图、箱线图与参数趋势图。

### 2.2 未完成（与论文完整复现仍有差距）
1. 主入口 `main.py` 尚无 `paper` 统一模式：
- 当前仅 `lite/full`。
- 主循环仍以 `termination_times` 停止，而非“达到 LB 或迭代到 maxIter”。
2. 主程序默认参数未论文化：
- 类默认值仍是 `Pc=0.9, Pm=0.1`。
- `full` 模式默认 `tabu_limit_max=3000`，与论文 `maxIter=4000` 不一致。
3. 数据集与元数据不完整：
- 目前 `data/` 仅见 `la01~la20`，未见完整 69 实例集合（含 MT 系列及分组元数据）。
4. 缺少全量批跑与论文表格自动产出：
- 现有脚本聚焦 `la01~la03`，尚未形成 69 实例 * 10 runs 的一键流程。
- 尚未自动生成 Table 4/5/6/7 对照表（Best/Mav/Tav，同列对齐）。
5. 文档基线未同步：
- `python_baseline_records.md` 仍是 TODO 模板，未与 `reports` 现有结果对齐。

## 3. 新的复现计划（按当前状态重排）

### 阶段 A：状态冻结与文档校正（0.5 天）
1. 基于现有 `run_results.csv` 回填 `python_baseline_records.md`（至少 la01~la03）。
2. 新增“当前实现-论文要求”矩阵文档，避免旧计划中的过时判断继续传播。
3. 固定复现实验目录结构与命名规范（runs/history/summary/table）。

交付：
- 更新 `python_baseline_records.md`
- `reports/current_status_matrix.md`

### 阶段 B：主入口论文化（0.5 天）
1. 在 `main.py` 增加 `--profile paper`。
2. `paper` 默认参数：`PS=40, Pc=0.8, Pm=0.2, maxIter=4000`。
3. 终止条件切换为：
- 达到实例 LB 提前停止；或
- 总迭代达到 `maxIter`。
4. 保留 `lite/full` 作为调试模式，不破坏已有用法。

交付：
- `dfjsp_ga_ts_py/main.py`
- `three_instance_execution_guide.md`（补充 `paper` 用法）

### 阶段 C：20 实例元数据整理（先不补齐 69）（0.5 天）
1. 仅基于现有 `data/la01~la20` 生成实例清单与基准元数据（实例名、规模、LB/UB、可对齐论文表）。
2. 对 LA01~LA20 建立 2/3/4 工厂实验映射，明确哪些列可与论文表格逐行对照。
3. 对清单做完整性检查（数量=20，输入文件可直接批跑）。

交付：
- `reports/benchmark_manifest_la20.csv`

### 阶段 D：全量实验管线（1 天）
1. 新增 `scripts/run_paper_benchmark.py`：
- 按清单批跑 `la01~la20`；
- 每实例独立 10 runs；
- 输出 run-level 结果与实例级汇总（Best/Mav/Tav/Tav(s)）。
2. 支持断点续跑与失败重试（避免长任务中断后全量重来）。
3. 统一随机种子策略：可重复（固定 seed_base）+ 独立样本（seed_base + run_idx）。

交付：
- `scripts/run_paper_benchmark.py`
- `reports/paper_benchmark_runs.csv`
- `reports/paper_benchmark_summary.csv`

### 阶段 E：论文表格级复现与对照（0.5 天）
1. 自动生成 LA01~LA20 的阶段性对照结果表（Markdown + CSV），按 2/3/4 工厂分组。
2. 与论文 Table 5/6/7 中可重叠条目逐项对照，标记：一致 / 更优 / 更差 / 不可比。
3. 输出差异解释（参数、停止条件、实例数据、随机性、实现细节）。

交付：
- `reports/table5_la01_la20_reproduced.csv` + `.md`
- `reports/table6_la01_la20_reproduced.csv` + `.md`
- `reports/table7_la01_la20_reproduced.csv` + `.md`
- `reports/paper_comparison_report.md`

### 阶段 F：质量保障与收尾（0.5 天）
1. 增加关键行为测试：
- 关键工厂交叉/变异约束测试；
- TS 仅关键工厂测试；
- `paper` 终止条件测试。
2. 增加回归测试：小规模样例固定种子结果一致性。
3. 汇总最终“一键复现命令 + 结果目录说明”。

交付：
- `tests/test_paper_profile.py`（新增）
- `tests/test_critical_factory_ops.py`（新增）
- `reports/final_reproduction_report.md`

## 4. 验收标准（Definition of Done）
1. 算法一致性：关键工厂驱动的交叉/变异 + TS 仅关键工厂可由测试证明。
2. 参数一致性：`--profile paper` 默认参数与论文一致。
3. 协议一致性（当前阶段）：20 实例 * 10 runs 可一键执行，输出 Best/Mav/Tav。
4. 结果可核验（当前阶段）：LA01~LA20 的 2/3/4 工厂对照表与差异报告齐备。
5. 可复跑性：固定 seed 下可重复，批跑日志可追踪。

## 5. 推荐执行顺序
1. 先做阶段 A+B（统一入口与终止条件，防止后续数据口径漂移）。
2. 再做阶段 C+D（把批跑与数据资产做完整）。
3. 最后做阶段 E+F（生成论文级结果与报告）。
