# RevC 制造审查交付

- 58 × 46 mm，四层：Top / Inner1 / Inner2 / Bottom。由嘉立创 EDA 专业版 4.1.128 同版导出。原生飞线、未连接、DRC 和 ERC 均为零。
- `MCU_RevC_REVIEW_ONLY_CAM.zip` 是提交板厂审查的 PCB 数据，含四层铜、双面阻焊／丝印／钢网、板框、PTH 与 NPTH。PTH 已包含 305 个过孔，勿另外添加 Via-only 钻孔。
- `MCU_RevC_REVIEW_ONLY_BOM_UTF8.csv` 和 `MCU_RevC_REVIEW_ONLY_CPL_UTF8.csv` 用于贴装审核，毫米、原点为板中心。确认双面贴装顺序、连接器通孔装配及 JP1/JP2/JP3 默认开路。
- 审查版未获生产放行：请确认 90 Ω USB 实际叠层、0.0517 mm 过孔环铜至贴片焊盘铜距的 DFM、钢网与贴装工艺。首板功能、供电瞬态与温升未实测。
