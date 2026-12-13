# 执行记录（追加式）

每完成一个研究单元（或一次独立审计/重规划）追加一条，只增不改。字段：

`日期 | 单元 | 动作 | 判定/结果 | 关键文件`

---

（尚无记录。U00 执行后写入第一条。）

2026-09-15 | U06/master | 基线检查、外部冻结、连续LP实现、主算例验收 |
blocked / invalid：32项测试通过，CBC Optimal，但11时段同时充放电；按plan组2停止后续实验 |
results/master_revalidation_v01/、results/optimization/U06-master-v01/、docs/master_instruction_validation_v01.md。
代码尚未提交，代码/参数/输入哈希和环境以manifest为准。U09/U11/U13未执行，verdict保持null。

2026-09-15 | U06R01 | 用户授权顺序执行后新增互斥修订 | supported，7场景全部Optimal，残差最大7.37365724035044e-12 | results/optimization/U06R01-v03/。v01线程停滞、v02原生文件路径失败完整保留。

2026-09-16 | U07R01 | 全因子归因与独立进程审计 | supported，17场景，反序差0，闭合残差1.4552e-11 | results/validation/U07R01-v01/。

2026-09-16 | U08 | 12场景矩阵及反序复现 | supported，三项趋势通过，反序差0 | results/penetration/U08-master-v01/；三幅图已实际打开检查。

2026-09-16 | U09R01 | 101点网格、反序、高投资成本 | supported，303次Optimal，70MWh/25MW为唯一离散最优 | results/grid_search/U09R01-v01/；三幅图已实际打开检查。

2026-09-16 | U10 | 固定历史7天、原始NASA响应、四坐标微扰、另进程转换 | supported，168h完整，CSV字节复现，微扰指标差0 | results/real_data/U10-master-v01/、data/raw/U10-master-v01/；两幅图已实际打开检查。

2026-09-16 | U11R02 | 全年365独立日+六组典型日比较 | inconclusive，425次Optimal，但最好误差6.434640个百分点超阈值 | results/annual/U11R02-v01/；两幅图已实际打开检查。

2026-09-16 | U12R01 | 三种子完整GA | inconclusive，4440次Optimal，成本误差均<0.5%但每种子1480次不满足<101加速判据 | results/ga/U12R01-v01/；收敛图已实际打开检查。

2026-09-16 | U13R01 | 原型七模块自动化验收+真实浏览器(Chrome CDP)操作+另进程独立审计 | inconclusive（工程待人工验收）：界面与U06R01/U09R01/E40_P20逐值差均<1e-6，浏览器五步通过、控制台错误0，独立审计audit_passed；browser_checks记录human_confirmation=false，不冒充人工 | results/prototype/U13R01-v01/、results/prototype/browser_check_v02/、results/prototype/browser_check_v01/（失败保留）、results/prototype/audit_v01/audit_report.json；截图已逐张打开检查。

2026-09-16 | U14 | 六份成果材料整理+数字一致性核对+口径红线自查 | 完成（材料单元不设verdict）：consistency_passed，72行出处全部回溯一致、未登记数字0、未引用行0、标签错位0，红线自查通过 | docs/stage_report.md、docs/汇报PPT大纲.md、docs/汇报稿.md、docs/paper_draft.md、docs/patent_disclosure_draft.md、docs/software_copyright_materials.md；docs/number_sources.csv、docs/number_consistency_table.md、results/materials/U14-v01/number_check.json。前两轮核对失败记录保留在findings。

2026-09-16 | U13R01 | 人工操作验收确认登记（用户文字确认“通过”），并同步U14材料中“待人工验收”的过时表述 | U13R01 verdict inconclusive→supported（按冻结判据闭环）；U14材料红线自查同步改为“人工验收已确认”并新增禁止过时表述检查，重新核对仍consistency_passed | results/prototype/human_acceptance_v01/human_acceptance.json；instructions/studies/U13R01-consistent-prototype/findings.md。当次机器记录run_manifest.json的verdict未改写。

