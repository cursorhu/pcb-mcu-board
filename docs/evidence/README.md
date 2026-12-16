# 设计证据索引

原始资料及下载记录保留在本目录。[清单](manifest.json) 索引 PDF、SHA-256、文本提取与来源；`python3 scripts/index-evidence.py` 可重建索引。文件已归档不等于完成器件、装配或工厂资格审核。

| 设计项 | 使用资料 |
| --- | --- |
| RevA/RevB 主控 | [STM32G474 数据手册](stm32g474-ds12288.pdf)（DS12288，含 LQFP100 封装与复用）。 |
| RevC 主控与布局 | [STM32G431 数据手册](stm32g431-cost-candidate.pdf)（DS12589，封装引脚与复用）；[NUCLEO-G431RB 用户手册](st-um2505.pdf) 第 7.1 节和 [ST AN5093](st-an5093.pdf)。 |
| USB 与电源 | [CP2102N](cp2102n.pdf) 的引脚与 QFN 焊盘/钢网；[TPS2553](tps2553.pdf) 的限流；[TPS62162](tps62162.pdf) 的焊盘与双窗。 |
| CAN/LIN | [TCAN1042HGV](tcan1042hgv.pdf)、[TLIN1029A-Q1](tlin1029a-q1.pdf) 与 [LIN TVS](esd1lin24-q1.pdf)。 |
| RevC 连接器与按键 | [2×15 排针](revc-header-2x15.pdf)、[SKRPACE010](alps-skrpace010.pdf) 机械资料。 |
| 制造 | [叠层与阻抗存档](jlcpcb-impedance.html)；量产参数仍须板厂确认。 |
