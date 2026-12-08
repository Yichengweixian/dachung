# U15 固定配置跨日调度结果

**complete / supported，U15-v02。** 仅适用于 U10 这一周的气象换算风光与构造负荷。A/B 均为 70 MWh / 25 MW，连续 168 小时，周初与周末均为 35 MWh。A 每日归位，B 仅周末归位。

| 指标 | A | B | B−A |
|---|---:|---:|---:|
| 总成本（元） | 17750862.82 | 17607970.99 | -142891.83 |
| 弃电（MWh） | 419.710 | 230.496 | -189.213 |
| 缺供（MWh） | 1162.611 | 1159.079 | -3.532 |
| 充电（MWh） | 691.250 | 581.409 | -109.841 |
| 放电（MWh） | 623.854 | 524.722 | -99.132 |

A 七个日末均为 35 MWh。B 第 1、2、3、4、6 天末为 7 MWh，第 5 天末为 7.305263 MWh，第 7 天末恢复 35 MWh。放宽前六个日末的库存要求后，模型可以用较低库存进入次日。周内充放电总量都减少。成本减少由火电费 68736.82 元、弃电罚项 37842.70 元、缺供罚项 35321.00 元及放电运维费 991.32 元构成。按周分摊的投资与固定运维完全相同。日末轨迹描述本次最优解，未检验唯一性。

## 复核与复跑

- 方案与冻结输入见同目录 decision-rule.md、freeze.json。原型 results/prototype/U13R01-v01/ 的 CLI/UI 用 40/20 做一致性验证，没有同条件 A/B。
- results/optimization/U15-v02/ 下 summary.csv 列出所有分项，A_hourly.csv、B_hourly.csv 与 daily_ends.csv 保存逐时与日末库存。A_cbc.log、B_cbc.log 和 run_manifest.json 保存求解证据。audit.json 为从逐时 CSV 读回的算术审计。两组均 Optimal，A 满足 B 的全部约束。物理最大残差小于 9.3e-12，运行成本与 CBC 原生目标差均小于 4e-9 元。
- 图见 figures/optimization/U15-v02/soc.png。横轴为累计小时，竖线为 UTC 日界。
- 在仓库根目录运行 `python run_week_storage.py --run-id U15-reproduction-01`，每次使用未占用编号。专项 `python -m unittest discover -s tests -p test_week_storage.py`，全量 `python -m unittest discover -s tests`。
- U15-v01 在 Python 绑定参数时中止，未进入 CBC，失败清单保留。修复参数传递后 U15-v02 正式求解两次，未调参。专项 2/2、全量 166/166。全量测试在 Windows 中文环境须使用本地编码并让仓库 .venv 指向实际运行环境，初次环境不符的测试未通过，修正环境后通过。

