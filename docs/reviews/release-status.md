# 投板状态与下一步

**2026-12-17：RevC USB 自动上电版通过工程检查，可送板厂做 CAM／DFM 预审；不满足直接下单条件。** 当前板为 58 × 46 mm、四层、98 个器件、449 个焊盘、359 个机械过孔。历史 RevA、RevB 和无此改版的 RevC 审查包均不得用于本版下单。

## 已完成

- J14/CAN DBG、J15/LIN DBG 同为 2.54 mm 三针，置于各自插座左侧、与插座平行，方焊盘起为 `TX / GND / RX`，仅 3.3 V 高阻监听。JP3 位于 J7 下方，标 `LIN MASTER`；JP2 标 `CAN TERM`。
- 删除 JP1，`USB_ACTIVE` 直连 U5.3，BOOT 移到原 JP1 区域并与 RESET 同向对齐。电脑完成 USB 配置后自动启主电源，UART 保留。只供电的 USB 适配器不能保证启动。
- 重开原生工程、重建铺铜后，ERC、DRC 和飞线均为 0，原理图与 PCB 逐脚网表一致。USB 差分、Buck 关键铜和 GPIO 铜保持不变；CAN_H、CAN_L、LIN_BUS 只走外层，Inner1 保留单一连通地平面。
- 独立铜几何、359 孔的孔距、板边、USB 回流和 Gerber／BOM／CPL 审计通过。U2 裸焊盘保持四窗，U6 保持双窗。已查看导出的 PCB 双面丝印和改动的三页原理图；不等同于独立人工签署。

## 放行前必做

- **板厂／装配厂：**确认四层实际叠层、USB 90 Ω、钻孔和阻焊、U2/U6 钢网及连接器插拔空间。USB-C 壳体丝印有板边外延，CAM 确认裁切。三针排针在 BOM 中仍是内部库料号 `C9900019266`，采购须指定实物 MPN 或明确自备手焊；JP2/JP3 默认不装短路帽。
- **USB 上电：**落实 CP2102N 的 `MaxPower = 500 mA` 编程、回读和初始上电隔离工序。首板实测电脑正反插、限流、上电时序、串口双向收发，以及 USB 复位、挂起和恢复时主电源的行为。
- **人工终审及首板：**按 [放行清单](release-checklist.md) 签署同一候选版本；按 [首板测试](bringup-test-plan.md) 复核 CAN FD/LIN 波形、保护回流和 BOOT／RESET。兼容格式验证无错误，PCB 的 20 条警告与前版相同；严格格式未达零警告。

## 交付文件

- [本版制造审查包](../../output/manufacturing-review/revc-direct-usb/MCU_RevC_58x46_Review.zip) · [双面丝印预览](../../output/manufacturing-review/revc-direct-usb/MCU_RevC_Silkscreen.png) · [验证摘要](../../reports/revc-direct-usb-validation.json)。审查包内 `REVIEW_ONLY_CAM` 仅供预审，**不是生产放行包**。
