# U17R02 富余周小配置每日归位

**complete / supported · U17R02-v01**。HiGHS 1.12.0 在 1.204 秒内对原归档 MPS 返回 Optimal，单次调用，1 个搜索节点。上下界同为 5608685.719720905 元，原生相对间隙 0。CBC 原先在搜索日志中记录的 5608685.7 元与本次最优值在其显示精度内一致。

2023 年 7 月 6–12 日 UTC，固定能量 490.3815789471967 MWh、功率 48.93999999999999 MW，每日归位。本次整数调度的周总成本为 5608685.72 元，弃电 2781.933780 MWh，缺供 0 MWh、0 小时，最大缺供功率 0 MW。

归档 MPS 与列映射的 SHA-256 均匹配原清单。模型最小化，目标偏移为零。锁定 E/P 的线性费用项含周投资及固定运维。168 个模式变量均为 [0,1] 整数变量。完整精度列值映射到逐时 CSV 后，最大整数偏差 4.12e-13 以内。互斥、功率平衡、SOC 递推与每日归位、跨午夜爬坡和成本分项均通过审计。重算周成本与原生目标差 4.94e-8 元以内。

[结果目录](../../../results/optimization/U17R02-v01/) 中 highs.log、highs.sol、primal.json、bounds.json 保存原生记录；hourly.csv、audit.json 对应导出的调度及独立读回审计。preflight.json 记录模型与目标核验，run_manifest.json 记录版本、预算和哈希。

根目录运行 `python run_surplus_highs.py --run-id U17R02-reproduction-01`，每次使用新编号。使用本次清单所列 Python 环境，通过 SciPy 自带的原生 HiGHS 绑定读取 MPS。相关专项测试 10/10。
