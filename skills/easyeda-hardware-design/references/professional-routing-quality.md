# 专业布线质量闭环

## 工具边界

优先保留用户指定的puppywang/easyeda-all-in-one-mcp与free-router主链。CDP离线时先记录端口和项目身份，使用MCP的`pcb_flow_analyze refresh:false`运行已有文件分析；CLI可作为路径绑定的原生桥接。写操作与离线分析分别记录实际执行工具，避免混淆连接状态。

离线分析前核对`board.json`、`tracks.json`、DSN与原生state的同版性。器件数相同仍可能残留旧铜；至少核对面、位置、逐脚网络、铜段数、过孔数和源散列。本项目`snapshot-revc-analysis.py`可从原生快照刷新分析输入。free-router的平面模型和未连计数与原生实际铺铜DRC分开验收。

官方 `easyeda/easyeda-cli-skill` 指导客户端发现、文档查询、原生API、异步一致性屏障及制造导出。CLI技能与电气布线策略分开管理；以安装客户端的帮助及API文档为准。当前工程通过路径绑定唯一活动会话，避免写入其他工程。

官方 `easyeda/eext-freerouting-intergration` 提供FreeRouting REST调用、参数面板、进度预览、SES过滤和原生DRC。其底层仍为FreeRouting，不替代项目的原生连通与铺铜验收。

## 固定铜与导入

2026-12-14实测：从完整原生铜快照创建SES后，按网络释放普通信号，再用seed脚本替换DSN的整个wiring块，可保证铜对象只出现一次。完整快照禁止再次叠加为保护seed。`guard-revc-router-input.py`核对单一wiring块及重复对象；输入应分别记录保护/可移动铜数量。板边via_keepout的宽度需扣除路由器自动施加的铜间距，否则已合格的边缘孔会产生固定冲突。新输入载入结果为0项固定冲突，2项可移动冲突。

局部拆线后，所有被拆网络必须重新入队。检查缩进及不可达的append分支；用运行日志确认让路网逐一重试。达到迭代上限仍有pendingNets时保留失败状态，禁止仅依据主网已闭合导入。路由器统计优先使用完成阶段及最终via-nudge/step-slide数据，中间pass仅用于进度。

DSN的 `protect` 为USER_FIXED并随SES返回；`fix` 为INPUT_FIXED且可从SES省略。扩展把已有铜转为 `fix` 并滤除SES的 `protect`。采用前确认导出、过滤、删除和追加导入四个步骤的对应关系。

完整替换流程使用包含关键铜的完整SES，导入前清铜；增量流程保留原铜，仅导入新增铜。两种流程各自核对关键铜覆盖和几何指纹，防止重复铜或关键铜缺失。失败时恢复备份并停止导入。

## 普通工艺与参数

2026-12-14的G431候选出现路由器零间距冲突、原生线宽审计仍失败：LIN_PULLUP/CAN_TERM在floorplan中缺省为6mil，而原生网规则要求10mil。准备DSN时使用`prepare-incremental-dsn.py --native-rules-state <当前快照>`合并每个具名网的原生最小线宽，完整保留现有更宽规则，并单独核对最终DSN类定义。新增网规则必须同时提供线宽和间距，外部`dsn_prep.py`要求这两个字段。线宽规则合并完成后仍需重新路由和检查，旧SES持续保留失败状态。

同一候选发现0.0444mm孔铜间距，未达到项目0.05mm贴片焊盘间距要求。路由器日志、独立线宽/过孔几何检查、完整连接和原生DRC共同决定导入资格；CLI退出0且已生成SES时仍需读取`jobState`，本轮终态为`TIMED_OUT`。

FreeRouting 2.6.0通过`ReflectionUtil.convertValue`将CLI的String[]按逗号分割；网类列表使用`--router.autorouter.ignore_net_classes=GND`或`--router.autorouter.priority_net_classes=NET_A,NET_B`。JSON数组字符串无法选中目标网类。源码和命令回读证据见`reports/tooling/freerouting-ReflectionUtil-v2.6.0.java`、`reports/revc-priority-serialization-check.json`。忽略GND路由后，对未连结果按网络分组，单列地网和平面验证。

恢复原生保护seed前先去除候选同网近邻重复孔，再审计加载阶段的固定铜冲突。完整单网拆除需同时处理protect/fix铜；仅删除normal铜会留下既有修复路径。候选与原生的净差分必须覆盖所有被拆改网络，单独导入新主网可能撞上尚未同步的让路铜。

局部栅格补线后用连续几何检验的45°两段捷径消除阶梯碎段，保持原端点与换层位置。对小范围过孔冲突优先比较邻近铜线局部避让和完整重布：本板SYS_ILIM修复保留217孔，完整重布试验增加3孔及约31mm铜长。线宽、外形孔、板边和两面贴片焊盘逐项审计后，再进行原生DRC。

普通机械通孔要求同时关闭 `router.autorouter.via_in_pad`、`router.autorouter.via_touching_pad`。仅设置DSN的via_keepout仍可能出现同网贴盘过孔，需对输出几何逐孔审计。禁用自动缩颈及隐式fallback，继续核对实际最窄线宽。

FreeRouting 2.6.0的优化器默认为关闭，需显式开启。`scoring.via_costs`、`optimizer.via_nudge_enabled`、`optimizer.step_slide_enabled`及独立优化阶段均有对应源码。先以短时、独立目录试验，核对日志确认阶段实际运行；时间耗尽而未进入优化时记录为未执行。

`via_keepout`参数变更先检查加载时的固定铜冲突，再决定续布。2026-12-11试验扩大SMD禁布包络后出现144项固定铜冲突，已撤回；完整候选仍有同网贴盘孔，继续用独立几何审计拦截。CLI退出码0仍可能对应jobState TIMED_OUT，连接、间距和优化阶段结果分别读取。

局部栅格布线使用方向状态和转弯成本可减少阶梯碎段；关键路径变更后重跑USB逐方向长度和原生差分规则。已有铜在原生保存后可能被修剪到焊盘边，按端点判断重复的追加导入可生成重叠线段；完整seed重建采用备份后清铜、完整重建与全宽覆盖核验。

## 质量验收

- 用 `scripts/audit-revc-routing-quality.py` 逐网列出双端绕行、过孔数量、尖角、转弯碎段及关键换层邻近地接触距离。双端直线比仅供同一布局的评审，T形分支、多点电源和障碍下界独立分析。
- 将free-router的SI输出作为筛查；最终参考铜以原生重新铺铜后的真实填充为准。DSN声明全板平面时保留空洞、避让和跨层回流待验项。
- USB长度匹配、主干耦合、正反插拓扑、P/N换层对称性、地回流和厂家90Ω几何分别验收。
- 降压热环路、去耦路径、SW铜面积、Kelvin采样和负载分支由专用守卫核验。
- 候选比较顺序：制造与电气硬约束、连接完整、关键铜保持、回流与差分质量，再比较线长、有效转角及信号过孔。地孔和去耦孔按电气作用计量。
- `routing_quality_review`逐项给出整改或接受证据，并绑定最终候选散列；人工视觉复核仍为独立必验项。

项目评审阈值集中于 `design/revc-routing-quality-policy.json`。它们属于本板整改触发条件，工厂制造能力由 `design/fabrication-rules.json`与制造方确认记录约束。
