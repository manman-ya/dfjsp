# 论文完整复现计划（代码-论文差异对照版）

## 1. 目标与范围
- 目标：在 `dfjsp-ga-ts` Python 环境中，按论文 *A hybrid genetic tabu search algorithm for distributed flexible job shop scheduling problems (JMS 2023)* 完整复现 HGTSA。
- 范围：
1. 算法机制复现（编码/解码、GA、TS、邻域、禁忌机制）。
2. 参数与终止条件复现（PS/Pc/Pm/maxIter）。
3. 实验协议复现（69 个基准实例、每实例独立运行 10 次、输出 Best/Mav/Tav）。
4. 结果对照复现（对齐论文 Table 4/5/6/7 的统计口径）。

## 2. 当前代码与论文差异（关键）

### 2.1 算法流程层面
- 论文：交叉/变异“基于关键工厂（critical factory）”设计；TS 只作用于关键工厂。
- 当前代码：
1. `ga.py` 的 `cross_factory/cross_job/cross_machine` 未使用关键工厂约束。
2. `ga.py` 的 `mutate_factory/mutate_job/mutate_machine` 未按关键工厂选择。
3. `ga.py` 的 `tabu_search_pop` 对每个个体的每个工厂都执行 TS（而非仅关键工厂）。
- 影响：核心创新点与论文不一致，结果对照价值有限。

### 2.2 参数与终止条件
- 论文参数（Taguchi 最优）：`PS=40, Pc=0.8, Pm=0.2, maxIter=4000`。
- 当前代码：`Pc=0.9, Pm=0.1, TABU_LIMIT_MAX=3000`，主循环是“最优不变次数 <= termination_times(默认30)”而非“迭代次数 <= maxIter 或达到 LB”。
- 影响：搜索行为与论文设置偏离，无法直接复现实验结论。

### 2.3 实验协议与数据集
- 论文：69 个 Giovanni-Pezzella 基准实例，按 2/3/4 工厂分组，每实例独立 10 次，统计 Best/Mav/Tav。
- 当前仓库：仅 `data/la01.txt~la03.txt`；无 69 实例批量实验脚本；无论文表格级自动对照报告。
- 影响：不能完成论文级复现，只能做样例跑通。

### 2.4 结果产物
- 论文：给出与 IGA/GA_JS/GA_OP/CRO 的表格对比与部分新上界。
- 当前仓库：无完整表格复现产出；`python_baseline_records.md` 仍是 TODO。

## 3. 复现实施计划（你确认后执行）

### 阶段 A：复现基线冻结（不改算法）
1. 固定运行环境：仅使用 `dfjsp-ga-ts`。
2. 固定随机机制：统一 seed 接口，区分“单次可复现”和“10 次独立运行”。
3. 记录当前基线（la01/la02/la03）作为回归对照。

交付：`reports/baseline_current_impl.md`

### 阶段 B：按论文重构 GA 主干
1. 新增关键工厂识别：以个体 `fitness_arr` 最大值对应工厂为关键工厂。
2. 重写三类交叉算子（FA/MS/OS）为“关键工厂约束版本”：
   - FA crossover：截段必须覆盖父或母的关键工厂元素。
   - MS crossover：纵向区间需包含关键工厂至少一个 job。
   - OS crossover：仅对关键工厂 job 集做分组继承。
3. 重写三类变异算子为“关键工厂驱动版本”：
   - factory mutation：从关键工厂选 job 外移。
   - machine mutation：仅关键工厂 jobs 的随机工序换机。
   - operation mutation：关键工厂内不同 job 工序交换。

交付：`dfjsp_ga_ts_py/ga.py`（论文一致版）+ 对应单元测试

### 阶段 C：按论文重构 TS 调度策略
1. 将 `tabu_search_pop` 改为“每个个体仅对关键工厂执行 TS”。
2. 保留 N8（关键路径块内/块间移动）与 Nk（跨机移动）邻域估值框架。
3. 补齐 aspiration/禁忌判定的论文口径日志与断言开关。

交付：`dfjsp_ga_ts_py/ga.py`、`dfjsp_ga_ts_py/tabu_search.py`、`tests/test_tabu_search.py`

### 阶段 D：参数与终止条件论文化
1. 默认参数改为：`PS=40, Pc=0.8, Pm=0.2, maxIter=4000`。
2. 主循环终止改为：
   - 达到对应实例 LB 时提前终止；或
   - 总迭代达到 `maxIter`。
3. 保留现有 `lite/full` 作为调试模式，但新增 `--profile paper`（论文模式）并作为复现实验入口。

交付：`dfjsp_ga_ts_py/main.py` + 参数文档

### 阶段 E：69 实例实验管线
1. 引入完整 DFJSP benchmark（2/3/4 工厂）与 LB/UB 元数据表。
2. 新增批量实验脚本：按实例、工厂数、10 次独立运行自动执行。
3. 自动汇总 Best/Mav/Tav 到 CSV/Markdown。

交付：
- `scripts/run_paper_benchmark.py`
- `reports/table4_table5_table6_table7_reproduced.csv`
- `reports/table4_table5_table6_table7_reproduced.md`

### 阶段 F：结果对照与误差分析
1. 与论文表格逐项对照，标记：一致/更优/更差。
2. 对不一致实例输出诊断：关键工厂识别、邻域规模、禁忌命中率、迭代轨迹。
3. 输出最终复现实验报告与可复跑命令。

交付：`reports/paper_reproduction_report.md`

## 4. 验收标准（Definition of Done）
1. 算法一致性：关键工厂驱动的 3 交叉 + 3 变异 + TS 仅关键工厂均已落地并测试通过。
2. 参数一致性：`paper` 模式默认参数与论文一致。
3. 协议一致性：69 实例 * 10 runs 的批量实验可一键执行并生成表格。
4. 结果可核验：提供与论文 Table 4/5/6/7 对照的复现表及差异说明。
5. 可复跑性：固定随机种子时结果可重复；不同 run-id 下可形成 10 次独立样本。

## 5. 执行顺序与预计工作量
1. 阶段 A-B-C：1~2 天（算法改造 + 单测）。
2. 阶段 D-E：0.5~1 天（实验管线与批跑）。
3. 阶段 F：0.5 天（结果对照与报告）。

总计：约 2~3.5 天（取决于 69 实例数据就绪程度与单次实验耗时）。

## 6. 运行环境约束（按你的要求）
- 所有 Python 执行统一使用：`dfjsp-ga-ts`。
- 示例调用（Windows）：
`D:\App\anaconda3\envs\dfjsp-ga-ts\python.exe -m dfjsp_ga_ts_py.main --profile paper --file data\\la01.txt --factory-count 2`

## 7. 我会在你确认后立即执行的内容
1. 先做阶段 A 的基线冻结与回归脚手架。
2. 紧接着完成阶段 B/C 的关键工厂机制改造。
3. 完成后先给你一版“中间可运行结果 + 差异回归报告”，再推进 69 实例全量实验。
