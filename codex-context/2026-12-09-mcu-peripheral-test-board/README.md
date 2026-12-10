# MCU 外设测试开发板

## 请求与后续约束

制作高质量四层 STM32/NXP S32K 外设测试开发板，覆盖 UART、SPI、I²C、LIN、CAN、USB-C 电源/USB-UART、SWD/JTAG，交付 EasyEDA Pro 工程并持续积累 docs 与 skills。2026-12-10 用户授权继续非视觉设计与程序化检查，人工视觉复核保留投板前必验项。当前图像审查未执行。工程文字保留具体决策、证据与待办。

## 当前工程

- 原生工程 `output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`；目录无 Git 仓库。
- STM32G474VET6、CP2102N-A02-GQFN28、TPS2553、TPS62162、TCAN1042HGVDR、TLIN1029ADRQ1。
- 五页原理图，102 个器件、77 个网络；416 个器件焊盘。板框 100×80mm，四个3.2mm NPTH 和6.5mm禁布区。
- L1/L4 布信号与电源，L2/L3 GND 铺铜；1190条铜走线、191个过孔、2个铺铜；内层信号线零。
- 主电源68k限流343～439mA；DUT220k限流104～146mA，DUT限额100mA。JP1默认开路，CP2102N MaxPower编程/回读500mA后安装。JP2 CAN终端、JP3 LIN主节点默认开路。LIN外部9～16V、共地、3.3V逻辑。

## 已处理问题与证据

- 继续会话视觉探针失败，`reports/vision-gate-2026-12-09-resume.json`；用户非视觉授权见 `reports/nonvisual-authorization-2026-12-10.json`。早期视觉探针通过记录只适用于当时会话。
- 原生路由层ID排序造成Worker外层判断错误。仅当前作业把层序改为1/15/16/2，工具安装目录保持原状。J3 POLYGON 原生形状已经使用世界坐标，修正收集器重复变换，并补充 comp 位号。入口 `scripts/eda-native-router.js`。
- 关键走线写入后加入持久化/几何回读门禁；普通路由前要求跳过网络已有真实铜。
- 自动路由把负载接入 VOS Kelvin 采样线，DRC仍通过。负载分支已移至C23正端，`design/kelvin-load-fix.json` 与专项守卫保留。再次自动布线必须保护Kelvin出口。
- 真实 Track规则与14项网络绑定回读通过；最新 `reports/pcb-state-routed.json`。
- U1/U2/U6外围焊盘按本地厂家资料校正。U2采用4个1.2mm方形EP窗、1.5mm中心距、60µm名义NSMD；U6采用2个0.9×0.7mm EP窗、0.9mm中心距，外围0.5×0.25mm；目标钢网0.125mm。U6 EP无相交过孔钻孔。
- 仅修改PCB内嵌封装时，重开工程会从原理图旧副本恢复旧窗口，造成叠加。已同步全部副本并保留图元ID。U1/U2/U6各两份副本几何审计通过；最终GTP/GTS守卫通过，旧块/缺窗/重复窗/阻焊不足负向样例均通过。
- `Drill_PTH_Through.DRL`含过孔，Via-only为重复子集；CAM使用合并PTH与NPTH，排除Via-only加工。
- 严格源格式校验仍有4项schema错误，兼容模式为4项警告；原生工程回读及ERC/DRC通过。记录详见 `reports/pcb-source-validation.json`。

## 当前验证

- 严格原理图ERC、逐脚网表审计、原理图/PCB焊盘网络一致性、铺铜后原生DRC通过，违规0、未连线0、规则失败0。
- USB按插入方向建图并计入1.5292mm过孔长度，A差值0.0861586mm、B差值0.0020071mm，限额0.254mm。线长模型只统计几何，阻抗待厂家确认。
- Gerber/BOM/CPL/iBOM已导出审查版，BOM/CPL各102位号、MPN/采购编号/坐标/方向和191个过孔钻孔匹配。
- `bash scripts/refresh-review.sh`刷新原生检查和审查导出；`bash scripts/check-review.sh`复跑离线审计。`native-checkpoint.json`绑定源文件与原生结果；`candidate-manifest.json`冻结候选文件散列。
- `reports/release-status.json`记录程序化通过与制造待签。`audit-release.py --require-release`当前返回非零，八项门禁待完成。未生产下单。
- 本轮完整原生刷新、离线复跑均通过；`reports/script-validation.json`记录21个Python文件、25个EDA异步函数体、4个Node模块和6个Shell脚本语法检查通过，无尾随空白。EDA脚本含顶层return，按编辑器实际异步函数体语境校验。待签门禁负向执行返回1，记录`reports/release-required-gate.log`。

## 工具与会话

工具只读复用 `/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools`；持久LCEDA CDP9223、DISPLAY:1。`eda-invoke.mjs`按完整工程路径选择唯一alive会话；参数在`__CLI__.args`。重开后先等工程加载，再打开目标文档。空白用户窗口保持原状。

工程UUID `ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe`；PCB `d8438260eac7ffc6`；原理图页 `88852289654435b6`、`0c4b45e51b94865e`、`1c137eda970d2d24`、`69a845838e77b41d`、`7fb9cbcac0222e84`。

## 下一步

按 `docs/reviews/human-review-handoff.md` 完成人工图像签署；厂家确认JLC04161H-3313量产叠层与90ΩUSB几何；逐项关闭30种封装/装配、电气终审、实际钢网工艺、严格源兼容、工厂CAM/DFM、采购装配配置。U2当前5.5mil/6mil主干保留待厂家确认。所有签署匹配候选散列后才生成正式投板放行包。硬件上电/USB电流/降压电容和热性能按首板计划实测。
