# MCU 外设测试开发板

## 交付目标

四层 MCU 开发板，EasyEDA Pro 原生工程，覆盖 UART、SPI、I²C、LIN、CAN 外设测试，集成 USB Type-C 供电、USB 转串口和 SWD/JTAG 调试接口。

## 当前进度

工程阶段：五页原理图、102 个器件；逐脚网表审计与严格 ERC 通过。100×80mm 四层 PCB 已完成布线与双内层 GND 铺铜，原生 DRC 与未连线清零。Gerber、钻孔、BOM、CPL 和 iBOM 已导出为审查版。投板放行：待完成。

原生工程：`output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`。
电气计算：`python3 scripts/check-electrical-limits.py`；网表检查：`python3 scripts/audit-netlist.py`。
PCB 检查：`python3 scripts/audit-pcb.py`；制造数据检查：`python3 scripts/audit-manufacturing.py`。

完整刷新原生检查与审查导出：`bash scripts/refresh-review.sh`；复跑已存原生结果的离线审计：`bash scripts/check-review.sh`。
投板门禁：`python3 scripts/audit-release.py --require-release`；当前返回未放行。工程和制造文件散列见 `output/review/candidate-manifest.json`。

审查文件：`output/manufacturing-review/`。剩余放行项见 `docs/reviews/release-status.md`；人工视觉复核为必验项。
人工交接与签署：`docs/reviews/human-review-handoff.md`、`docs/reviews/release-signoff.json`。

| 内容 | 入口 |
| --- | --- |
| 用户要求与验收条件 | [docs/requirements.md](docs/requirements.md) |
| 设计依据与证据 | [docs/evidence/README.md](docs/evidence/README.md) |
| 工程决策 | [docs/design/decisions.md](docs/design/decisions.md) |
| 放行检查 | [docs/reviews/release-checklist.md](docs/reviews/release-checklist.md) |
| 本地设计技能 | [skills/easyeda-hardware-design/SKILL.md](skills/easyeda-hardware-design/SKILL.md) |
| 会话交接记录 | [codex-context/README.md](codex-context/README.md) |

