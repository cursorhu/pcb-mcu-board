# MCU 外设测试开发板交接

- **工程入口：** `output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`；设计模型见 `design/board-design.json`。仅从当前原生工程续作，不从历史候选或 RevB 制造包续作。
- **版本要求与实现：** [RevA / RevB / RevC 需求](../../docs/requirements.md) · [电路架构](../../docs/design/architecture.md) · [PCB 实现](../../docs/design/pcb-layout.md)。
- **当前状态、问题与下一步：** [投板状态](../../docs/reviews/release-status.md) 为唯一维护入口。RevC 三针 SWD 版原生重开后 0 飞线、0 DRC、0 ERC；现存制造包均为旧快照，不作为当前制造输入。
- **布线约束：** Bottom 优先低速，Inner1 只留连续地铜，Inner2 电源优先。保持 58 × 46 mm、54 路 GPIO 及 USB／Buck 关键铜。`scripts/verify-revc-headers.py --balanced` 核对重排、既有 GPIO 及回流；`scripts/verify-revc-probes.py` 核对原收发主路与探针；`scripts/verify-revc-handoff.py` 生成同版交付包并核对脚位及制造数据。
- **学习文档：** [从原理图到首板](../../docs/hardware-design-guide.md) 维护已落地优化及关键设计逻辑。
- **验收与交付：** [放行清单](../../docs/reviews/release-checklist.md) · [人工签署](../../docs/reviews/human-review-handoff.md) · [首板测试](../../docs/reviews/bringup-test-plan.md)。
- **工具规则：** `scripts/eda-cli.sh` 优先使用本机嘉立创 EDA 专业版 CLI。确认 `doctor` 连接和版本匹配后，使用路径绑定会话保存、重开、铺铜并核验 DRC；离线路由通过不能替代原生验收。详见 [EasyEDA 技能](../../skills/easyeda-hardware-design/SKILL.md)。

## 布局冻结记录

2026-12-16 明确优先功能分组对齐、局部对称和同向，允许短引线调整，不接受大绕行。对照 ST UM2514、UM2505 和 AN5093 后，使用 `design/revc-module-alignment.json` 及局部补线规划器，只连接移动焊盘的原近端锚点。保持过孔集合不变；同网贴片焊盘靠近机械过孔的候选仍由独立制造审计拒绝。正反面丝印经同会话视觉探针和成品 CAM 图像核对；不代替人工或厂商放行。原生快照复验和导出由 `scripts/package-revc-aligned-review.sh` 串联，最终证据为审查包内报告和散列。降本选型在该布局基线提交后独立处理。

## 冻结后替料

基线 `4f23f3f` 保存原布局及 CAM。按 [嘉立创报价与电气限制](../../docs/reviews/revc-bom-cost.md) 只更换 U8，U9 保留。`design/revc-qualified-bom-substitution.json` 声明唯一允许的替料，`scripts/eda-substitute-revc-can.js` 执行原生同步及丝印复原。同步初次误报几何变化是由于 U8 内部对象 ID 重建；随后 CAM 比较确实发现默认字体及对齐方式变化，恢复后才通过，不以 DRC 清零代替版图一致性。`scripts/package-revc-aligned-review.sh` 的附加参数接收替料清单、冻结原生快照和冻结包目录。`scripts/verify-revc-substitution.py` 逐层比较 CAM 及 PTH／NPTH 等制造几何，只对 U8 的对象 ID 和铺铜生成的填充 ID 做归一化。后续继续从当前工程和同版制造包验证，按放行清单做 CAM 预审、采购复核与首板 CAN/LIN 验证。

## 本轮视觉能力豁免

2026-12-17 视觉探针读取后验证返回 `VISION-PROBE-FAIL`；该单次探针已被消费，不能沿用为视觉通过。本轮用户明确要求自主连续完成，按用户既有授权继续进行非视觉和原生程序化检查，并记录此豁免。PCB、焊盘、连接器及丝印的图像目视复核均**未执行**；自动化渲染、几何检查与原生 ERC／DRC 不能表述为视觉复核或代替独立人工目视。下一次模型会话需使用新探针重新校验视觉能力。

## 下一轮机械与降本要求

2026-12-17 新要求：SW1 相对当前角度旋转 90°，与 SW2 同向并位于 USB-C 两侧；CAN 与 LIN 插头朝向一致；SWD 改 2.54 mm 杜邦线可插的三针，仅保留 SWDIO、SWCLK、GND；评估 NXP CAN/LIN 与更小、更便宜的 USB 转串口，以及将通信小件移到板底。优先方案为同脚位 NXP TJA1044GT/3Z、SO8 NXP TJA1029T/20/1J 与 3×3 mm CP2102N-A02-GQFN20；需在修改前完成封装、控制极性、数据手册、JLC 报价和 PCB 几何核对。新一轮布局从用户最后确认的 RevC 制板基线开始，保存旧版冻结输出；所有自动几何检查必须把候选板与此新基线比较，不能静默沿用旧清单。

## 三针 SWD 与通信区布局

- `scripts/eda-revc-swd3.js` 执行 J1 替换、逐脚网表比对和原生 ERC，`design/revc-service-placement.json` 记录最后摆位；SW1 与 SW2 均为顶层 0°，J5/J7 封装局部针序相反，互差 180° 才使插座物理朝向相同。
- 同步曾把同坐标 UART_RX 过孔误挂到 GND，按冻结快照恢复网络。原生增量布线另生成落入 U2 裸焊盘及 D4 焊盘的同网地孔；独立孔距检查检出后删除不必要的 U2 地孔，并把 D4 地孔移到焊盘外。旧版 U2、USB 走线、Buck 和 GPIO 铜均保留。
- 重开、铺铜后的 0 ERC、0 DRC、0 飞线和孔距、几何、板边审计见 [验证记录](../../reports/revc-service-validation.json)。未宣称目视、装配或首板通过；当前历史制造文件不得下单。

## QFN20 USB 控制台替料

- `scripts/eda-revc-cp2102n-qfn20.js` 从三针 SWD 基线替换 U2 并核对引脚。先删除旧短接线和旧器件，等待文档一致后再创建新器件，可保留 `gge32`；反序操作曾留下错误连接。`design/revc-usb-qfn20-local-routes.json` 记录七网局部修补，USB 差分落点及整段铜保持不变。
- 画布焊盘覆盖一度使即时导出正确，但重开后回到库默认阻焊且叠加整片裸焊盘锡膏。`scripts/qualify-revc-qfn20-footprint.py` 将规则和四窗写进原理图及 PCB 的同一嵌入封装，移除画布独立四窗，不改焊盘铜。`scripts/audit-manufacturing.py` 按确切 MPN 检查 Gerber，拒绝多余开口。
- 关闭工程并重开、铺铜后，逐件网表比对仅 U2 改变，原生 ERC／DRC／飞线均为零，独立检查通过。见 [本版验证](../../reports/revc-usb-qfn20-validation.json)。检查不覆盖贴装良率、实物 USB 枚举／挂起或首板焊点；制造包仍只供审查。
