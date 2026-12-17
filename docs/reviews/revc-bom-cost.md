# RevC CAN／LIN 成本复核

布局先冻结于本地提交 `4f23f3f`。这轮只接受不改功能边界、引脚、封装和制造几何的替料。以下是 **2026-12-16 嘉立创商城（JLCPCB Parts）美元报价快照**，同批量按每颗比价，不含工费、税、运费或损耗；下单前重新确认库存、料价及贴装费用。

| 位置与料号 | 1 件 | 10 件 | 100 件 | 决策 |
| --- | ---: | ---: | ---: | --- |
| U8 原 TI TCAN1042HGVDR [C124014](https://jlcpcb.com/partdetail/TexasInstruments-TCAN1042HGVDR/C124014) | 2.2335 | 1.8898 | 1.4548 | 布局基线，Extended |
| U8 新 TI TCAN1042HGVDRQ1 [C132550](https://jlcpcb.com/partdetail/TexasInstruments-TCAN1042HGVDRQ1/C132550) | 1.8034 | 1.5249 | 1.1714 | 采用，Extended |
| CAN 候选 NXP TJA1044GT/3Z [C961486](https://jlcpcb.com/partdetail/NXPSemicon-TJA1044GT3Z/C961486) | 0.5083 | 0.3992 | 0.2933 | 手册表 5 的 CANH/L 极限为 ±42 V，不能保留原 ±70 V 直流总线故障耐受边界 |
| U9 TI TLIN1029ADRQ1 [C3235076](https://jlcpcb.com/partdetail/TexasInstruments-TLIN1029ADRQ1/C3235076) | 0.8993 | 0.7673 | 0.5979 | 原件保留 |
| LIN 候选 NXP TJA1029T/20/1J [C194435](https://jlcpcb.com/partdetail/NXPSemicon-TJA1029T_201J/C194435) | 0.4920 | 0.3861 | 0.2786 | 5–18 V 保证工作范围窄于原 4–36 V；不能仅凭两者都覆盖名义 9–16 V 即认定等效 |

U8 每板节约 **0.4301／0.3649／0.2834 USD**（分别按 1／10／100 件档），约为原 U8 料价的 **19%**，不是整板降幅。100 板对应器件料价节约 28.34 USD，不计装配损耗和价格变化。

## 兼容与验证

- 核对 [TI 原件数据手册](https://www.ti.com/lit/ds/symlink/tcan1042hgv.pdf) 和 [TI Q1 数据手册](https://www.ti.com/lit/ds/symlink/tcan1042hgv-q1.pdf) 的版本选项、引脚和推荐工作条件：两者均为带 VIO 的 8 脚 SOIC（D）HGV 版本，支持 5 Mbps CAN FD、4.5–5.5 V VCC、3.0–5.5 V VIO 和 ±70 V 总线故障保护等级。Q1 料号的汽车级资格不代表整板具备汽车级资格。
- NXP 候选以 [TJA1044 Rev 8.0 数据手册](https://www.nxp.com/docs/en/data-sheet/TJA1044.pdf) 表 5 和 [TJA1029 数据手册](https://www.nxp.com/docs/en/data-sheet/TJA1029.pdf) 的电池供电工作范围为准；原 U9 见 [TI TLIN1029A-Q1](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf)。TJA1029 的绝对最大电压不等于正常工作电压，故不作直接替料。
- 旧、新 U8 库项共用同一封装，符号八脚位置相同。EDA 同步重分配了 U8 的 PCB 内部 ID，并重置丝印格式；恢复原字号、线宽和居中锚点后，保留原参考号、Unique ID、逐脚网络、焊盘、铜箔、钻孔及贴装坐标。
- `MCU_RevC_BOM_Substitution.json` 记录基线包散列、逐层 CAM 几何比较和贴装比较。CAM 比较保留所有闪盘、笔画和区域，忽略重编号、未使用光圈和导出日期；DRL 仅忽略导出日期。BOM 仅 U8 的物料字段改变。当前包为 `REVIEW_ONLY`；未进行首板 CAN FD 实测或板厂放行。
