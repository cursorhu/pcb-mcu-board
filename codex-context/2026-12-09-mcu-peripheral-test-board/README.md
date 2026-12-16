# MCU 外设测试开发板交接

- **工程入口：** `output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`；设计模型见 `design/board-design.json`。仅从当前原生工程续作，不从历史候选或 RevB 制造包续作。
- **版本要求与实现：** [RevA / RevB / RevC 需求](../../docs/requirements.md) · [电路架构](../../docs/design/architecture.md) · [PCB 实现](../../docs/design/pcb-layout.md)。
- **当前状态、问题与下一步：** [投板状态](../../docs/reviews/release-status.md) 为唯一维护入口。RevC 原理图局部直连重绘，原生 0 飞线、0 DRC、0 ERC；J5 已与 LIN 插座统一为 2.50 mm XH 系列，C3 去耦改为顶层直连。新版制造审查文件在 `output/manufacturing-review/revc-xh/`；历史包不作为当前制造输入。C5 回路、R31/R32 近源摆放仍待优化；板厂叠层、USB 90 Ω、CAM/DFM 与实板测试未关闭。
- **学习文档：** [从原理图到首板](../../docs/hardware-design-guide.md) 维护已落地优化及关键设计逻辑。
- **验收与交付：** [放行清单](../../docs/reviews/release-checklist.md) · [人工签署](../../docs/reviews/human-review-handoff.md) · [首板测试](../../docs/reviews/bringup-test-plan.md)。
- **工具规则：** `scripts/eda-cli.sh` 优先使用本机嘉立创 EDA 专业版 CLI。确认 `doctor` 连接和版本匹配后，使用路径绑定会话保存、重开、铺铜并核验 DRC；离线路由通过不能替代原生验收。详见 [EasyEDA 技能](../../skills/easyeda-hardware-design/SKILL.md)。
