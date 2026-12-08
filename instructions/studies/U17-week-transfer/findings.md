# U17 三周迁移验证停止记录

**U17-v01 · blocked / invalid。** 18 个预定方案中调用 CBC 3 次（固定 3、自由 0），2 次 Optimal 并通过逐时读回，1 次超时，15 次未运行。未完成整个比较，不判定小配置的供电能力，也不生成三周自由选型图。

## 输入阶段

全年输入 results/annual/U11R02-v01/input_8760h.csv 为 2023 年 UTC 气象换算风光与构造负荷。排除 U16 的 1 月 1–7 日后，352 个日界起算的七天窗口参与选择。下表日期均含首尾日。

|窗口|日期 UTC|冻结输入指标|小配置按 B 是否零缺供|自由 B−A 容量、功率、成本|
|---|---|---:|---|---|
|风光富余|7 月 6–12 日|富余 2726.25 MWh|未运行|未运行|
|连续低风低光|12 月 12–18 日|最长连续 41 小时|未运行|未运行|
|净负荷高峰|1 月 12–18 日|最高 170.10 MW|未运行|未运行|

新的共同边界为 0–29869 MWh、0–326 MW。选周记录与边界证书见 windows.json 和 freeze.json。两套移植配置均位于范围内部，无自由解可作边界判断。

## 已核验的局部结果

富余周，U16 大配置（907.874 MWh / 53.480 MW）按 A/B 均零缺供（0 小时、最大 0 MW）。A 的成本为 5858201.23 元、弃电 1829.661 MWh；B 为 5806851.74 元、1737.182 MWh。相同配置允许跨日使成本减少 51349.49 元、弃电减少 92.479 MWh。费用分项、未舍入数据见汇总。此结果仅涉及大配置及一个窗口。

第 3 案 surplus_A_small 达到继承 U16 的 60 秒 subprocess 超时。已捕获的 CBC 标准输出显示可行整数解与下界尚有差距；截断日志没有 Optimal 证明。因此没有逐时可审计的第 3 个正式解。超时不能说明储能不足。未改变求解预算或替换验证周，不估计其余结果，不外推年收益。

## 证据与复跑

- [结果目录](../../../results/optimization/U17-v01/) 中 candidates.csv、windows.json 保存候选分数与三个 UTC 窗口、输入哈希、边界证书。summary.csv、audit.json 和两个逐时 CSV 仅含已核验方案。
- [超时日志](../../../results/optimization/U17-v01/surplus_A_small_failure_stdout.log) 和 [运行清单](../../../results/optimization/U17-v01/run_manifest.json) 保留失败案例、实际调用数和异常。未生成 figures/optimization/U17-v01/。
- 从仓库根目录以新编号复跑入口为 `python run_week_transfer.py --run-id U17-reproduction-01`。代码验证冻结输入及选周结果，遇异常即停。本轮没有重试；超时行为受运行环境影响。
- 专项 `python -m unittest discover -s tests -p test_week_transfer.py` 为 3/3，全量 `python -m unittest discover -s tests` 为 172/172。测试通过不改变研究判定。
