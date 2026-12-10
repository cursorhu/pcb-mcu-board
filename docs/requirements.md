# 需求与验收条件

## 用户要求

- 四层MCU板，交付EasyEDA Pro工程并达到投板条件。
- STM32或NXP S32K，测试UART、SPI、I²C、LIN、CAN外设。
- USB Type-C供电和USB转串口，SWD/JTAG调试。
- 紧凑布局、充分引出MCU引脚、电源铺铜和 `Designed by cursorhu` 丝印。
- 使用EasyEDA All-in-One MCP、free-router等能力，持续积累本地docs与skills。
- 记录决策、证据、检查和待验项；人工视觉复核为投板前必验项。

## RevB验收证据

| 项目 | 当前状态 |
| --- | --- |
| 原理图 | STM32G474VET6，六页、104器件、127网络；严格ERC和逐脚网表审计通过 |
| GPIO | J11–J13共54路，含50路新增及原PC6–PC9；3.3V逻辑 |
| PCB | 100×80mm，四层，4个3.2mm NPTH与6.5mm禁布区；内层GND、外层信号电源 |
| 连通与DRC | 原始39项铜冲突已修复；最终原生DRC零违规、未连线零 |
| 电源与标识 | 双内层地，5V和3V3局部顶层铜，作者丝印字高1.0mm |
| 制造 | RevB Gerber、钻孔、BOM、CPL、iBOM；一致性以制造审计为准 |
| 人工与工厂 | 视觉、31种封装装配、90Ω叠层、CAM/DFM和工艺签署待完成 |
| 首板 | 已有测试计划，USB电流、降压有效电容/瞬态/温升及总线实测待样机执行 |

## 放行依据

检查入口 `docs/reviews/release-checklist.md`。程序结果、候选SHA-256和8项签署门禁汇总于 `reports/release-status.json`；人工表单 `docs/reviews/release-signoff.json`。当前保持 `REVIEW_ONLY`。
