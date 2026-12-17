# 投板状态与下一步

| 版本 | 验证与制造状态 |
| --- | --- |
| RevA | 原生 ERC、DRC、逐脚网表检查通过，零飞线；保留历史制造审查文件，未放行。 |
| RevB | 原生 ERC、DRC、逐脚网表检查通过，零飞线；`output/manufacturing-review/MCU_RevB_REVIEW_ONLY_*` 为历史制造审查文件，未放行。 |
| RevC | **三针 SWD、QFN20 USB 控制台版已通过原生 ERC／DRC，尚未生产放行。** 58 × 46 mm、99 个器件、451 个焊盘、54 路 GPIO。飞线、连接错误、DRC 和 ERC 均为零。 |

## 当前原生工程

- BOOT／RESET 同向分居左侧 USB-C 上下；J1 是左下正面 `SWDIO / GND / SWCLK` 三针。J5/J7 的 2.50 mm XH 插座同朝向，针序不变；R24、C29、R27 在底面，较大的钳位件 D4 及操作跳线仍在顶面。D3 反接保护及 MCU 45° 摆位不变。
- J13 SPI/UART/I²C 合并到上下 J11/J12。原片选、GPIO、USB 差分和 Buck 关键铜不变；RESET 原 MCU 支路保留，J1 不再引出复位。增量布线及焊盘审计见 [验证记录](../../reports/revc-service-validation.json)。
- 保留 42 路 GPIO 重布的成果及原针物理位置。`GPIO_PC10` 缩短到 28.06 mm；全板 GPIO 最差绕行倍数降到 1.83。Inner1 仍是单一连通 GND 区域，Inner2 的 GPIO 铜线减少 52.7%，尚未成为纯电源层。详见 [PCB 实现](../design/pcb-layout.md#gpio-布线)。
- USB 正反插分别相差 0.0026／0.0083 mm，四处跨层转换距接通双参考层的地孔不超过 1.35 mm。主耦合段约 1.70 mm，线宽 0.170 mm、间隙 0.328 mm；主段参考地连续，但焊盘和换层投影存在局部缺口。主段近似阻抗不能代替板厂验证。
- U2 已改为 3 × 3 mm `CP2102N-A02-GQFN20`。重开后导出的 Gerber 通过 21 个 NSMD 开口和 24 个锡膏开口检查，裸焊盘仅四窗，无整片锡膏。见 [QFN20 本版验证](../../reports/revc-usb-qfn20-validation.json)。

## 制造文件与下一步

- `output/manufacturing-review/revc-final/MCU_RevC_58x46_Review.zip` 与其他已归档 RevC 制造包均绑定旧版工程，**不得用于本版下单**。须从当前原生工程重新导出 CAM／BOM／CPL，并核对前后面装配朝向、SWD 标记和板边插拔空间。
- 按 [ST 评估板对标](revc-layout-benchmark.md) 完成器件对齐、对称和丝印复审；单网最大新增铜长约 1.27 mm，未新增换层孔。C5 保留底面，不能以 ST 的布局图片替代本板供电波形或贴装验证。
- 布局冻结后仅替换 U8 为 `TCAN1042HGVDRQ1/C132550`，U9 LIN 保留。替料不更改八脚网络或制板数据；见 [比价与替料依据](revc-bom-cost.md) 及包内 `MCU_RevC_BOM_Substitution.json`。
- J14/J15 使用右侧余量，不占主线走廊；为 MCU 侧 `TX / GND / RX`，不能接 12 V。首板核对逻辑分析仪接入后的 CAN FD 边沿、LIN RX 上升时间和 J14 底面焊接空间。
- C3 去耦改为顶层直连，电源与地引线合计约 3.57 mm。C5 仍在底面；进一步缩短回路需连同 MCU 右侧扇出一起评估。USB 若需严格居中，应整体重排左侧 USB 与电源模块，并重验差分及回流。
- 若要求 Inner2 完全不走信号，先按扇出侧重排 MCU 到排针的外层通道，并将 SPI 快边沿信号优先安排到 Top；保留已验证的接口脚序，除非明确批准更改。
- 提交 CAM 预审，确认实际叠层和 USB 90 Ω、邻近过孔／焊盘可制造性、钢网、贴装和采购设置。本轮未执行独立目视复核；按 [放行清单](release-checklist.md) 留存证据。首板上电、纹波、USB 枚举及接口功能尚未实测。
- U2 沿用嘉立创库铜图形（常规边缘焊盘约 0.25 × 0.70 mm、裸焊盘 1.70 × 1.70 mm），与 Silicon Labs §8.2 的推荐图尺寸有差异。制造审计核对的是当前铜图形对应的阻焊／钢网；投板前须与装配厂确认铜图形和 0.125 mm 钢网，并在首板检查焊点与 USB 挂起／唤醒。
