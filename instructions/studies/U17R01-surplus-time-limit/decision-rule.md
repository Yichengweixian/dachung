# U17R01 单案时限诊断

仅验证 surplus_A_small。输入与配置分别取 U17-v01/surplus_input.csv 和 U16-v01/summary.csv 的 B_free 完整精度，锁定能量和功率，复用 U17 原参数与每日归位。CBC 2.10.3，PuLP 3.3.0；保持原 primal/integer tolerance 1e-9、ratio/allowable gap 0、threads 0。新增内部 300 秒与外层 330 秒，仅一次正式调用。原生终止摘要为 Optimal solution found 且审计通过才可报告最优；Stopped on time limit 不承认最优。若有可行解仍以 U17 的 1e-6 容差独立读回核验。上下界均取含投资及固定运维的周总目标，相对差距=(上界−下界)/|上界|。保留原始日志显示精度和文件。时间结果只针对本次执行，不启动其他案例。
