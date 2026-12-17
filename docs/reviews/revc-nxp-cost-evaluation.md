# RevC NXP CAN／LIN 降本评估

**2026-12-17｜58 × 46 mm MCU 外设台架板｜选型评估，U8/U9 保持现状**

优先评估 `TJA1044GT/3Z`（CAN FD）和 `TJA1029T/20/1J`（LIN）。两者位于物理层，分别沿用 MCU 的 FDCAN1 和 USART3。以 100 板、每板各用一颗估算，两颗合计省 **$1.1953/板（约 $119.53/批）**。这个价格差来自同日商城阶梯报价；CAN 直流总线故障边界和 LIN 电源保证范围均收窄，只适合按新边界立项的台架 SKU。保持原边界的版本继续使用 TI 原件。[L1] [S1] [S2] [S3] [S4] [S9] [S10] [S11] [S12]

## 系统架构

下图列出 RevC 的现有数据与供电路径。实线表示当前板上连接；`TX/RX` 标识双向通信。[L1] [L2]

```mermaid
graph LR
    MCU["STM32G431"] -->|"FDCAN1 TX/RX、STB"| CAN["U8 CAN 收发器"]
    MCU -->|"USART3 TX/RX、EN"| LIN["U9 LIN 收发器"]
    SYS["5 V SYS、3.3 V VIO"] --> CAN
    JACK["J7.4：9–16 V"] --> PROTECT["D3 反接保护、D4 TVS"] --> LIN
    CAN -->|"CANH/L、JP2 终端"| J5["J5：CAN 总线"]
    LIN -->|"LIN、JP3 主节点上拉"| J7["J7：LIN 总线"]
```

总线控制由 MCU 执行；收发器转换电平、控制待机／睡眠并报告唤醒。J7.4 是台架电源输入，J7.3 是保护后测量／输出节点；R39 把 U9 开漏 RXD 上拉到 3.3 V。[L1] [L2]

## 竞争与搭配

下图比较同一位置可选的收发器。实线表示当前搭配；虚线表示满足标明边界并完成板级验证后可试装的替代搭配。[L1] [S1] [S2] [S3] [S4]

```mermaid
graph LR
    CAN["U8：5 V / 3.3 V"] --> TIC["TI：TCAN1042HGV-Q1"]
    CAN -.->|"接受 ±42 V 直流极限"| NXPC["NXP：TJA1044GT/3Z"]
    LIN["U9：防反接后供电"] --> TIL["TI：TLIN1029A-Q1"]
    LIN -.->|"VBAT 保证 5–18 V"| NXPL["NXP：TJA1029T/20/1J"]
```

同层方案在现有板位竞争；是否留用外围由逐脚网表、封装尺寸和电气验证共同决定。

## 关键词与兼容性

| 项目 | NXP 候选与现板验证边界 |
| --- | --- |
| CAN FD 快速数据相位 | `TJA1044GT/3Z` 为 SO8、支持 5 Mbps，5 脚 `VIO` 对接 3.3 V，3 脚 `VCC` 对接 5 V，8 脚 `STB` 高有效；其余 TXD、RXD、GND、CANL/H 与现网表对应。试装需核对实际焊盘、公差和贴片方向。[L1] [S1] [S3] |
| CAN 总线故障边界 | `TJA1044GT/3Z` 的 CANH/L 直流绝对限制为 ±42 V；现 `TCAN1042HGVDRQ1` 的 H 档是 ±70 V。脉冲额定值单独评估；板上既有 TVS 的钳位、容差和持续故障功耗需重核。[S1] [S3] |
| LIN 睡眠、唤醒和开漏 | `TJA1029T/20/1J` 为 SO8、最高 20 kBd。2 脚 `SLP_N` 高电平进入正常模式，低电平请求睡眠，可沿用 `LIN_EN`；1 脚开漏 `RXD` 用原 R39 上拉，3/8 脚保持 NC。总线唤醒后的 RXD 时序须按 NXP 状态机验证。[L1] [S2] [S4] |
| LIN 供电保证范围 | NXP `VBAT` 规格保证 5–18 V；+42 V 属于绝对最大额定。TI `VSUP` 保证 4–36 V。9–16 V 标称输入与 NXP 方案匹配的判断以 D3 后实测供电和 D4 钳位／瞬态验证为条件。[L2] [S2] [S4] |

其他 NXP 料号：`TJA1051T/3` 的 CANH/L 直流限制为 ±58 V，8 脚是 Silent 模式控制；`TJA1442AT` 和 `TJA1462A` 提供不同功能组合，但直流范围为 −36 至 +40 V，仍跨不过现版 ±70 V 的门槛。`TJA1124` 为四通道 LIN、`VBAT` 5–28 V，适用于多通道重构，现板单通道 SO8 位置保留 `TJA1029T` 为成本候选。[S5] [S6] [S7] [S8]

