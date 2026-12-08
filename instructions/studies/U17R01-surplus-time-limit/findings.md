# U17R01 单案诊断结果

本次运行未在 CBC 内部 300 秒限时内证明 surplus_A_small 最优。原生状态为 **Stopped on time limit**。搜索耗时 300.50 秒，CBC 总墙钟 300.53 秒，外层实测 300.557 秒，进程正常返回 0，未触发 330 秒外层超时。仅正式调用 1 次。其他 15 案未运行。原 U17-v01 完整保留。

|同一周总成本口径|元|
|---|---:|
|CBC 搜索记录最佳整数目标（最后可见于 300.50 秒）|5608685.7|
|CBC 终止摘要下界|5608283.593|
|按显示精度计算的绝对差距|约 402.107|

相对差距约 0.00716936%（绝对差距 / 最佳整数目标）。所有目标均含该周的储能投资及固定运维。终止摘要的 Objective value 为约 1e50，无可用的最终高精度上界，故上界采用 Cbc0005I 最后部分搜索记录的一位小数。CBC 日志中的整数解记录与保存的逐时向量应分别解读。

**物理审计未通过。** 文本解与原生二进制解报告目标 5606549.81737 元，低于已报告的下界，且不同于搜索中的整数目标。从二进制解导出的 168 行 CSV 有 15 小时同时充放电，不能认定是该最佳整数解。其功率平衡、SOC 递推与归位、午夜爬坡等满足原容差；这些检查不足以弥补互斥失败。未取得可独立验证的整数调度，不据此报告弃电或缺供。

## 证据与复跑

[运行目录](../../../results/optimization/U17R01-v01/) 下的 cbc.log、model.mps、columns.json、solution.txt、solution.bin 是原始证据。bounds.json 给出最终解释与来源，audit.json 指出全部互斥异常小时。hourly.csv 仅是未通过审计的原生向量读回。run_manifest.json 记录实际 CBC 命令、路径、SHA、参数、时限及实耗。首次后处理遇互斥失败而中止，对 1e50 的初次解析也未排除占位值；initial_manifest.json、initial_bounds.json 保留作追溯。修复后只对同一批文件做离线重读，没有重求解。

仓库根目录复跑命令为 `python run_surplus_diagnostic.py --run-id U17R01-reproduction-01`，须用新编号，复跑将产生一次新的正式求解。相关专项测试 test_surplus_diagnostic.py（3）、test_week_transfer.py（3）、test_week_joint.py（1）、test_joint_capacity_optimization.py（2）通过，共 9 项。
