# MCU 外设测试开发板交接

## 首板基线

- **编辑源：** `output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`。当前为 RevC USB 自动上电版、58 × 46 mm 四层；PCB 文件名含 `RevA` 仅为历史命名。勿从旧制造包续作。
- **本次冻结：** J14/J15 为同节距 2.54 mm 三针，位于相应插座左侧；JP3 在 LIN 插座下方；BOOT 与 RESET 对齐。删除 JP1，`USB_ACTIVE` 直连 U5.3，保留 R14/R16 下拉及 UART。完成 USB 枚举才可自动启主电源，纯供电 USB 不保证启动。
- **同版证据：** [制造审查包](../../output/manufacturing-review/revc-direct-usb/MCU_RevC_58x46_Review.zip) · [验证摘要](../../reports/revc-direct-usb-validation.json)。重开、重铺铜后 ERC／DRC／飞线为零，逐脚网表、孔距及 Gerber／BOM／CPL 检查通过；该包只供 CAM／DFM 预审及询价。
- **放行仍待：** 同版 CAM／DFM、实际四层叠层与 USB 90 Ω、钢网与三针排针实物 MPN；明确 CP2102N 主电源隔离编程／回读 `MaxPower = 500 mA` 的工序。独立人工签署和首板实测尚未完成。见 [投板状态](../../docs/reviews/release-status.md) 和 [首板测试](../../docs/reviews/bringup-test-plan.md)。

## 续作入口

- [电路架构](../../docs/design/architecture.md) · [PCB 设计](../../docs/design/pcb-layout.md) · [原生编辑与验收流程](../../skills/easyeda-hardware-design/SKILL.md)。
- [工程变更记录](../../CHANGELOG.md) 和该交接文件的 Git 历史保留替料、布线和原生复验过程；旧快照仅供回查。
