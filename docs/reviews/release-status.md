# RevA 制造审查状态

## 结论

2026-12-10：程序化电气与制造文件一致性检查通过，投板放行待完成。审查工程与制造文件位于 `output/easyeda-pro/`、`output/manufacturing-review/`。输出文件带 `REVIEW_ONLY` 前缀。

## 已完成的检查

| 检查 | 证据 |
| --- | --- |
| 五页原理图，102 个器件，逐脚网表审计与严格 ERC 通过 | `reports/netlist-audit.json`、`reports/schematic-erc-raw.json` |
| 416 个器件焊盘与原理图网络完全一致 | `reports/pcb-programmatic-audit.json` |
| 四层实体叠层；双内层 GND 铺铜；内层信号线零 | `reports/pcb-state-routed.json` |
| 铺铜后原生 DRC 零违规，失败规则零，未连线零 | `reports/pcb-state-routed.json` |
| 关键铜几何、USB 两方向路径长度、VOS 无负载支路检查 | `reports/pcb-programmatic-audit.json` |
| U1/U2/U6 外围焊盘尺寸与排距按厂家资料校正并回读；六份嵌入封装几何一致 | `reports/pcb-core-pad-qualification.json`、`reports/footprint-qualification-inventory.json`、`reports/embedded-footprint-audit.json` |
| 最终 Gerber 中 U2 外围 1:1 与四窗、60µm 名义 NSMD；U6 外围 1:1 与双窗，EP 内过孔钻孔零 | `reports/manufacturing-programmatic-audit.json`、`reports/u2-manufacturing-guard.json` |
| Gerber、BOM、CPL、iBOM 与文件散列 | `reports/manufacturing-programmatic-audit.json` |
| BOM/CPL 各 102 个位号，MPN/采购编号/坐标/旋转一致；191 个过孔钻孔匹配 | `reports/manufacturing-programmatic-audit.json` |
| 限流与 LIN 主上拉功耗计算 | `reports/electrical-limits.json` |

## 投板前待关闭

| 门禁 | 所需证据 |
| --- | --- |
| 人工视觉复核 | 原理图、四层铜、回流、去耦、丝印、阻焊、装配、机械与制造预览逐项签署；2026-12-10 用户授权仅执行非视觉设计与程序化检查 |
| USB 阻抗 | JLC04161H-3313 实际量产叠层、铜厚/阻焊与 90Ω 几何由制板厂确认；当前 5.5mil/6mil 主干几何保留为待确认 |
| 全部封装与装配 | 30 种封装的焊盘、孔位、极性、本体、插拔空间、中心/旋转及采购完整型号逐项核对 |
| 钢网与散热焊盘工艺 | U2 四窗与 U6 双窗的导出几何已检查；装配厂确认实际 0.125mm 钢网、加工公差、锡膏释放和回流工艺，保留实物检验记录 |
| 源格式兼容项 | 原生生成记录的 `preferenceConfig` 与三个 `display` 必填字段触发严格格式检查；保留原生回读、兼容检查与工具问题记录 |
| 工厂 CAM/DFM | 当前 DFM API 返回 `NOT_PRIVATE`；工厂核对铜到板边、钻孔、阻焊桥、钢网和孔槽 |
| 采购与装配配置 | 下单时核对库存与替代料，固定 JP1/JP2/JP3 默认开路及贴装策略 |
| 电气设计终审 | 完成全部电源/特殊引脚、接口保护、启动状态、电流预算、降压有效电容与功率热设计的资料级复核，样机实测按首板计划单独归档 |

## 版本与签署

`output/review/candidate-manifest.json` 汇总原生工程、五页原理图、PCB、网表与制造文件散列；`reports/release-status.json` 记录程序化检查和八项待签门禁。`reports/native-checkpoint.json` 绑定原生检查结果与源文件版本。工程或输出变化后重新执行 `bash scripts/refresh-review.sh`，原有签署需匹配新的候选散列。

`bash scripts/check-review.sh` 复跑离线守卫并校验已存原生结果的版本；它使用已存 ERC/DRC。`python3 scripts/audit-release.py --require-release` 要求八项门禁完成、复核人/日期/证据齐备且候选散列匹配。人工表单见 `human-review-handoff.md` 与 `release-signoff.json`，当前全部待签。

## CAM 文件选择

`Drill_PTH_Through.DRL` 已含全部过孔；`Drill_PTH_Through_Via.DRL` 是其过孔子集。提交钻孔时使用合并 PTH 文件和 NPTH 文件，将 Via 子集留作审查参考，避免重复加工。

原生导出文件名扩展为 CSV，实际内容为 UTF-16/Tab。审查目录提供额外的 UTF-8/Comma 转换副本，保留原始导出。坐标原点位于板中心；CPL 坐标包含 mm 后缀，贴装厂导入时按实际格式核对。

## 首板验证

按 `bringup-test-plan.md` 执行。CP2102N MaxPower 编程并回读为 500mA 后安装 JP1；DUT 限额 100mA；LIN 外部输入 9～16V；接口逻辑 3.3V。USB 并发电流、挂起恢复、降压有效电容/瞬态/温升与 LIN 接口钳位保留实测记录。
