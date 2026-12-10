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

## 经验积累

原理图替换、自动连线与 ERC 复核时，读取 [references/schematic-verification.md](references/schematic-verification.md)。

四层叠层、布局复核与布线准备时，读取 [references/pcb-stackup-layout.md](references/pcb-stackup-layout.md)。

原生路由、关键铜保留、封装副本和制造导出时，读取 [references/native-routing-verification.md](references/native-routing-verification.md)。

每个经过验证的操作经验记录触发条件、实测结果、适用范围和对应证据。项目参数保留在 `docs/design/`；跨步骤复用的操作规则纳入本技能。出现失败时保存最小复现与修复后的复测结果。

审查交接与版本冻结时，读取 [references/release-evidence.md](references/release-evidence.md)。

## 放行规则

以 `docs/reviews/release-checklist.md` 为检查入口。关键资料缺失、网表未闭合、原生 DRC 存在阻断项、制造预览未核对时，投板状态维持待完成。