## 同档报价

嘉立创商城 2026-12-17 商品页阶梯价，单位 USD/颗；每板各一颗。仅比较器件价格，装配费、损耗、税运、TVS 变化、验证工时及可下单库存另核。[S9] [S10] [S11] [S12]

| 位置／物料 | 1 件 | 10 件 | 100 件 |
| --- | ---: | ---: | ---: |
| U8 TI `TCAN1042HGVDRQ1 / C132550` [S9] | 1.8003 | 1.5223 | 1.1693 |
| U8 NXP `TJA1044GT/3Z / C961486` [S10] | 0.5075 | 0.3985 | 0.2928 |
| U8 单板差额 | 1.2928 | 1.1238 | 0.8765 |
| U9 TI `TLIN1029ADRQ1 / C3235076` [S11] | 0.8978 | 0.7660 | 0.5969 |
| U9 NXP `TJA1029T/20/1J / C194435` [S12] | 0.4912 | 0.3855 | 0.2781 |
| U9 单板差额 | 0.4066 | 0.3805 | 0.3188 |
| **单板合计差额** | **1.6994** | **1.5043** | **1.1953** |

批次节约额按 `(TI 两颗单价之和 − NXP 两颗单价之和) × 板数` 估算。100 板中 CAN 贡献 $87.65，LIN 贡献 $31.88，可优先验证 CAN。上述单日快照只支持同批量比价；供应连续性与长期价格需采购复核。[S9] [S10] [S11] [S12]

## 试装与验收

| 功能 | 测试输入与观测 | 接受条件 |
| --- | --- | --- |
| CAN 收发和恢复 | 验证 5 V 与 3.3 V 的上／下电顺序、`STB` 默认高、总线唤醒、正常收发、计划最高 CAN FD 速率；按重新定义的限流故障工况测试 CANH/L 短接和释放后复通。 | 无掉电反灌、误启动或持续占线；量得的端口故障范围及 TVS 应力符合新 SKU 边界。[L1] [S1] |
| LIN 供电和唤醒 | J7.4 扫描 9–16 V、测 D3 后 `LIN_VSUP` 与 D4 瞬态；验证反接、欠压后恢复、`SLP_N` 时序、总线唤醒、RXD 上升沿、TXD 持续低电平保护和释放后复通。 | U9 引脚供电和钳位具有裕量；JP3 主／从两种配置在目标速率通过一致性检查。[L1] [L2] [S2] |

台架 SKU 批准后，先在独立原生工程中核对逐脚、铜图形、位号及 CPL，再重跑 ERC／DRC／飞线、Gerber 与首板验证。当前评估不更改 RevC 的 U8/U9，未进行候选器件实测。

## 依据

| 本地原始资料 | 对应证据 |
| --- | --- |
| [现版器件及网络][L1] | U8/U9 网络、J5/J7、D3/D4、R39 |
| [电气范围][L2] | 9–16 V 台架、保护后节点及防反接要求 |

| 公开资料 | 对应证据 |
| --- | --- |
| [NXP TJA1044 Rev. 8.0][S1] · [NXP TJA1029 Rev. 3][S2] | 订购型号、脚位、控制、极限和工作范围 |
| [TI TCAN1042H-Q1][S3] · [TI TLIN1029A-Q1][S4] | 现件总线故障档和供电保证范围 |
| [NXP TJA1051][S5] · [NXP TJA1442][S6] · [NXP TJA1462][S7] · [NXP TJA1124][S8] | 其他候选的控制、故障与通道取舍 |
| [U8 现件 JLCPCB][S9] · [U8 候选 JLCPCB][S10] · [U9 现件 JLCPCB][S11] · [U9 候选 JLCPCB][S12] | 2026-12-17 的美元阶梯报价 |

[L1]: ../../design/board-design.json
[L2]: ../design/electrical-limits.md
[S1]: https://www.nxp.com/docs/en/data-sheet/TJA1044.pdf
[S2]: https://www.nxp.com/docs/en/data-sheet/TJA1029.pdf
[S3]: https://www.ti.com/lit/ds/symlink/tcan1042hgv-q1.pdf
[S4]: https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf
[S5]: https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf
[S6]: https://www.nxp.com/docs/en/data-sheet/TJA1442.pdf
[S7]: https://www.nxp.com/docs/en/data-sheet/TJA1462.pdf
[S8]: https://www.nxp.com/docs/en/data-sheet/TJA1124.pdf
[S9]: https://jlcpcb.com/partdetail/C132550
[S10]: https://jlcpcb.com/partdetail/C961486
[S11]: https://jlcpcb.com/partdetail/C3235076
[S12]: https://jlcpcb.com/partdetail/C194435
