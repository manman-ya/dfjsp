# Java 版 DFJSP-GA-TS 复现为 Python 的详细计划

## 1. 目标

将 `dfjsp_ga_ts/dfjsp_ga_ts` 目录下的 Java 实现，完整迁移为 Python 版本，并尽量保持：

1. 算法流程一致。
2. 随机行为一致或可复现。
3. 数据结构和中间状态一致。
4. 最终调度结果、每代最优值变化趋势、局部搜索行为可对照验证。

这个项目不是简单的“语法翻译”，而是要保留原始实现中的：

- 三段式染色体编码。
- 单工厂解码逻辑。
- 关键路径禁忌搜索。
- 工序移动与换机移动的回滚判断。
- 适应度评估和种群更新逻辑。

---

## 2. 原始 Java 工程的核心结构

### 2.1 主流程

主入口在 `Main.java`：

1. 读取数据文件。
2. 初始化种群。
3. 保存全局最优解。
4. 循环执行：
   - 交叉
   - 变异
   - 禁忌搜索
   - 更新种群
   - 更新全局最优
5. 输出结果。

### 2.2 核心类职责

- `Data.java`
  - 读取实例文件。
  - 保存工件数、机器数、工序数、加工时间、可选机器编号。
- `Operation.java`
  - 表示某个工件的某道工序。
  - 保存 `JP/JS/MP/MS` 四个邻接指针。
  - 保存当前机器编号和在机器链中的位置。
- `GraphFactory.java`
  - 构造所有 `Operation` 对象和工序链。
- `Decode.java`
  - 将工件序列解码为机器上的实际排程。
  - 计算单工厂 makespan。
- `Chrom.java`
  - 单工厂子解。
  - 负责图结构和编码之间互转。
- `FSG.java`
  - 整体个体。
  - 包含工厂分配、工件顺序、机器索引。
- `Population.java`
  - 初始化种群。
  - 选出当前最优个体。
- `GA.java`
  - 交叉、变异、更新种群。
  - 调用禁忌搜索。
- `TabuSearch.java`
  - 关键路径搜索。
  - 生成可行移动。
  - 执行工序移动和换机移动。
- `Calculation.java`
  - 估价函数。
  - 为禁忌搜索的候选 move 打分。
- `Tabu.java`
  - 记录禁忌对象和禁忌持续时间。
- `ChangedMachine.java`
  - 记录某个工序换到哪些机器、可插入位置是什么。
- `PathInfo.java`
  - 记录从起点/终点到某个节点的最长路径值。

---

## 3. Python 目标工程结构

建议在仓库中新建一个独立目录，例如：

```text
dfjsp_ga_ts_py/
  config.py
  data.py
  models.py
  graph_factory.py
  decode.py
  calculation.py
  tabu_search.py
  ga.py
  population.py
  main.py
  utils.py
tests/
  test_data.py
  test_decode.py
  test_ga.py
  test_tabu_search.py
  test_integration.py
```

### 3.1 模块建议

- `models.py`
  - `Operation`
  - `PathInfo`
  - `ChangedMachine`
  - `Tabu`
  - `FSG`
  - `Chrom`
- `data.py`
  - `Data`
  - 实例解析
- `graph_factory.py`
  - `create_operation_arr`
- `decode.py`
  - `fitness_of_single_factory`
  - `decode_of_single_factory`
- `calculation.py`
  - 所有估价公式
- `tabu_search.py`
  - `TabuSearch`
- `ga.py`
  - 交叉、变异、更新种群
- `population.py`
  - 初始化种群、获取最优解
- `utils.py`
  - 随机数、数组交换、深拷贝工具、禁忌判断
- `main.py`
  - 复现 Java 主流程

---

## 4. 类与函数的迁移映射

### 4.1 `Data.java` -> `data.py`

#### 需要实现的内容

- 解析输入文件。
- 保持内部编号从 0 开始。
- 保存：
  - `job_count`
  - `machine_count`
  - `factory_count`
  - `operation_count`
  - `total_operation`
  - `process_time`
  - `process_machine`

#### 注意点

Java 中读取时机器编号会减 1：

```java
processMachine[i][operationNum][k] = readLine[j + 2*k + 1] - 1;
```