2026-09-16 | 全项目 | 8个已完成的运行manifest只读复核（脚本scripts/audit_study_artifacts.py） | 全部passed：8个run、5217个场景（均Optimal且残差<1e-6）、10609项哈希一致、无误 | results/artifact_audit_v03.json。发现scripts/freeze_study.py在U06R01/U07R01运行后有过改动（LastWriteTime 20:38，晚于两个run），该脚本只用于生成冻结记录、不参与模型计算；U08及以后各run记录的哈希与其一致，故不影响任何数值结论，如实登记。

2026-09-17 | U00 / T1 | 非提交补证，原规则原样冻结，新增工作区快照与results归属索引 | U00-T1-v02辅助检查通过：10838个文件双遍及独立再次核对一致，47项测试OK，PowerShell/Git Bash均正常；U00正式验收仍partial/null | results/baseline/U00-T1-v02/。v01首遍后中止记录完整保留；最终台账及归属补齐后的快照另存U00-T1-v03，实际检查结果见其manifest。不提交、不推送，不改历史run或U14材料，不启动后续修订研究。

2026-09-17 | T2 / U11R03、U12R02草案 | 用户“继续”后准备方法与判据供确认 | 两单元not_started/null，未冻结、未实现、未运行；原1个百分点及0.5%质量量级保留，提议输入电量保真检查与显式小预算 | instructions/studies/U11R03-amplitude-representative-days/、U12R02-budgeted-ga/。只新增说明及台账，无提交、推送或材料数字变更；待用户确认后才执行单一研究单元。

2026-09-21 | Git发布 | 用户授权检查当前工作副本并上传GitHub master | 发布前origin/master与本地基线无分叉，47项unittest通过，无超过10 MB项目文件，未发现明显凭据；提交与推送只发布既有成果，不确认U11R03/U12R02草案，不改变历史verdict | 当前完整工作副本及本日志。

2026-09-22 | U11R03 | 用户确认继续并要求每阶段上传；冻结后完成幅值保留与真实代表日完整矩阵 | 252次Optimal，51项测试通过，另进程561项哈希及逐时复核通过；全部9组输入电量偏差超过2%，verdict=inconclusive | results/annual/U11R03-v01/、results/annual/U11R03-v01-independent-audit.json。旧基准365日只读复核通过。每阶段完成即提交推送的授权持续有效。

2026-09-23 | U12R02 | 固定89次预算GA及10种子主试验、种子42独立复现 | supported：10/10质量达标，979次Optimal，重复成本/轨迹差0，53项测试通过；逐时读回与另进程审计 | results/ga/U12R02-v02/、results/ga/U12R02-v02-independent-audit.json。v01基准路径缺main_前缀在求解前失败并保留，v02修正入口；无门槛、算子、数据调整。

2026-09-23 | U14 / T4 | 六份材料及数字出处版本化同步 | complete（材料单元，verdict null）：86行出处、最终check04 consistency_passed，56项unittest通过；新增独立输出与防覆盖测试。check01格式识别失败和check02/03中间通过记录均保留 | docs/revisions/U14-T4-v01/、results/materials/U14-T4-v01/run_manifest.json。旧研究判定、原材料、冻结规则及既有结果均不改；无新研究实验；外部换人10项数字抽查与正式排版仍待办。按用户持续授权提交并推送master。

2026-09-24 | U11R04草案 | 用户选择继续研究、不做PPT；基于U11R03结果与现有代码提出受限权重校准 | not_started/null，五份草案待方法与数值确认，无freeze、实现或新求解 | instructions/studies/U11R04-energy-calibrated-weights/。原1个百分点与2%不放宽，新权重边界为提案；旧研究判定不变，按持续授权发布草案不等于批准实验。

2026-09-24 | U11R04前置核验 | 用户明确“同意”，登记方法审批后只读核验 | blocked/null：U11R03审计因T4材料检查器源码漂移退出；两旧运行产物哈希检查893+561项通过，但本轮物理重审未完成 | results/annual/U11R04-preflight-v01/failure.json、U11R04-preflight-hash-audit-v01.json。无freeze、无实现、无新求解；依plan冻结前异常只报告，保留旧manifest及所有判据。

