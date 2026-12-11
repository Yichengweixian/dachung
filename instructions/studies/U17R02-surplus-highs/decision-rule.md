# U17R02 单案交叉求解

直接读取 U17R01-v01 的 model.mps 与 columns.json。运行前匹配原清单 SHA-256、列顺序、变量集合、二元变量、最小化方向、目标偏移与周分摊固定费用。锁定原案例 surplus_A_small。HiGHS 1.12.0 原生接口，300 秒内部、330 秒外部，mip_abs_gap=mip_rel_gap=0，mip_feasibility_tolerance=primal_feasibility_tolerance=1e-9，单线程。仅一次正式求解。独立整数性与物理/成本审计沿用 1e-6 门槛。仅原生 Optimal 且审计通过记为最优；其他通过审计的整数候选标为可行，最优性未证实。归档完整精度列值、日志和原生上下界。
