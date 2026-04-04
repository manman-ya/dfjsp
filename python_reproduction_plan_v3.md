# Python 复现计划 V3（先简化跑通，再全流程复现）

## 当前实现盘点
- 已实现模块：`data.py`、`models.py`、`graph_factory.py`、`decode.py`、`chrom.py`、`fsg.py`、`population.py`、`ga.py`、`calculation.py`、`tabu_search.py`、`utils.py`、`main.py`。
- 已实现测试：`tests/test_data.py`、`tests/test_decode.py`、`tests/test_ga.py`、`tests/test_tabu_search.py`、`tests/test_integration.py`。
- 已补齐能力：
1. `decode.print_of_single_factory(code, machine_index, data)`。
2. `main.py` 新增 `--print-schedule`。
3. `main.py` 新增两种运行配置：`--profile lite|full`（默认 `lite`）。
4. 已增加 TS 简略心跳日志：`--trace-tabu-brief --trace-tabu-brief-every`（`--trace` 且未开 `--trace-tabu` 时自动启用）。
5. 已增加链损坏防护：`TabuSearch._l_0_tov/_l_u_ton` 与 `Chrom.transfer_code` 的“无进展死循环守卫”。

## 未实现项
1. Java/Python 完整对照基线尚未完成（同实例、同参数、同随机种子对照）。
2. `la01/la02/la03` 的 Python 基线记录尚未填写（需本地运行后回填到 `python_baseline_records.md`）。
3. 暂未做“自动化对照报告脚本”（当前为手工比对）。

## 下一阶段任务(P0/P1/P2)
- P0（先简化跑通，已落地）
1. 默认使用 `lite` 模式运行主流程。
2. `lite` 策略：
   - 降低 TS 频率（默认每 3 代一次）。
   - 仅对 top-k 个体执行 TS（默认 `pop_size/4`）。
   - 降低单次 TS 内循环上限（默认 120）。
3. 保留完整模式 `--profile full`，可一键恢复接近 Java 的完整流程（每代、全种群、`TABU_LIMIT_MAX=3000`）。
- P1（确认可运行稳定）
1. 先在 `lite` 下用 `la01` 跑通并记录输出结构。
2. 再用 `la02/la03` 验证可复现性（固定 seed）。
3. 回填 `python_baseline_records.md` 的 lite 基线。
- P2（再做全流程复现）
1. 切换 `--profile full` 重跑 `la01/la02/la03`。
2. 建立 full 基线，和 lite 基线并行记录。
3. 与 Java 输出做分层对照：先 decode，再局部搜索，再端到端最优轨迹。

## 测试与验收标准
1. 结构合法：`factory_arr`、`job_arr`、`machine_index_arr` 长度与边界正确。
2. 局部搜索合法：关键路径分块和 move 后链结构一致（`MP/MS` 与 machine_location 同步）。
3. 可复现：固定输入+seed，多次运行结果一致。
4. 分阶段验收：
   - Phase A：`lite` 能稳定跑通并输出可记录结果。
   - Phase B：`full` 跑通且行为可与 Java 对照。

## 运行步骤
1. 进入目录：`d:\Code\re_code\dfjsp\A-Hybrid-Genetic-Tabu-Search-Algorithm`
2. 激活环境：`conda activate dfjsp-ga-ts`
3. 跑完整全流程（非简化，接近 Java 逻辑）：
`python -m dfjsp_ga_ts_py.main --profile full --file data\\la01.txt --factory-count 3 --pop-size 40 --termination-times 30 --seed 42`
4. 跑完整全流程 + 简略中间过程（推荐）：
`python -m dfjsp_ga_ts_py.main --profile full --file data\\la01.txt --factory-count 3 --pop-size 40 --termination-times 30 --seed 42 --trace --trace-every 5`
5. 打开链一致性断言（每次 tabu move 后检查，异常即停）：
`python -m dfjsp_ga_ts_py.main --profile full --file data\\la01.txt --factory-count 3 --pop-size 40 --termination-times 30 --seed 42 --trace --trace-every 5 --assert-chains`
6. 如果需要详细调度打印：
`python -m dfjsp_ga_ts_py.main --profile full --file data\\la01.txt --factory-count 3 --pop-size 40 --termination-times 30 --seed 42 --print-schedule`
7. 追踪参数：
- `--trace-every`：每 N 代输出一次中间统计。
- `--trace-preview`：每个工厂展示的工件序列预览长度。
- `--trace-bar-width`：工厂负载条形图宽度。
- `--trace-job-sample` / `--trace-op-sample`：数据概览时打印的 job/op 样本大小。
8. TS 详细追踪参数（日志很长，按需开）：
- `--trace-tabu`：输出 tabu 搜索迭代日志。
- `--trace-tabu-every`：每 N 次 tabu 迭代输出一次。
- `--trace-tabu-brief`：输出简略心跳日志（推荐）。
- `--trace-tabu-brief-every`：每 N 次 tabu 迭代输出一次简略心跳（建议 20~100）。
- `--assert-chains`：每次 move 后做链完整性断言，发现异常立即停止。

## 输出样例说明
- 主程序会输出：
1. `globalBest: [f1, f2, f3]`
2. `profile: lite|full, tabuEvery: ..., tabuTopK: ..., tabuLimitMax: ...`
3. 每代最优：`gen1: xxx`、`gen2: xxx`...
4. 结束信息：`bestFitness`、`factoryArr`、`jobArr`、`machineIndexArr`
- 开启 `--trace` 后额外输出：
1. `dataSummary`：实例基本信息（作业数、机器数、总工序数）和部分工序可选机器/时间。
2. `populationStats`：每代种群 best/avg/worst。
3. `factoryLoadByJobs` 与 `factoryLoadByOperations`：ASCII 条形图展示分配负载。
4. `jobSeqPreview`：每个工厂当前工件序列片段，便于观察“怎么分配、怎么演化”。
- 开启 `--trace-tabu` 后额外输出：
1. 每次 tabu 迭代的 move 数量、候选估值、执行 move 类型。
2. 是否改进（`improve/no-improve`）与停滞计数。
3. 若 `--assert-chains` 开启，链异常会输出 `[CHAIN-CHECK] ...` 并立即停止。
- 开启 `--trace-tabu-brief`（或仅开 `--trace`）后额外输出：
1. 每个 factory 的 TS 调度开始/结束。
2. 每 N 次迭代一条心跳：当前 path、history best、停滞进度条、候选规模。
3. 若结构损坏导致无法继续解码，会抛出 `deadlock` 异常并立即停止（避免“无输出卡住”）。
- 当启用 `--print-schedule` 时，额外输出每个工厂的机器序列与时间段。
