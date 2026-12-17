# 投板放行检查

各项按同一候选散列验收。当前阻断项见 [投板状态](release-status.md)，签署方法见 [人工交接](human-review-handoff.md)。

## 程序化检查

- [ ] 原生 ERC、引脚复用、逐脚网表一致性通过；保存、重开、重铺铜后零飞线、零 DRC。
- [ ] 关键铜与 Kelvin 无负载支路、板框包络、普通机械通孔和双面焊盘间距通过检查。
- [ ] 同版保护审查确认 D3 基本 LIN 反接、现有支路限流及端口防护；不引入额外过压保护成本。端口静电试验与支路实测记录另行完成。
- [ ] 当前版 Gerber、钻孔、BOM、CPL 与原生工程一致；核对 U2 四窗/NSMD、U6 双窗及采购和贴装数据。

## 必须签署的门禁

各项对应 `release-signoff.json` 中的门禁：

| 门禁 | 需留存的复核证据 |
| --- | --- |
| `human_visual_review` | 原理图、四铜层、机械、阻焊、丝印、极性、板框与制造预览的人工逐项复核。 |
| `manufacturer_stackup_impedance` | 板厂确认量产叠层、铜厚、阻焊及 USB 90 Ω 差分几何。 |
| `complete_footprint_assembly_review` | 各封装焊盘、孔位、本体、极性、中心与旋转、连接器插拔空间。 |
| `stencil_process` | 装配厂确认 U2/U6 开窗、钢网厚度、锡膏释放及回流工艺。 |
| `native_source_format_compatibility` | 原生重开、回读和源格式兼容性；记录未消除的格式差异。 |
| `factory_cam_dfm` | 工厂核对铜到板边、孔环、阻焊桥、钻孔、板框和孔槽。 |
| `purchasing_assembly_configuration` | 实际采购的三针排针 MPN、库存或替代料、贴装策略、JP2/JP3 默认开路、CP2102N 描述符编程与回读流程。 |
| `electrical_design_review` | 电源/特殊引脚、保护、启动、电流、有效电容、瞬态和热设计。 |
| `routing_quality_review` | 绕行、过孔、尖角、阶梯碎段、关键换层回流、USB 耦合与电源热环路。 |
