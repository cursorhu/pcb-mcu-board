# 人工审查与投板交接

## 审查对象

- EasyEDA Pro 工程：`output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`。
- 六页原理图渲染：`output/review/schematics/`。RevB GPIO 扩展图已导出，当前视觉复核未执行。
- RevB Gerber/钻孔、BOM、CPL、iBOM：`output/manufacturing-review/MCU_RevB_REVIEW_ONLY_*`，当前候选保持审查状态。
- 程序化报告：`reports/release-status.json`、`reports/pcb-programmatic-audit.json`、`reports/manufacturing-programmatic-audit.json`。
- 待审版本散列：`output/review/candidate-manifest.json` 的 `candidateSha256`。

## 人工视觉必验内容

| 对象 | 核对内容 | 签署记录 |
| --- | --- | --- |
| 原理图六页 | 电源/地与特殊脚、启动状态、USB CC/供电、收发器保护、跳线默认状态、50路新增GPIO与接口标识 | 待完成 |
| 全板与机械 | RevB 最终板框、四个安装孔、螺钉净空、连接器插拔、本体碰撞、USB 壳体孔槽及 J11–J13 板内位置 | 待完成 |
| 顶层与底层铜 | 去耦电流回路、降压热回路与 VOS、USB 逃线、ESD 泄放、供电瓶颈 | 待完成 |
| 双内层 GND | 平面连续性、孤岛、跨缝、4个新增回流孔；SPI_SCK_MCU回流孔距108.23mil与CAN分层走线专项核对 | 待完成 |
| 阻焊与锡膏 | U2 四窗/60µm 名义 NSMD、U6 双窗、细间距阻焊桥、焊盘及插座壳体开窗 | 待完成 |
| 丝印与装配 | 位号、极性和1脚、排针顺序、电压、跳线、作者文字字高1.0mm与丝印压焊盘 | 待完成 |
| 制造预览 | 四铜层顺序、合并 PTH 与 NPTH、板框闭合、孔槽、BOM/CPL 的原点与方向 | 待完成 |

复核记录包含复核人、日期、候选散列、截图或标注、问题清单及修订复测结果。按 `release-checklist.md` 和 `release-status.md` 完成电气、制造、采购与工艺终审。

## 签署方式

在 `release-signoff.json` 填入正在审查的候选散列。每个门禁完成后填写 `status: complete`、复核人、日期和证据文件路径；八项全部完成后填写总状态。当前表单保持待签。程序检查表单完整性与版本匹配，复核结论由签署人负责。

执行 `python3 scripts/audit-release.py --require-release` 检查门禁。当前返回非零退出状态并保留 `fabricationReleased: false`。工程、原理图或制造文件改动后执行 `bash scripts/refresh-review.sh`，重新核对候选散列并处理签署版本变化。

## 工厂交接要求

- 双内层 GND；量产叠层和 USB 90Ω 尺寸由制板厂书面确认。
- 钢网目标厚度 0.125mm；U2 四个 1.2mm 方窗、1.5mm 中心距；U6 两个 0.9×0.7mm 窗口、0.9mm 中心距。厂家核对实际加工与锡膏工艺。
- 钻孔选择 `Drill_PTH_Through.DRL` 加 `Drill_NPTH_Through.DRL`；Via-only 文件保留审查参考，排除重复钻孔加工。
- 装配默认 JP1/JP2/JP3 开路；MaxPower 编程、回读与限流上电按 `bringup-test-plan.md` 执行。
- 审查包保持 `REVIEW_ONLY` 标记；完成全部签署与制造文件冻结后生成正式放行包。当前未执行生产下单。
