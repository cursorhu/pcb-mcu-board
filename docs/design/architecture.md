# 外设测试板架构

## 已确定的实现

| 功能 | 实现 |
| --- | --- |
| MCU | STM32G474VET6，LQFP100，3.3V，外部 8MHz 有源时钟 |
| 调试 | Cortex 10-pin 1.27mm，SWD、四线 JTAG、NRST，J2 引出 PB4/nTRST 与 GND |
| 控制台 | CP2102N-A02-GQFN28，USART1 PA9/PA10 |
| UART | USART2 PD5/PD6，PD4 RTS、PD3 CTS |
| SPI | SPI1 PA4/PA5/PA6/PA7，附加片选由 GPIO 提供 |
| I²C | I2C1 PB6/PB7，3.3V，上拉 2.2kΩ |
| CAN | FDCAN1 PD0/PD1 AF9，TCAN1042HGVDR，5V 总线侧、3.3V VIO |
| LIN | USART3 PD8/PD9 AF7，TLIN1029ADRQ1，独立 12V 总线输入 |
| DUT 电源 | USB 派生 5V，独立限流开关，默认关闭 |
| PCB | 100×80mm，四层；L1 器件、信号与电源，L2/L3 连续地，L4 信号与电源 |

## USB 启动与挂起

Type-C CC1、CC2 各配置 5.1kΩ Rd。CP2102N 直接由 USB VBUS 供电，其 SUSPENDb 控制主电源限流开关。主电源包含 MCU 降压器和 CAN 5V 供电。SUSPENDb 使用 10kΩ 下拉，复位及挂起时关闭主电源。

CP2102N 的出厂 Max Power 描述符为 100mA；装配后配置为 500mA，保留回读结果。该配置列入制造及首次上电验收。USB UART 双向信号通过带 Ioff 的缓冲器进入 MCU 电源域。

## 接口电气范围

UART、SPI、I²C 和 GPIO 使用 3.3V。LIN 端口为 LIN 信号、12V 总线电源和地。外部 LIN 输入与 USB 逻辑供电分离，回流共地。CAN、LIN 均配置接口 TVS，LIN 主节点上拉采用二极管与 1kΩ 串联支路，并通过跳帽启用。CAN 120Ω 终端通过跳帽启用。

## 启动默认状态

- MCU BOOT0 下拉，复位引脚上拉并配置复位按键。
- CAN STB 上拉，MCU 完成初始化后使能收发。
- LIN EN 下拉，TXD 上拉，启动保持隐性状态。
- DUT 电源 EN 下拉，软件显式使能。
- 调试占用 PA13、PA14、PA15、PB3、PB4，外设分配保留这些引脚。

## 当前验证边界

电路捕获、USB 电流预算、引脚复用、原生 ERC、封装焊盘、PCB DRC、制造输出和样机测试逐项形成检查报告。制造放行状态由 `docs/reviews/release-checklist.md` 管理。
