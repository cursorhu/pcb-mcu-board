# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 102 parts, 76 routed nets, air-wire crossings **190**, MST 1730.6 mm, RUDY peak 0.89 / overflow 0.29
- global route (estimate): 2141.2 mm, **22 signal vias** (+78 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- decaps: 18/28 beyond limit, median 4.0 mm, max 16.55 mm · crystal max 8.16 mm · diff pairs 2, worst skew 0.0 mm

## Issues (crossing 3, decap_loop 8, crystal 1, pin_escape 1, congestion 5)

### XB1 crossing · severity 1.0
- region [-952.9, -415.4, -59.1, 118.1]
- nets: JTDI, NRST, SWCLK_TCK, SWDIO_TMS, SWO_JTDO
- detail: twisted_pairs=9, bundle=['J1', 'U1']
- blame: J1 0.5: pin order vs U1: 9 twisted air-wire pairs; U1 0.5: pin order vs J1: 9 twisted air-wire pairs

### XB2 crossing · severity 1.0
- region [-177.2, -1378.0, 462.6, 179.1]
- nets: GPIO_PC6, GPIO_PC7, GPIO_PC8, GPIO_PC9
- detail: twisted_pairs=6, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 6 twisted air-wire pairs; U1 0.5: pin order vs J11: 6 twisted air-wire pairs

### DL1 decap_loop · severity 0.894
- region [918.1, 54.1, 1208.7, 260.9]
- nets: LIN_VSUP
- detail: part=U9, caps_far=2, limit_mm=3.05, owner_sources={'only_ic': 2}
- blame: C29 0.826: 16.6 mm from U9.7 (LIN_VSUP); owner by only_ic; C28 0.174: 5.9 mm from U9.7 (LIN_VSUP); owner by only_ic

### DL2 decap_loop · severity 0.79
- region [-407.5, -467.9, 250.0, 210.6]
- nets: +3V3, VDDA_3V3, VREF_3V3
- detail: part=U1, caps_far=6, limit_mm=3.05, owner_sources={'only_ic': 4, 'pcb': 2}, owner_guessed=['C11', 'C6'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C10 0.249: 7.2 mm from U1.36 (VREF_3V3); owner by only_ic; C11 0.209: 6.5 mm from U1.6 (+3V3); owner by pcb; C8 0.204: 6.5 mm from U1.37 (VDDA_3V3); owner by only_ic; C6 0.162: 5.8 mm from U1.75 (+3V3); owner by pcb; C9 0.122: 5.1 mm from U1.36 (VREF_3V3); owner by only_ic

### XT1 crystal · severity 0.585
- region [-203.4, -777.4, -27.4, -627.8]
- nets: +3V3, +3V3
- detail: dist_mm=8.16, limit_mm=6.35
- blame: Y1 1.0: +3V3 8.2 mm to U1.6, +3V3 6.5 mm to U1.6

### XB3 crossing · severity 0.5
- region [-376.0, -19.7, 1059.3, 968.5]
- nets: CAN_RX, CAN_STB, CAN_TX
- detail: twisted_pairs=3, bundle=['U1', 'U8']
- blame: U1 0.5: pin order vs U8: 3 twisted air-wire pairs; U8 0.5: pin order vs U1: 3 twisted air-wire pairs

### PE1 pin_escape · severity 0.375
- region [-1509.3, 561.1, -1359.3, 698.8]
- detail: part=U2, side=W, pins=7, signal_escapes=3, plane_pins=0, blocked_frac=0.96, pressure=3.0
- blame: U3 (fixed) 1.0: unrelated part inside U2 W escape band

### DL3 decap_loop · severity 0.314
- region [-811.0, 1018.9, -700.4, 1116.0]
- nets: +3V3, +5V_SYS
- detail: part=U6, caps_far=4, limit_mm=3.05, owner_sources={'pcb': 4}, owner_guessed=['C23', 'C22', 'C20', 'C21'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C23 0.455: 7.4 mm from U6.6 (+3V3); owner by pcb; C22 0.368: 6.6 mm from U6.6 (+3V3); owner by pcb; C20 0.105: 4.0 mm from U6.3 (+5V_SYS); owner by pcb; C21 0.072: 3.7 mm from U6.2 (+5V_SYS); owner by pcb

### CG1 congestion · severity 0.242
- region [-218.5, 125.2, 181.5, 275.2]
- nets: STATUS_LED, DUT_FAULT_N, CAN_STB, USER_BTN, DUT_EN, SYS_FAULT_N, LIN_RX, GPIO_PC6 …
- detail: source=global, peak_util=1.0, mean_util=0.98, cells=10, overflow=0.84, nets_through=15
- blame: U1 (fixed) 0.538: body covers 57% of region; nets through region: STATUS_LED, DUT_FAULT_N, CAN_STB, USER_BTN…; J11 (fixed) 0.079: nets through region: GPIO_PC6, GPIO_PC9, GPIO_PC7, GPIO_PC8; U7 (fixed) 0.052: nets through region: DUT_FAULT_N, DUT_EN; R7 (fixed) 0.047: nets through region: STATUS_LED; R22 (fixed) 0.033: nets through region: DUT_FAULT_N, +3V3

### DL4 decap_loop · severity 0.143
- region [-1648.8, 566.3, -1508.5, 707.4]
- nets: VBUS_USB
- detail: part=U3, caps_far=1, limit_mm=3.05, owner_sources={'pcb': 1}, owner_guessed=['C13'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C13 1.0: 7.4 mm from U3.5 (VBUS_USB); owner by pcb

### CG2 congestion · severity 0.121
- region [781.5, 25.2, 1031.5, 225.2]
- nets: LIN_EN, LIN_TX, +3V3, LIN_RX, LIN_VSUP
- detail: source=global, peak_util=0.97, mean_util=0.95, cells=8, overflow=0.42, nets_through=5
- blame: U9 (fixed) 0.376: body covers 39% of region; nets through region: LIN_EN, LIN_TX, LIN_RX, LIN_VSUP; U1 (fixed) 0.183: nets through region: LIN_EN, LIN_TX, +3V3, LIN_RX; R25 (fixed) 0.127: body covers 11% of region; nets through region: LIN_EN; R26 (fixed) 0.07: nets through region: LIN_TX, +3V3; R39 (fixed) 0.068: body covers 5% of region; nets through region: +3V3, LIN_RX

### DL5 decap_loop · severity 0.102
- region [-1371.4, 518.4, -1148.3, 759.1]
- nets: USB_3V3, VBUS_USB
- detail: part=U2, caps_far=2, limit_mm=3.05, owner_sources={'only_ic': 1, 'pcb': 1}, owner_guessed=['C14'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C16 0.96: 5.3 mm from U2.6 (USB_3V3); owner by only_ic; C14 0.04: 3.1 mm from U2.7 (VBUS_USB); owner by pcb

… 6 more issues in report.json

## Proposed rules (45; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-218.5, 125.2, 181.5, 275.2] ≥180 mil (10 nets); R2 [781.5, 25.2, 1031.5, 225.2] ≥60 mil (5 nets); R3 [-468.5, -224.8, -368.5, -174.8] ≥48 mil (4 nets)
- keepout: R4 U2:W band [-1509.3, 561.1, -1359.3, 698.8]
- near (41): R5 C10→U1.36≤120, R6 C11→U1.6≤120, R7 C8→U1.37≤120, R8 C6→U1.75≤120, R9 C9→U1.36≤120, R10 C7→U1.37≤120, R11 C13→U3.5≤120, R12 C16→U2.6≤120, R13 C14→U2.7≤120, R14 C19→U5.6≤120, R15 C23→U6.6≤120, R16 C22→U6.6≤120, R17 C20→U6.3≤120, R18 C21→U6.2≤120, R19 C25→U7.6≤120, R20 C26→U8.3≤120, R21 C29→U9.7≤120, R22 C28→U9.7≤120, R23 Y1→U1.6≤250, R24 C1→Y1.*≤150 …
