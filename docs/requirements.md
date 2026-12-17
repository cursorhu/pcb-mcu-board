# 版本需求与验收条件

| 版本 | 需求 |
| --- | --- |
| RevA | 制作四层外设测试板；从 STM32 或 NXP S32K 选用 MCU；支持 UART、SPI、I²C、LIN、CAN 外设测试，板载 USB Type-C 供电、USB 转串口与 SWD/JTAG；交付 EasyEDA Pro 原生工程和同版制造数据。 |
| RevB | 保留 RevA 功能，扩展至 54 路 GPIO，2.54 mm 排针全部置于板内；完成电源铺铜和 `Designed by cursorhu` 丝印。 |
| RevC | 保留五类外设接口和 54 路 GPIO，板框 58 × 46 mm。删除 JP1，电脑 USB 枚举后自动启用主电源并保留 UART；BOOT 移到原 JP1 区域，与 RESET 对齐。CAN/LIN 带键插座同向并保留针序；各自左侧平行放置 2.54 mm 三针逻辑排针，JP3 放在 LIN 插座下方。对齐 GPIO 丝印，背面使用指定图片的 cursorhu 字标。 |

## RevC 制造约束

- 常规四层 FR4、双面 SMT、普通 24/12 mil 机械通孔及 2.54 mm 通孔排针。禁用焊盘内过孔、树脂填孔/镀铜封帽、盲埋孔和微孔。
- 过孔铜盘／成品孔径为 0.6096／0.3048 mm；两面均核查，孔边至 SMD 焊盘铜边至少 0.10 mm，过孔铜边至 SMD 焊盘铜边至少 0.05 mm。机器规则见 `design/fabrication-rules.json` 和 `design/compact-requirements.json`。
- 在原生工程内联合规划摆位、关键电源回流与信号扇出。优先保护电源热环路、USB 90 Ω 主线和参考地，再优化走线长度、换层与可制造性。飞线和设计违规未清零前不输出投板包。
- 按 2026-12-16 最新要求控制成本，采用现有 D3 实现 LIN 输入基本反接保护，沿用已有 USB、CAN、LIN 静电器件和 U5/U7 支路限流。USB 使用标准 5 V 电源，LIN 使用 9–16 V 台架电源。优先完成全部器件布局和布线。
- 以 58 × 46 mm 为布局目标。只有完整布局、布线和工艺检查证明可以收紧时才缩小板框，保留接口空间、模块分区、连续参考地及电源回路。

## 交付验收

- 原生工程可重开，ERC、逐脚网表、重铺铜后零飞线与零 DRC 均通过。布线同时满足连续参考地、USB 差分和电源回路要求。
- Gerber、钻孔、BOM、CPL 与源工程一致；实际叠层、USB 90 Ω、封装装配、工艺、人工视觉和工厂 CAM/DFM 审查均签署后才可投板。首板实测单独验收。
- 沿用 EasyEDA All-in-One MCP 与 free-router；可复用方法保存在 `skills/`，设计依据与有效证据保存在 `docs/`。实现见 [电路架构](design/architecture.md) 与 [PCB 实现](design/pcb-layout.md)，当前问题见 [投板状态](reviews/release-status.md)。