2026-09-24 | U11R04执行 | 用户要求继续；隔离历史源码复核通过后按原批准方案冻结、实现、测试、运行 | blocked/invalid：专项6项与全量62项测试通过；正式101次LP（1次Infeasible）+36次Optimal调度后立即停止，耗时28.920328秒；另进程313项哈希与部分物理/成本审计通过但研究无效 | results/annual/U11R04-isolated-preflight-v01/（审计入口遗漏失败）、v02/（通过）、U11R04-v01/、U11R04-v01-partial-audit.json。首次隔离入口遗漏修复仅影响审计准备；正式求解失败后没有重试或改容差。全部失败保留，无PPT，按持续授权提交推送。

2026-09-24 | U11R04只读诊断与U11R05草案 | 重放21阶段、Decimal核对内存与MPS模型，不调用优化器 | LP全部逐字节一致，简单边界无冲突，上一解非严格可行，根因未确定；诊断3项测试通过，U11R04 invalid不变 | results/annual/U11R04-diagnosis-v01/（RHS解析器错误保留）、v02/（完成）；scripts/diagnose_u11r04_serialization.py。U11R05五份草案待确认，拟仅关闭presolve单实例最多2次诊断，未冻结未运行。

2026-09-24 | U11R05执行 | 用户同意后冻结，仅关闭presolve执行单模型诊断 | complete/supported：2次独立Optimal、变量/目标重复差0，最大归一化残差5.89640994078061e-10，耗时0.1669681000057608秒；专项5项及全量70项测试通过，独立审计42项哈希通过 | results/annual/U11R05-v01/、U11R05-v01-independent-audit.json。没有失败重试；仅支持单模型配置可解性，不改U11R04 invalid、不补跑完整矩阵、不做PPT。按持续授权提交上传。

2026-09-26 | U11R06执行 | 新单元冻结后，仅对权重LP设置CBC presolve off，尝试原完整矩阵 | blocked/invalid：第44次LP（N24/seed42主lex_014）Infeasible立即停止；43次LP、12次调度Optimal，73项测试通过；只读部分审计150项哈希及完成组重建通过 | results/annual/U11R06-v01/、U11R06-v01-partial-audit.json。未重试或修改冻结参数；U11R04/U11R05结论保持。按持续授权提交推送，无PPT。

2026-09-26 | U11R07只读诊断 | 冻结后核对U11R06失败LP固定带、序列化与旧解残差，不调用求解器 | complete/inconclusive：16阶段LP逐字节一致；旧解新固定带最大违约约3.0e-9，简单区间无矛盾，数学/数值根因未证实；独立审计26项冻结哈希、120项原产物哈希和16份LP通过，75项测试通过 | results/annual/U11R07-v01/、U11R07-v01-independent-audit.json。首次预检残留48日循环导致读取报错，尚未重放或求解，修正后完成；历史invalid不改，无PPT，按持续授权提交推送。

2026-10-02 | U11R08B执行 | 新单元冻结1e-6固定带，保留原双门槛与其余方法，执行完整矩阵 | complete/supported：540次权重LP+252次调度全Optimal，共同N=48，重复权重与旧控制差0；78项测试通过，独立审计5432项哈希、原生解/MPS及252个日解通过 | results/annual/U11R08B-v01/、U11R08B-v01-independent-audit.json。审计v01因Python/PuLP求和8.88e-16差造成固定带精确比较错误，原版本保留、v02核对实际目标带并独立重算后通过；没有求解重试、改判据或改旧失败。限当前年度双门槛，成本/缺供精度与跨年等未验证，无PPT；按持续授权提交推送。

