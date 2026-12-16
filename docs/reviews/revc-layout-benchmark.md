# RevC 布局对标与收敛

## 参考证据

- [ST UM2514 Rev 7](https://www.st.com/resource/en/user_manual/um2514-evaluation-board-with-stm32g4xxqe-mcu-stmicroelectronics.pdf) 图 4、5：STM32G474E-EVAL 将 CAN、USB 和调试等接口按功能分区，从板边访问；主器件周边小件按接口或引脚成组排布，底面也承载局部外围。比对的是照片／布局图，不是 ST 的源板布线或实测性能。下载日期 2026-12-16；SHA-256 `c61f312ff617b3ec1e087717938895f5c8f9bae26b20f821b15f5aecb43a456f`。
- [ST UM2505 Rev 7](../evidence/st-um2505.pdf) 图 4、5：MB1367 用统一轴向排针、按功能摆放调试和电源选择，MCU 周围阻容贴近相关引脚。不同引脚侧和功能区域允许不同方向，不追求全板同向。
- [ST AN5093](../evidence/st-an5093.pdf) 的 PCB 建议与 VDD/VSS 示例用于评估去耦、地回流、时钟和电源区；不会用丝印对齐代替关键回路验收。

## 迭代结果

| 维度 | RevC 结果与取舍 |
| --- | --- |
| 接口分区与装配 | 左侧 USB 控制和正面 SWD，右侧独立 CAN/LIN；J14/J15 以板中线对称、针序同向；上、下两排 GPIO 原针位不动。 |
| 贴片对齐 | `C7/C8/C9` 同向，以 2.05 mm 等距成列；`C13/C18` 横向同排，`R29/R30` 同向同轴。新增铜长最大的信号网为 `SPI_MOSI_MCU`，约 1.27 mm，最终 `U1.29 → R29.1` 为 5.62 mm 顶层直达，无换层。 |
| 丝印与边界 | 先按功能对齐，再以正反面 Gerber 叠焊盘图复查。重新排版 SPI 电阻编号和探针标注，修正了 CAN 针序文字与边框、MISO 标签的干涉。 |
| 保留例外 | `JP2/JP3` 同向并排会碰底面贴装或穿过现有电源／CAN 铜；`C16` 改横向会逼近同网机械孔；不以这两项换取更大的重布范围或焊接风险。`C5` 保留底面，不挤占 MCU 右侧扇出。 |
| 路径与地 | 54 路 GPIO、USB 差分、SPI 时钟、Buck 关键铜、原 CAN/LIN 主路不改；Inner1 单一连通 GND，整板 350 孔，本轮不增孔。原生 ERC、DRC、飞线均为零；板厂阻抗、装配和首板实测独立验收。 |

最终包中的 `MCU_RevC_Module_Alignment.json` 记录逐网铜长差和位置，`MCU_RevC_Header_Routing.json` 记录关键路径，`MCU_RevC_Manifest.json` 绑定工程及制造文件。以上说明 RevC 按同类设计原则收敛，不代表通过 ST 的产品级信号完整性、EMC 或可靠性认证。
