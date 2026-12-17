# 工程变更记录

## RevC USB 自动上电首板基线

- 日期：2026-12-17。移除 JP1，电脑 USB 枚举后自动启用主电源；BOOT 与 RESET 对齐。CAN/LIN 各加宽为 2.54 mm 三针逻辑排针，移到相应插座左侧，JP3 移到 LIN 插座下方。重排正面丝印并导入背面 cursorhu 图片字标。
- 工程重开后 ERC、DRC 和飞线均为零，逐脚网表和同版制造审计通过。冻结为预期首板基线，非生产放行；首板电气与工厂签署仍待完成。见 [投板状态](docs/reviews/release-status.md)。

## RevC USB 控制台小封装降本

- 日期：2026-12-17。基线：`0c22102`。关联：[电路实现](docs/design/architecture.md) · [重开及制造审计](reports/revc-usb-qfn20-validation.json)。
- U2 从 5 × 5 mm QFN28 换为 3 × 3 mm `CP2102N-A02-GQFN20/C1550542`，保留挂起电源门控、VBUS 检测、复位及 UART 功能。局部重布七网，USB 差分、Buck 与 GPIO 走线不变。
- 阻焊扩展及钢网四窗持久化到原理图与 PCB 嵌入封装。重开、铺铜后 ERC／DRC／飞线均为零，独立几何、孔距、USB 和 Gerber／BOM／CPL 检查通过；未放行。

## RevC 三针 SWD 与通信区布局

- 日期：2026-12-17。关联：[投板状态](docs/reviews/release-status.md) 和 [本轮验证](reports/revc-service-validation.json)。
- J1 改为 2.54 mm 三针；RESET 和 BOOT 同向；CAN/LIN 带键插座同朝向且针序不变。R24、C29、R27 翻到底面，D4、跳线与连接器留在顶面。
- 更新原生原理图与 PCB；重开、铺铜后 ERC／DRC／飞线均为零，独立几何和孔距审计通过。历史制造包不适用此版；未放行。

## RevC 布局冻结后降本

- 日期：2026-12-16。基线：`4f23f3f`。关联：[CAN／LIN 比价与替料依据](docs/reviews/revc-bom-cost.md)。
- U8 替换为 `TCAN1042HGVDRQ1/C132550`；U9 不更换。不改板框、封装、脚位、走线或装配坐标。
- 原生重开后 ERC／DRC／飞线均为零；CAM 几何与冻结版一致，已重导出同版 BOM、CPL 及审查包；仍未生产放行。

## RevC 最终布局与制造审查包

- 日期：2026-12-16。提交主题：`冻结 RevC 对标布局与制造审查包`。关联：[ST 评估板对标](docs/reviews/revc-layout-benchmark.md)。
- 更新原生原理图与 58 × 46 mm PCB：合并扩展接口、重布 GPIO、将 SWD 移到正面，加入 CAN/LIN 探针，并完成同组贴片及丝印对齐；保留 54 路 GPIO 和原针位。
- 原生重开、重铺铜后 ERC／DRC、飞线和未连接均为零。制造审查包通过 CAM／钻孔、BOM／CPL 及散列检查。未下单，未进行首板实测或独立板厂放行。
