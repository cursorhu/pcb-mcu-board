# 电路实现

| 版本 | 最终或当前实现 |
| --- | --- |
| RevA | STM32G474VET6（LQFP100），五页原理图、102 个器件；实现 USB 供电及控制台、SWD/JTAG 和五类外设测试接口。 |
| RevB | 沿用 STM32G474VET6，六页原理图、104 个器件、127 个网络；J11–J13 引出 54 路 GPIO。 |
| RevC | STM32G431VBT6（LQFP100，C529359），六页原理图、98 个器件；保留 54 路独立 GPIO。I²C 从 RevA/RevB 的 I2C1（PB6/PB7）迁移至 I2C3（PC8/PC9，AF8），PB6/PB7 改为 GPIO。 |

## 接口与供电

| 功能 | 实现 |
| --- | --- |
| MCU 与调试 | 3.3 V，8 MHz 外部有源时钟；J1 为左下正面 2.54 mm 直插三针，方焊盘起为 SWDIO（双向）、GND、SWCLK（探头至 MCU）。J1 不输出供电或 VTref，不引出 NRST、SWO 或完整 JTAG。板独立上电后才接入 3.3 V 探头，先共地，不允许 5 V 或向掉电板驱动。BOOT0 默认下拉、NRST 上拉；保留 BOOT 和 RESET。 |
| 控制台／UART | RevC 采用 3 × 3 mm `CP2102N-A02-GQFN20`（C1550542），经带 Ioff 的缓冲器连接 USART1（PA9/PA10）；外设 USART2 使用 PD5/PD6，PD4 为 RTS、PD3 为 CTS。 |
| SPI／I²C | SPI1 使用 PA4–PA7，GPIO 提供附加片选；I²C 使用 3.3 V、2.2 kΩ 上拉，引脚依版本区分。 |
| CAN | FDCAN1（PD0/PD1，AF9）、TCAN1042HGVDRQ1（C132550），5 V 总线侧／3.3 V VIO；TVS、JP2 `CAN TERM` 在总线末端才闭合以接入 120 Ω 终端，STB 默认上拉。RevC 的 J5 为带键 2.50 mm XH-3A（C2908601），1/2/3 脚分别是 CAN_H、CAN_L、GND。 |
| LIN | USART3（PD8/PD9，AF7）、TLIN1029ADRQ1；独立 9–16 V 输入，与逻辑共地；TVS、JP3 `LIN MASTER` 仅在主节点闭合以接入二极管和 1 kΩ 串联上拉。EN 默认下拉、TXD 上拉。RevC 的 J7 为同系列 2.50 mm XH-4A（C2904944），1/2/3/4 脚分别是 LIN_BUS、GND、LIN_VSUP、LIN_12V_IN。 |
| 总线逻辑观测 | 顶面 J14（CAN）、J15（LIN）使用与 GPIO 同节距的 2.54 mm 三针排针。从方焊盘起：1 = MCU TX，2 = GND，3 = MCU RX。只在上电后高阻监听 3.3 V 逻辑，不给板供电或注入信号；不接 CANH/CANL 与 LIN 12 V。 |
| USB 与电源 | Type-C CC1/CC2 各 5.1 kΩ Rd；CP2102N 由 VBUS 直接供电。删除 JP1，`SUSPENDb / USB_ACTIVE` 直连主限流开关 U5.3/EN，保留两只 10 kΩ 下拉。完成 USB 配置后自动给 MCU 和 CAN 供电；主机挂起预计断开主电源。DUT 5 V 支路独立限流、默认关闭，设计负载 100 mA。 |

CP2102N 出厂 MaxPower 为 100 mA。无 JP1 隔离，生产时应在主电源支路尚未装配或以工装隔离时，将其编程并回读为 500 mA，再按 [首板测试](../reviews/bringup-test-plan.md) 验证 USB 供电与 UART 收发。只供电、不完成枚举的 USB 适配器不能保证启动主电源。电气计算见 [电气范围](electrical-limits.md)，数据手册见 [证据索引](../evidence/README.md)。

RevC 的 QFN20 版 U2.11 保留 `SUSPENDb / USB_ACTIVE`，U2.17/18 分别接 `CP_RX / CP_TX`，U2.3/12/21 接地。2026-12-17 嘉立创 [QFN20](https://jlcpcb.com/partdetail/C1550542) 与 [原 QFN28](https://jlcpcb.com/partdetail/C1550553) 同档物料价，按 1／10 件分别每板节约 $0.2406／$0.2358（约为 U2 料价的 15%，未计装配费）。
