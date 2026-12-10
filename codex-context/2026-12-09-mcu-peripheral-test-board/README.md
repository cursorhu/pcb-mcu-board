# MCU外设测试开发板

## 请求与约束

四层STM32/NXP S32K板，覆盖UART、SPI、I²C、LIN、CAN、USB-C供电/USB-UART、SWD/JTAG，交付EasyEDA Pro工程，持续积累docs与skills。2026-12-10用户授权非视觉设计及程序化检查，保留投板前人工视觉必验项。本轮任务为解决保留铜时39项冲突并推进投板。

## 当前工程

- 工程 `output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3`，PCB文件沿用 `pcb/MCU Peripheral Board RevA.epcb2` 名称，内容为RevB。
- STM32G474VET6、CP2102N-A02-GQFN28、TPS2553、TPS62162、TCAN1042HGVDR、TLIN1029ADRQ1。
- 六页原理图，104器件、127网络；470器件焊盘、4个安装孔，100×80mm板框。
- 最终1800条铜走线、304过孔、4处实际铺铜；层序1/15/16/2，内层GND且内层信号线零。
- J11–J13引出54路GPIO，50路新增，原PC6–PC9迁移至J13，位置已写入原生工程和 `design/placement.json`。
- `Designed by cursorhu` 已加入，字高1.0mm；旧GPIO边缘标签已移除。

## 39项冲突根因与修复

旧FreeRouting保留铜实验有39项固定铜冲突，普通信号还使用内层，因此拒绝采用。原生应用候选位置后，完整DRC定位63条间距记录、38组图元对。删除27条普通走线及3个过孔后间距项归零，关键铜保留。

原生增量引擎报 `Cannot read properties of undefined (reading minComps)`，未写入候选。改用FreeRouting 2.6.0，适配 `dsn_prep.py` 规则与平面注入后恢复wiring，关键网固定、普通信号可重布。首次固定铜求解留下18项未连；普通信号可移动求解达到0未连、4冲突。修整LIN_VSUP并恢复CAN_H重布后，最终会话 `output/pcb-work/revB-finalize/route.ses` 达到0未连、0冲突。

SES导入追加已有铜，叠加产生大量违规。保留完整工程备份后清空铜走线/过孔并导入完整会话，保留元件、平面和局部电源铜。原生出现4条净距项，经微调过孔与合并I²C同网冗余过孔消除。补回VDD75与BUCK_PG关键路径；关键铜覆盖守卫考虑同网矩形焊盘内部的真实铜，处理编辑器自动缩短到焊盘边缘的线段。

## 验证与边界

- 严格ERC零违规、逐脚网表一致；原生铺铜后DRC零违规、零未连、失败规则零。
- `reports/pcb-programmatic-audit.json`通过：关键铜、USB两方向、Kelvin无负载分支、局部电源铜采样隔离、双内层GND、安装孔禁布及网表一致。
- USB方向A失配0.08381mm、B失配0.00375mm，阈值0.254mm；阻抗由厂家确认。
- 新增4个回流GND孔。SPI_SCK_MCU处距离108.23mil超过分析器100mil阈值；CAN_H/CAN_L分层差异和USB逃线保留人工复核。
- U1/U2/U6各两份封装副本一致。当前31种封装、104位号；完整装配终审待签。
- 原生序列化仍生成4项严格schema缺字段；兼容校验与原生回读独立保存。
- 制造文件为 `MCU_RevB_REVIEW_ONLY_*`。实际制造审计、候选散列与放行门禁以 `reports/release-status.json`、`reports/manufacturing-programmatic-audit.json` 为准。

## 代码与证据入口

- `scripts/prepare-incremental-dsn.py`：恢复已有铜并声明内层GND，关键网固定，允许普通信号重布。
- `scripts/resume-routing-session.py`：保留完成的信号，恢复原生LIN_VSUP并重布CAN_H。
- `scripts/eda-import-routed-session.js`：SES原生导入；接口行为为追加。
- `scripts/eda-invoke.mjs`：大参数嵌入临时代码文件，规避系统单参数长度限制，代码文件执行后删除。
- `scripts/eda-power-pours.js`：创建局部电源铜并核对实际填充；修改API可能追加名称数字后缀。
- `scripts/export-manufacturing.mjs`：原生CLI导出并分块读取文件，避开8MiB返回值限制。
- `scripts/sync-pcb-model.py`：从原生焊盘清单同步布局源和分析模型。
- `scripts/audit-board-edge-pads.py`：常规模式核对当前原生焊盘，候选模式核对离线移动，报告绑定输入散列。
- 备份 `output/checkpoints/2026-12-10-before-copper-conflict-fix/` 与 `2026-12-10-before-revb-ses-import/`。

## 工具与会话

工具只读复用 `/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools`。使用 `bash scripts/eda-cli.sh` 和 `node scripts/eda-invoke.mjs`；当前项目绝对路径匹配唯一alive会话。CLI会话 `9a116a43-47a8-468e-a21c-f5e26764d4b9`，查询会话后使用。

工程UUID `ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe`，PCB `d8438260eac7ffc6`。几何选点使用本地 `output/tools/python-deps` 的Shapely 2.1.2；外部工具安装保持原状。

## 放行交接

刷新入口 `bash scripts/refresh-review.sh`；离线复核 `bash scripts/check-review.sh`；强制投板门禁 `python3 scripts/audit-release.py --require-release`。人工视觉、厂家90Ω叠层、封装装配、电气终审、钢网、源格式兼容、CAM/DFM、采购配置8项签署保留真实待签状态。签署必须匹配候选散列。当前无生产下单。

本轮13项程序化放行检查全部通过，输入散列差异零。候选SHA-256为 `837dafcbdb6db02ec1df4a212235d80b3de6e0c983165f464b3cb0f2ab00bede`。审查归档 `output/fabrication-review/MCU_RevB_REVIEW_ONLY_Review.zip`，约24.8MB，包含原生工程、制造与装配文件及复核证据；CAM选定包已去除重复Via-only钻孔文件。包SHA-256见 `reports/fabrication-review-package.json`。冲突闭环汇总 `reports/copper-conflict-resolution.json`；29个Python文件与34个EDA异步函数体语法检查通过，`git diff --check`通过。强制投板门禁按预期返回1，8项真实待签。