Python 版必须保留同样的内部约定。

---

### 4.2 `Operation.java` -> `Operation`

#### 需要保留的字段

- `job`
- `operation_num`
- `machine_index`
- `machine_location`
- `JS`
- `JP`
- `MS`
- `MP`

#### 必须特别注意

`Operation` 在 Java 中重写了 `equals` / `hashCode`，只按：

- `job`
- `operation_num`

来识别对象。

Python 里应实现：

- `__eq__`
- `__hash__`

并保持和 Java 一致，不要把可变字段放进 hash。

---

### 4.3 `GraphFactory.java` -> `graph_factory.py`

#### 需要实现

构建二维 `Operation` 数组：

- 第 1 维：工件
- 第 2 维：工序

并建立：

- `JP`：前一道工序
- `JS`：后一道工序

这是所有后续算法的基础。

---

### 4.4 `Decode.java` -> `decode.py`

#### 需要实现

- `fitness_of_single_factory`
- `decode_of_single_factory`
- `print_of_single_factory`

#### 关键点

Java 的解码不是简单按顺序排队，而是：

1. 按工件序列依次取当前工件的当前工序。
2. 根据机器可用时间和工件前序完成时间，插入到机器甘特图中的合适空档。
3. 更新每道工序的开始/结束时间。
4. 最终求 makespan。

#### 为什么必须保真

这是评价函数本体。只要这里和 Java 有一点偏差，后面的 GA 和 TabuSearch 再正确也没有意义。

---

### 4.5 `Chrom.java` -> `Chrom`

#### 需要实现

- 保存：
  - `code`
  - `machine_index_arr`
  - `operation_arr`
  - `gantt_graph_sequence`
  - `fitness`
- 实现：
  - `transfer_graph`
  - `transfer_code`
  - `clone`

#### 关键点

`Chrom` 是局部搜索的状态载体。它同时维护：

- 编码层状态
- 图结构状态
- 调度结果状态

Python 里建议保留这种结构，不要一开始就大改成纯函数式，否则会很难对照 Java 行为。

---

### 4.6 `FSG.java` -> `FSG`

#### 需要实现

- `factory_arr`
- `job_arr`
- `machine_index_arr`
- `fitness_arr`
- 初始化：
  - 随机工厂分配
  - 随机工件顺序
  - 随机机器索引
- `clone`

#### 说明

`FSG` 是整体个体，表示：

1. 工件分到哪个工厂。
2. 每个工厂内部的工件顺序。
3. 每道工序选哪台可选机器。

---

### 4.7 `Population.java` -> `population.py`

#### 需要实现

- `initialize_pop`
- `get_best`

#### 说明

初始化逻辑是：

1. 生成一个随机 `FSG`。
2. 按工厂拆分工件。
3. 每个工厂生成一个 `Chrom`。
4. 计算每个工厂 fitness。
5. 组装成种群个体。

---

### 4.8 `GA.java` -> `ga.py`

#### 需要实现

- 交叉：
  - 工厂交叉
  - 工件交叉
  - 机器交叉
- 变异：
  - 工厂变异
  - 工件变异
  - 机器变异
- 禁忌搜索驱动：
  - `tabu_search_pop`
- 种群更新：
  - `update_pop`

#### 关键点

交叉和变异都要保留 Java 里的随机分支逻辑和概率控制。

---

### 4.9 `Calculation.java` -> `calculation.py`

#### 需要实现

- `estimate`
- `lambda_UtoV_0W`
- `lambda_UtoV_WN`
- `lambda_VtoU_0W`
- `lambda_VtoU_WN`
- `estimate_change_machine`
- `get_accumlated_fitness`

#### 说明

这是禁忌搜索的估价器。

建议在 Python 中先把这些函数写成纯函数，输入：

- `L_0Tov`
- `L_uTon`
- `operation`
- `data`

输出一个整数估价，避免混入状态修改。

---

### 4.10 `TabuSearch.java` -> `tabu_search.py`

#### 需要实现

- `L_0Tov`
- `L_uTon`
- `critical_path`
- `feasible_move`
- `feasible_machine_move`
- `move`
- `move_u_to_v`
- `move_v_to_u`
- `move_inner_to_u`
- `move_inner_to_v`
- `move_machine`
- `satisfy_u_to_v`
- `satisfy_v_to_u`

