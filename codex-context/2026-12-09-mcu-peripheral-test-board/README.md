# MCU 外设测试开发板交接

- **工程入口：** `output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`；设计模型见 `design/board-design.json`。仅从当前原生工程续作，不从历史候选或 RevB 制造包续作。
- **版本要求与实现：** [RevA / RevB / RevC 需求](../../docs/requirements.md) · [电路架构](../../docs/design/architecture.md) · [PCB 实现](../../docs/design/pcb-layout.md)。
- **当前状态、问题与下一步：** [投板状态](../../docs/reviews/release-status.md) 为唯一维护入口。RevC 最终布局原生重开后 0 飞线、0 DRC、0 ERC；当前包在 `output/manufacturing-review/revc-final/`。BOOT/RESET 在 USB-C 上下、SWD 在正面；J13 并到 J11/J12；J14/J15 同轴对称。旧包不作为当前制造输入。
- **布线约束：** Bottom 优先低速，Inner1 只留连续地铜，Inner2 电源优先。保持 58 × 46 mm、54 路 GPIO 及 USB／Buck 关键铜。`scripts/verify-revc-headers.py --balanced` 核对重排、既有 GPIO 及回流；`scripts/verify-revc-probes.py` 核对原收发主路与探针；`scripts/verify-revc-handoff.py` 生成同版交付包并核对脚位及制造数据。
- **学习文档：** [从原理图到首板](../../docs/hardware-design-guide.md) 维护已落地优化及关键设计逻辑。
- **验收与交付：** [放行清单](../../docs/reviews/release-checklist.md) · [人工签署](../../docs/reviews/human-review-handoff.md) · [首板测试](../../docs/reviews/bringup-test-plan.md)。
- **工具规则：** `scripts/eda-cli.sh` 优先使用本机嘉立创 EDA 专业版 CLI。确认 `doctor` 连接和版本匹配后，使用路径绑定会话保存、重开、铺铜并核验 DRC；离线路由通过不能替代原生验收。详见 [EasyEDA 技能](../../skills/easyeda-hardware-design/SKILL.md)。

## 布局冻结记录

2026-12-16 明确优先功能分组对齐、局部对称和同向，允许短引线调整，不接受大绕行。对照 ST UM2514、UM2505 和 AN5093 后，使用 `design/revc-module-alignment.json` 及局部补线规划器，只连接移动焊盘的原近端锚点。保持过孔集合不变；同网贴片焊盘靠近机械过孔的候选仍由独立制造审计拒绝。正反面丝印经同会话视觉探针和成品 CAM 图像核对；不代替人工或厂商放行。原生快照复验和导出由 `scripts/package-revc-aligned-review.sh` 串联，最终证据为审查包内报告和散列。降本选型在该布局基线提交后独立处理。
