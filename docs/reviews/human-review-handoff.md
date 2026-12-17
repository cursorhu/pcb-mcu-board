# 人工复核与签署

1. 从 `output/manufacturing-review/revc-direct-usb/MCU_RevC_58x46_Review.zip` 取同版 CAM、BOM、CPL 与审计。以包内 `MCU_RevC_Manifest.json` 绑定当前原生工程和制板数据，按 [放行清单](release-checklist.md) 核对。
2. 在 `release-signoff.json` 记录候选散列、各门禁的状态、复核人、日期和证据。改动工程或制造文件后重新导出并审查受影响项目；程序检查不能代替人工确认。
3. 同版程序检查和签署全部通过后再下单。当前状态与待确认项目见 [投板状态](release-status.md)。

## 工厂交接

- CAM 使用 `Drill_PTH_Through.DRL` 与 `Drill_NPTH_Through.DRL`；Via-only 是重复子集，不同时提交加工。
- 原生 BOM/CPL 使用 UTF-16、制表分隔，另附 UTF-8 逗号分隔副本。坐标以板中心为原点，装配厂确认单位、面别及旋转。
- 钢网目标厚度 0.125 mm；U2 为四个 1.2 mm 方窗、中心距 1.5 mm，U6 为两个 0.9 × 0.7 mm 窗口、中心距 0.9 mm。以当前版实际导出与厂家工艺确认为准。
- 首板按 [上电与外设测试](bringup-test-plan.md) 执行，硬件实测独立记录。
