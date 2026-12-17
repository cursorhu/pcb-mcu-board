# MCU 外设测试开发板

四层 EasyEDA Pro 开发板，用于 UART、SPI、I²C、LIN 和 CAN 外设测试，集成 USB Type-C 供电、USB 转串口和 2.54 mm 三针 SWD。

**当前为 RevC：58 × 46 mm，USB 枚举后自动上电，原生 ERC、DRC 和飞线均为零，待生产放行。** 原生工程位于 `output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`，其中 PCB 文件沿用 `RevA` 文件名，不代表设计版本。当前制造审查包为 `output/manufacturing-review/revc-direct-usb/MCU_RevC_58x46_Review.zip`。

| 内容 | 入口 |
| --- | --- |
| 各版本需求与验收条件 | [需求](docs/requirements.md) |
| 最终实现与当前设计 | [电路](docs/design/architecture.md) · [PCB](docs/design/pcb-layout.md) |
| 硬件入门与历次优化 | [从原理图到首板](docs/hardware-design-guide.md) |
| 当前问题与下一步 | [投板状态](docs/reviews/release-status.md) |
| 放行与首板测试 | [放行检查](docs/reviews/release-checklist.md) · [首板测试](docs/reviews/bringup-test-plan.md) |
| 设计依据与工程交接 | [证据索引](docs/evidence/README.md) · [工程上下文](codex-context/README.md) |
| 工具与可复用规则 | [EasyEDA 技能](skills/easyeda-hardware-design/SKILL.md) |
