# 投板状态

## 当前RevB工程

2026-12-10，保留铜实验中的39项冲突已完成原生定位与修复。J11–J13已移入100×80mm板框。六页原理图包含104器件、127网络，严格ERC与逐脚网表审计通过。最终铺铜后原生DRC零违规、零未连线、失败规则零；1800条铜走线、304个过孔、4处铺铜，双内层GND且内层信号线零。当前保持 `REVIEW_ONLY`，人工与制造方必验项待签。

## 修复与验证证据

| 项目 | 结果与证据 |
| --- | --- |
| 原生冲突定位 | 63条间距记录、38组图元对；`reports/pcb-state-gpio-conflicts.json` |
| 局部拆线 | 27条线、3个过孔；`design/gpio-copper-conflict-patch.json` |
| 外层增量布线 | 最终0未连、0冲突；`output/pcb-work/revB-finalize/router.log` |
| 原生导入修整 | 完整替换铜、恢复VDD75与BUCK_PG关键铜、微调过孔及合并同网冗余过孔 |
| 最终原生检查 | `reports/pcb-state-routed.json`、`reports/pcb-programmatic-audit.json` |
| 板内排针 | 470个器件焊盘中心均在板内；`reports/board-edge-pad-audit.json` |
| 电源铺铜 | 输入5V与输出3V3两处顶层铜均有真实填充；Kelvin隔离守卫通过 |
| 作者丝印 | `Designed by cursorhu`，字高1.0mm、线宽6mil；旧GPIO标签已移除 |
| USB路径 | A方向差值0.08381mm，B方向0.00375mm；关键铜和VOS无负载分支守卫通过 |

## 制造审查文件

RevB文件使用 `output/manufacturing-review/MCU_RevB_REVIEW_ONLY_*` 前缀，包含Gerber、钻孔、BOM、CPL与iBOM。逐位号MPN、坐标、方向、钻孔及源文件绑定结果见 `reports/manufacturing-programmatic-audit.json` 和 `reports/release-status.json`。RevA文件保留历史追溯。

`output/review/candidate-manifest.json` 保存当前候选散列；`reports/native-checkpoint.json` 绑定源文件与原生结果。工程变化后执行 `bash scripts/refresh-review.sh` 刷新证据，再执行 `python3 scripts/audit-release.py --require-release` 核验投板门禁。

## 投板前必验项

| 门禁 | 所需证据 |
| --- | --- |
| 人工视觉复核 | 六页原理图、四铜层、回流、去耦、丝印、阻焊、装配、机械与制造预览逐项签署 |
| USB阻抗 | 制板厂确认JLC04161H-3313实际叠层、铜厚、阻焊与90Ω几何；当前5.5mil/6mil主干待确认 |
| 封装装配 | 31种封装的焊盘、孔位、极性、本体、插拔空间、中心与旋转逐项核对 |
| 钢网散热工艺 | U2四窗、U6双窗导出守卫；厂家确认0.125mm钢网、公差、锡膏与回流工艺 |
| 源格式兼容 | 原生序列化仍有4项严格schema缺字段；兼容检查与回读证据复核 |
| 工厂CAM/DFM | DFM API返回 `NOT_PRIVATE`；工厂确认铜边、孔环、钻孔、阻焊桥与孔槽 |
| 采购配置 | 完整型号、库存替代料、JP1/JP2/JP3默认开路与贴装策略 |
| 电气终审 | 特殊引脚、保护、启动、电流、有效电容、瞬态与功率热设计资料复核 |

签署填写于 `docs/reviews/release-signoff.json`，并匹配当前候选散列。当前未执行生产下单。

## 回流专项复核

新增4个24/12mil地过孔。SPI_SCK和两个CAN_L换层处新增回流孔距离约34mil；SPI_SCK_MCU受已有铜约束，新孔距108.23mil（2.749mm），超出free-router默认100mil分析阈值，保留人工复核。CAN_H/CAN_L存在层间分配差异；USB保持原关键铜。分析结果结合实际速率、走线和厂家叠层审查。

## 工厂交接与首板

钻孔选择合并 `Drill_PTH_Through.DRL` 加 `Drill_NPTH_Through.DRL`，Via-only文件为重复子集。BOM/CPL原始编码UTF-16、制表分隔，附UTF-8逗号分隔副本；坐标原点为板中心。

按 `bringup-test-plan.md` 限流上电。CP2102N MaxPower编程回读500mA后安装JP1，DUT限额100mA，LIN输入9～16V、逻辑3.3V。USB并发电流、降压瞬态、有效电容和温升实测独立归档。
