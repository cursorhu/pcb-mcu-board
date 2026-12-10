# 设计依据与证据索引

## 证据状态

| 编号 | 内容 | 结果 | 日期 |
| --- | --- | --- | --- |
| ENV-001 | 工作目录 `/home/iauser/Documents/kane/pcb-mcu-board` | 初始为空目录 | 2026-12-09 |
| ENV-002 | 本机 EasyEDA All-in-One MCP | 相邻工程工具目录存在，源码版本字段为 0.6.0 | 2026-12-09 |
| ENV-003 | 本机 free-router | 相邻工程工具目录存在 | 2026-12-09 |
| ENV-004 | 图像读取能力 | 视觉探针通过，凭证见环境预检记录 | 2026-12-09 |
| ENV-005 | 外部资料访问 | LCEDA 首页返回 HTTP 200；GitHub 域名解析失败；ST 文档请求返回 HTTP 567 | 2026-12-09 |
| ENV-006 | 编辑器隔离 | 现有 CDP 9222、9223 由相邻工程使用；本工程需独立会话 | 2026-12-09 |
| ENV-007 | 后续视觉探针 | `reports/vision-gate-2026-12-09-resume.json` 记录 FAIL；当前视觉复核未执行 | 2026-12-09 |
| ENV-008 | 非视觉继续授权 | 用户授权非视觉设计与程序化检查，人工视觉复核保留投板必验项；`reports/nonvisual-authorization-2026-12-10.json` | 2026-12-10 |

## 资料归档字段

每份关键资料记录：厂家、完整器件型号、文档标题、版本、日期、来源地址、文件 SHA-256、适用电路、核对页码和结果。

## 当前归档

`manifest.json` 索引 31 份 PDF、字节数、SHA-256、文本提取和已有下载记录。执行 `python3 scripts/index-evidence.py` 重建索引并核对下载记录中的散列。原始 `*results.json` 保留来源地址和获取时间；已归档资料的工程资格核对按对应审查报告独立记录。

| 使用位置 | 资料 | 已引用范围 |
| --- | --- | --- |
| U1 | `stm32g474-ds12288.pdf`，DS12288 Rev4 | 引脚、复用、LQFP100 图72，222页 |
| U2 | `cp2102n.pdf`，Rev1.5 | QFN28 表6.2，35页；NSMD 与钢网说明，36页 |
| U6 | `tps62162.pdf`，SLVSAM2E，附录图4218900/E08/2022 | DSG0008A 铜焊盘及双窗钢网模板 |
| CAN/LIN | `tcan1042hgv.pdf`、`tlin1029a-q1.pdf` | 电源、逻辑、总线与保护依据 |
| 电源与保护 | `tps2553.pdf`、`esd1lin24-q1.pdf`、`c175051.pdf`、`c13585.pdf` | 限流、LIN 保护、主上拉功耗、电容耐压 |
| 连接器 | `c165948.pdf`、`c124375.pdf` 等 | Type-C 与排针厂家机械资料，完整封装资格核对待完成 |
| 四层叠层 | `jlcpcb-impedance.html`、`design/stackup.json` | 归档叠层数据，量产确认待完成 |

## 证据待补与终审

- `stm32g474-ds12288.pdf` 与 `tlin1029a-q1.pdf` 已有文件及文本，初次下载来源记录待补；索引列入 `unlinkedFiles`。
- MCU 硬件开发指南、完整参考设计与电气终审的引用页码继续补全。
- 30 种封装逐项完成本体、焊盘、极性、孔位及装配方向核对；清单见 `reports/footprint-qualification-inventory.json`。
- 制板厂对量产叠层、90Ω 几何、阻焊桥、钻孔与钢网公差提供确认；工厂 CAM/DFM 保留输出记录。

