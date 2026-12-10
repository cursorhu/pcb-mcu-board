# EasyEDA Pro 叠层与布局核验

## 铜层数量与实体叠层分别验收

本机 0.3.99 API 的 `setTheNumberOfCopperLayers(4)` 启用铜层 15、16，实体叠层继续保持原有两层。调用后同时检查 `getAllLayers()` 和 `getStackup()`。

本机 alpha 接口 `overwritePhysicalStackingConfiguration` 与 `savePhysicalStackingConfiguration` 返回 false，查询接口返回 undefined。调用成功状态需结合返回值与工程回读判断。

实体叠层保存于 `.epcb2` 的 `LAYER_PHYS` 记录。修改流程：保存工程、关闭目标工程会话、备份源文件、只修改 PCB 区段、重开工程、调用 `getStackup()` 回读。参考 `scripts/configure-pcb-source.py` 与 `reports/pcb-stackup-confirmation.json`。

## 单位与规则

本工程坐标与铜几何 API 使用 mil；换算为 `mm = mil × 0.0254`。规则记录中的单位元数据与存储数值需通过已知尺寸交叉核对。创建网络类后查询原生类清单和有效规则；空清单须列入未完成项。

2026-12-10 已改用真实 Track 规则与 `overwriteNetRules()`，14 个网络约束回读通过。证据见 `reports/pcb-net-rules.json` 与最新 `reports/pcb-state-routed.json` 的 `rules/netRules`；`getAllNetClasses()` 的结果与真实网络绑定分别记录。具体单位转换与层序适配见 `native-routing-verification.md`。

## 电源脚拥有明确的去耦器件

`free-router` 共用电源轨最近邻分析会给出错误归属。有源振荡器 Y1 的电源脚也会被通用晶体规则识别为时钟端点。通过 `floorplan.analysis.decap_owner` 指定 `C8: U1.37` 等真实引脚；时钟单独检查 Y1.3→R3→U1.12。

布局以原生焊盘坐标核验，MCP 简化板数据的坐标有舍入。器件包围盒用于初筛；最终间距检查采用焊盘、器件本体、丝印、装配外形及原生 DRC。

## 路由器下载与关键线保护

下载 release 资产后先检查文件大小、完整解压与官方 SHA-256。超时产生的部分文件保留为失败证据，禁止安装。API 资产下载接口可绕过 GitHub 主站访问故障。

Freerouting 2.6 的差分规则只处理间距，USB 差分几何由手工路径与专项审查控制。`pcb_flow_autoroute` 默认替换现有走线；`keepExisting` 控制导入行为，导出 DSN 是否保留手工线仍需单独验证。避免在布线后调用会清除走线、过孔和铺铜的整板布局工具。

## 本工程证据

- `design/stackup.json`：JLC04161H-3313 的层厚与介电参数来源。
- `reports/pcb-stackup-confirmation.json`：实体四层回读。
- `reports/pcb-mechanical.json`：四个 NPTH 孔创建结果。
- `design/placement.json`、`reports/pcb-pad-audit.json`：布局与焊盘实测。
- `reports/placement-analysis/`：实际 free-router 预布线分析。