2026-10-02 | U11R10容量迁移 | 冻结原N48日/权重与现有E0_P0、E80_P20后独立求全年基准及代表日 | complete/supported：1020次全Optimal、六组双门槛通过、最大E0.950136672210018、重复差0；117项测试与2180项哈希及另进程小时物理/成本审计通过 | results/annual/U11R10-v01/、U11R10-v01-independent-audit.json、U11R10-validation-v01.json。没有重校准/重聚类，零权重LP；成本/缺供仍仅诊断，不保证成本精度/任意容量/跨年。旧判定与冻结findings保持，无PPT；按持续授权提交推送。

2026-10-03 | U11R11误差归因 | 冻结3103项旧证据后只读分解三容量/三种子成本与缺供，0正式求解 | complete/supported仅指seed7缺供罚项主导的探索性假设：1527源日重建、124项测试、3216项哈希与独立会计审计通过；全部九组校准均减少成本/缺供误差，同源日指标差0，但替代偏差未消除 | results/annual/U11R11-v01/、U11R11-v01-independent-audit.json、U11R11-validation-v01.json。冻结前Windows参数过长失败记录保留，以短入口复用原freezer解决，未改范围/判据；旧研究保持，无PPT，按持续授权提交推送。

2026-10-03 | U11R12纯输入代理选日 | 3216项旧依赖冻结后，在原N48簇内按超过火电上限净负荷日累计量选实际日，沿用原校准流程拟合新权重 | complete/refuted：300LP+147调度全Optimal，E/D三组通过，42/2026成本/缺供误差增加、7减少；132项测试与6326项哈希/独立排序、MPS原生解和512日物理/成本审计通过，重复与同源成本差0 | results/annual/U11R12-v01/、U11R12-v01-independent-audit.json、U11R12-validation-v01.json、v02.json。没有正式求解失败/重试/调参，零求解会计分解登记为下一阶段；只读统计UTF-8遗漏报错保留说明，未改正式结果。旧研究保持，无PPT，按持续授权提交推送。

2026-10-04 | U11R13新旧日/权重会计分解 | 冻结6239项依赖后重建653个保存源日，旧/新日与两权重完整2×2、计数替代/校准调整及双顺序交互/平均分摊 | complete/supported仅指回顾性H：新日三种子成本/缺供校准后绝对误差六项增加；140项测试、6358项哈希和独立标准库重建通过，正式0求解，同源成本差0 | results/annual/U11R13-v01/、U11R13-v01-independent-audit.json、U11R13-validation-v01.json。计数权重42/7未通过D，交换权重六组均未通过E/D；下一方向另冻结纯输入缺供代理/时序权重保真研究。无新方法部署或唯一因果证明，旧R12 refuted保持，旧数据/科学源码/结果不改，无PPT，按持续授权提交推送。

2026-10-04 | U11R14四通道输入可行性 | 固定新N48日/原簇三seed，将超过120 MW净负荷日累计量纳入输入minimax；先冻结后实现，仅3主HiGHS+3交叉CBC | complete/supported仅指输入四通道2%门槛可达：6 LP全Optimal、0新调度；9专项/149全量测试、6434哈希与509日独立重建通过，精确上下界间距最大约2.282e-15 | results/annual/U11R14-v01/、U11R14-v01-independent-audit.json、U11R14-validation-v01.json。正式计算前审计测试默认GBK读UTF-8冻结文件报错，显式编码修正后通过；没有正式求解失败/重试。非唯一权重使两个求解器诊断不同，seed7/2026 E均超标，未部署/择优/宣布经济精度；下一方向另冻结稳定次级规则与调度验证，旧研究保持，无PPT，按持续授权提交推送。

