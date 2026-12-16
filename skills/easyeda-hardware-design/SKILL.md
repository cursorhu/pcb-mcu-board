---
name: easyeda-hardware-design
description: 在本项目中通过 EasyEDA Pro、EasyEDA All-in-One MCP 和 free-router 设计及核对 MCU 外设测试板，持续保存可追溯的设计与制造检查经验。
---

# EasyEDA 硬件设计闭环

## 适用范围

用于本项目原理图、封装、PCB、制造文件和设计自动化。阅读 `docs/requirements.md` 与当前 `codex-context/` 记录后继续工程。

## 必须保留的信息

- 关键器件的厂家资料、完整 MPN、引脚核对与封装证据。
- 原生工程、网表、布线输入输出、检查报告的版本对应关系。
- 工具调用的结果与错误、导致工程决策变化的证据。
- 已验证结论与待验证项的独立状态。

## 工具工作流

读取 [references/tool-preflight.md](references/tool-preflight.md) 后建立独立编辑器连接。自动布线前固定板框、叠层、连接器、禁布区、关键元件与网络规则。布线后在 EasyEDA Pro 中重建铺铜并运行原生检查，再生成制造文件。

原理图改版同步至 PCB 后，重新导出原生网表并审计逐脚网络；核对 PCB 器件数、焊盘数和新增未连网络。重新读取板框及 PCB 坐标，逐个检查焊盘中心位于板框内，再运行布局分析。新连接器未完成位置、插拔空间和边缘间距核验前，不得运行自动布线或生成制造数据。`scripts/audit-board-edge-pads.py` 的报告失败时，工程保持 `REVIEW_ONLY`。

候选位置通过 `scripts/audit-board-edge-pads.py --moves <moves.json> --out <report.json>` 离线审计后，可在工程备份完成时应用摆位并执行原生 DRC。按完整图元清单修复与已有铜的冲突，再增量布线；原生 DRC通过、路由无越界告警且零未连后，更新放行证据。完整顺序与 RevB 实测边界见 [native-routing-verification.md](references/native-routing-verification.md)。

## 经验积累

MCU迁移及45°紧凑布局时，读取 [references/mcu-migration-and-rotation.md](references/mcu-migration-and-rotation.md)。

原理图替换、自动连线与 ERC 复核时，读取 [references/schematic-verification.md](references/schematic-verification.md)。

四层叠层、布局复核与布线准备时，读取 [references/pcb-stackup-layout.md](references/pcb-stackup-layout.md)。

选择官方CLI、FreeRouting扩展及布线优化参数时，读取 [references/professional-routing-quality.md](references/professional-routing-quality.md)，并执行本地 `skills/easyeda-cli/SKILL.md` 的安装发现、doctor与渐进API查询流程。

原生路由、关键铜保留、封装副本和制造导出时，读取 [references/native-routing-verification.md](references/native-routing-verification.md)。

FreeRouting CLI网类参数、固定铜seed恢复与局部事务布线时，读取 [references/professional-routing-quality.md](references/professional-routing-quality.md)，并以当前状态报告区分原生、离线候选及制造放行证据。

每个经过验证的操作经验记录触发条件、实测结果、适用范围和对应证据。项目参数保留在 `docs/design/`；跨步骤复用的操作规则纳入本技能。出现失败时保存最小复现与修复后的复测结果。

审查交接与版本冻结时，读取 [references/release-evidence.md](references/release-evidence.md)。

## 放行规则

以 `docs/reviews/release-checklist.md` 为检查入口。关键资料缺失、网表未闭合、原生 DRC 存在阻断项、制造预览未核对时，投板状态维持待完成。