#### 这是最难的部分

原因不是代码量，而是它对状态对象依赖极强：

- `Operation` 之间有前后指针。
- 同一条机器链中，移动会改变多个节点的位置。
- 禁忌判断依赖“临时移动后再回滚”的机制。

#### 建议实现顺序

1. 先实现 `L_0Tov` 和 `L_uTon`。
2. 再实现关键路径分块。
3. 再实现工序移动。
4. 再实现换机移动。
5. 最后接入禁忌表和回滚判断。

---

### 4.11 `Utils.java` -> `utils.py`

#### 需要实现

- `shuffle`
- `exchange`
- `copy_2d_arr`
- `is_forbid`
- `is_forbid_machine`
- `move`
- `move_back`

#### 要点

`is_forbid` 和 `is_forbid_machine` 不是简单判断，而是：

1. 临时施加移动。
2. 检查是否命中禁忌表。
3. 立即回滚。

这个行为在 Python 中必须保持一致。

---

## 5. 推荐的实现顺序

### 第一阶段：基础结构

1. 实现 `Data`。
2. 实现 `Operation`、`PathInfo`、`ChangedMachine`、`Tabu`。
3. 实现 `GraphFactory`。

### 第二阶段：单工厂解码

4. 实现 `Decode`。
5. 先完成单元测试，验证 makespan 与 Java 一致。

### 第三阶段：个体与种群

6. 实现 `Chrom`。
7. 实现 `FSG`。
8. 实现 `Population`。

### 第四阶段：遗传算子

9. 实现 `GA` 的交叉和变异。
10. 实现种群更新。

### 第五阶段：禁忌搜索

11. 实现 `Calculation`。
12. 实现 `TabuSearch`。
13. 实现禁忌判断和回滚。

### 第六阶段：主程序

14. 实现 `main.py`。
15. 接入命令行参数、随机种子、日志输出。

### 第七阶段：回归验证

16. 使用 `la01.txt`、`la02.txt`、`la03.txt` 做对照测试。
17. 固定随机种子，比较每代 best 值。
18. 记录最终最优值和工厂级 fitness 数组。

---

## 6. 验证策略

### 6.1 数据层验证

先验证：

- `job_count`
- `machine_count`
- `operation_count`
- `process_time`
- `process_machine`

与 Java 输出一致。

### 6.2 解码层验证

固定一组：

- `code`
- `machine_index_arr`

比较 Java 和 Python 的：

- 每台机器上的工序序列
- 每道工序的开始/结束时间
- makespan

### 6.3 算法层验证

固定随机种子后比较：

- 初始种群最优值
- 若干代后的 best 值轨迹
- 最终最优解

### 6.4 局部搜索验证

对单个 `Chrom` 比较：

- 关键路径
- 可行 move 数量
- 选择的 move 类型
- 最终 fitness

---

## 7. 最容易出错的地方

1. `Operation` 的哈希和比较规则。
2. 深浅拷贝不一致导致对象状态串改。
3. 机器编号是否统一 0-based。
4. `decode` 的插空逻辑是否完全一致。
5. `tabu search` 中的回滚是否完整。
6. 随机数是否统一管理。
7. `move` 执行后，机器链和位置是否同步更新。
8. `transfer_graph` 和 `transfer_code` 的互转逻辑是否闭环。

---

## 8. 实施建议

### 建议 1

先做“保真版”，不要先优化结构。

### 建议 2

先让 Python 跑通一个实例，并与 Java 的输出对齐，再考虑重构。

### 建议 3

不要跳过测试。最关键的是：

- 数据解析测试
- 解码测试
- TabuSearch 测试
- 端到端回归测试

### 建议 4

把随机种子固定下来，便于逐步定位差异。

---

## 9. 结论

这个 Java 工程可以完整迁移到 Python，但正确的方式不是“逐行翻译”，而是：

1. 先锁定数据和对象模型。
2. 再复现解码和评价函数。
3. 再复现遗传算子。
4. 最后攻克禁忌搜索。
5. 用小规模数据做回归对照。

只要以上步骤按顺序推进，Python 版是可以完整实现并复现原始 Java 代码行为的。