2026-10-05 | U11R15稳定次级规则 | 冻结6339项依赖后，对四通道minimax加"min Σ|w−c|/c（L1）→按date_UTC打钉"的确定性层级，并以L∞为预声明对照；3 seed × 2规则 × 2求解器，459次LP、0调度 | complete/refuted：三seed首级均reachable（精确上界≤2.28e-15），两求解器50级目标差≤3.98e-10、最终权重差≤2.59e-9天、另进程重解差0，规则给出唯一可复现权重；但seed42的E=1.008726个百分点超1.0门槛，H1=refuted；H2亦refuted（42成本、7缺供、2026两项均劣于计数基线）。结构上L1稀疏并触界（移动11—15天，seed42有5天压到0.5c），L∞移动全部48天且E=0.557/0.623/0.357全通过，但按冻结判据只作对照、不换主规则 | results/annual/U11R15-v03/、U11R15-v03-independent-audit-v02.json（passed，6613哈希/509源日/0求解调用）；15专项与164全量测试通过。v01前置计数校验误用effective_days（0 LP）、v02因运行中编辑审计脚本触发源码漂移闸门（459 LP完成），均blocked/invalid保留；审计v01脚本Decimal+str错误报告保留，v02审计通过。旧判定与冻结文件不变，无PPT，按持续授权提交推送。

2026-12-08 | U15 固定储能跨日对照 | complete/supported | U15-v02 两次 Optimal；B−A 成本 -142891.83 元，弃电 -189.213 MWh，缺供 -3.532 MWh。v01 参数绑定失败，0 次求解。详见 instructions/studies/U15-week-storage/findings.md。

2026-12-08 | U16-v01 周内联合选型 | complete/supported | 4 次 Optimal，锁定重现 U15。允许跨日后，自由配置由 907.874 MWh / 53.480 MW 变为 490.382 MWh / 48.940 MW，成本降低 749127.34 元，弃电、缺供均保持零。3 项专项、169 项全量测试通过。见 instructions/studies/U16-week-joint/findings.md。

2026-12-08 | U17-v01 跨周配置迁移 | blocked/invalid | 352 候选、3 窗口冻结；富余周大配置 A/B 两组 Optimal 且零缺供，小配置 A 在 60 秒未证明 Optimal 即停。3 次固定调用、0 次自由、15 案未运行；无三周选型结论。专项 3/3、全量 172/172。见 instructions/studies/U17-week-transfer/findings.md。

2026-12-08 | U17R01-v01 单案 300 秒诊断 | complete/inconclusive | surplus_A_small 未证明 Optimal；CBC 搜索 300.50 秒，上界约 5608685.7 元、下界 5608283.593 元。保存向量互斥失败，未取得可审计的整数调度。仅一次正式调用，详见 instructions/studies/U17R01-surplus-time-limit/findings.md。

2026-12-11 | U17R02-v01 | complete/supported | surplus_A_small 原 MPS 经 HiGHS 一次求解 Optimal，周成本 5608685.72 元，弃电 2781.933780 MWh，缺供 0；168 小时整数调度通过独立审计。详见 instructions/studies/U17R02-surplus-highs/findings.md。

2026-12-11 | U17R03-v02 | complete/supported | 小配置 B 三周各一次 Optimal 且通过审计。富余周和低风低光周零缺供，高峰周最优调度缺供 161.7969 MWh、8 小时、峰值 48 MW。富余周 B 比 A 节省 385795.46 元。详见 instructions/studies/U17R03-small-b/findings.md。

2026-12-11 | U17R04-v01 高峰周保供 | complete/supported | 最小缺供 161.7969 MWh，与原调度相同。固定原容量零缺供 Infeasible；零缺供联合选型 914.689211 MWh / 60.12 MW，周成本 6600123.59 元。详见 instructions/studies/U17R04-peak-security/findings.md。

2026-12-13 | U17R05-v01 | blocked/invalid | 复核 6 组、新增固定 6 组 Optimal。第 7 次正式调用富余周自由 A 达时限，候选可行未证最优，5 案未运行。见 instructions/studies/U17R05-matrix/findings.md。

2026-12-13 | U17R06-v01 | complete/supported | 12 组固定复核、6 组自由均通过 0.02% 判据，其中 3 个自由方案零间隙。三个自由 B 成本区间均低于 A，仅连续低风低光周重现 U16 容量降幅模式。专项 16/16，全量 182/182。见 instructions/studies/U17R06-gap/findings.md。
