# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 102 parts, 76 routed nets, air-wire crossings **174**, MST 1659.9 mm, RUDY peak 0.91 / overflow 0.33
- global route (estimate): 2098.0 mm, **27 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- decaps: 13/28 beyond limit, median 2.88 mm, max 8.16 mm · crystal max 8.65 mm · diff pairs 2, worst skew 0.0 mm

## Issues (crystal 1, crossing 2, decap_loop 7, congestion 5)

### XT1 crystal · severity 0.662
- region [-203.4, -805.0, -27.4, -655.3]
- nets: +3V3, +3V3
- detail: dist_mm=8.65, limit_mm=6.35
- blame: Y1 1.0: +3V3 8.7 mm to U1.6, +3V3 7.0 mm to U1.6

### XB1 crossing · severity 0.5
- region [-383.9, -19.7, 1059.3, 968.5]
- nets: CAN_RX, CAN_STB, CAN_TX
- detail: twisted_pairs=3, bundle=['U1', 'U8']
- blame: U1 0.5: pin order vs U8: 3 twisted air-wire pairs; U8 0.5: pin order vs U1: 3 twisted air-wire pairs

### DL1 decap_loop · severity 0.422
- region [-811.0, 1018.9, -700.7, 1116.0]
- nets: +3V3, +5V_SYS
- detail: part=U6, caps_far=3, limit_mm=3.05, owner_sources={'config': 3}
- blame: C22 0.495: 6.9 mm from U6.6 (+3V3); owner by config; C23 0.493: 6.9 mm from U6.6 (+3V3); owner by config; C20 0.012: 3.1 mm from U6.2 (+5V_SYS); owner by config

### XB2 crossing · severity 0.333
- region [-1709.7, 535.4, -1490.2, 724.4]
- nets: USB_DM, USB_DP, VBUS_USB
- detail: twisted_pairs=2, bundle=['J3', 'U3']
- blame: J3 0.5: pin order vs U3: 2 twisted air-wire pairs; U3 0.5: pin order vs J3: 2 twisted air-wire pairs

### DL2 decap_loop · severity 0.302
- region [-407.5, -467.9, 250.0, 210.6]
- nets: +3V3, VDDA_3V3, VREF_3V3
- detail: part=U1, caps_far=3, limit_mm=3.05, owner_sources={'pcb': 1, 'config': 2}, owner_guessed=['C11'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C11 0.708: 7.6 mm from U1.6 (+3V3); owner by pcb; C9 0.174: 4.2 mm from U1.36 (VREF_3V3); owner by config; C7 0.118: 3.8 mm from U1.37 (VDDA_3V3); owner by config

### CG1 congestion · severity 0.289
- region [-1418.5, 525.2, -1168.5, 725.2]
- nets: USB_ACTIVE, CP_TX, USB_RST_N, USB_VBUS_SENSE, CP_RX, USB_DM, USB_3V3, USB_DP
- detail: source=global, peak_util=1.0, mean_util=1.0, cells=10, overflow=1.0, nets_through=8
- blame: U2 (fixed) 0.609: body covers 88% of region; nets through region: USB_ACTIVE, CP_TX, USB_RST_N, USB_VBUS_SENSE…; U4 (fixed) 0.089: nets through region: CP_TX, CP_RX; JP1 (fixed) 0.059: nets through region: USB_ACTIVE; R14 (fixed) 0.059: nets through region: USB_ACTIVE; R13 (fixed) 0.045: nets through region: USB_RST_N, USB_3V3

### DL3 decap_loop · severity 0.288
- region [917.3, 54.1, 1207.9, 260.9]
- nets: LIN_VSUP
- detail: part=U9, caps_far=2, limit_mm=3.05, owner_sources={'config': 2}
- blame: C29 0.971: 8.2 mm from U9.7 (LIN_VSUP); owner by config; C28 0.029: 3.2 mm from U9.7 (LIN_VSUP); owner by config

### CG2 congestion · severity 0.242
- region [-168.5, 125.2, 181.5, 275.2]
- nets: STATUS_LED, DUT_FAULT_N, GPIO_PC9, CAN_STB, +3V3, DUT_EN, LIN_RX, GPIO_PC8 …
- detail: source=global, peak_util=1.0, mean_util=0.98, cells=10, overflow=0.84, nets_through=14
- blame: U1 (fixed) 0.527: body covers 57% of region; nets through region: STATUS_LED, DUT_FAULT_N, GPIO_PC9, CAN_STB…; J11 (fixed) 0.104: nets through region: GPIO_PC9, GPIO_PC8, GPIO_PC7, GPIO_PC6; U7 (fixed) 0.05: nets through region: DUT_FAULT_N, DUT_EN; R7 (fixed) 0.045: nets through region: STATUS_LED; C3 (fixed) 0.035: body covers 7% of region; nets through region: +3V3

### DL4 decap_loop · severity 0.218
- region [-1389.0, 516.6, -1146.6, 743.2]
- nets: USB_3V3, VBUS_USB
- detail: part=U2, caps_far=2, limit_mm=3.05, owner_sources={'config': 2}
- blame: C15 0.665: 5.7 mm from U2.6 (USB_3V3); owner by config; C14 0.335: 4.4 mm from U2.7 (VBUS_USB); owner by config

### CG3 congestion · severity 0.144
- region [-468.5, -374.8, -368.5, -174.8]
- nets: JNTRST, SPI_CS1, I2C_SDA, NRST, I2C_SCL, +3V3, BOOT0, SPI_CS1_MCU
- detail: source=global, peak_util=1.0, mean_util=1.0, cells=5, overflow=0.5, nets_through=8
- blame: U1 (fixed) 0.341: body covers 39% of region; nets through region: JNTRST, I2C_SDA, NRST, I2C_SCL…; R32 (fixed) 0.106: body covers 5% of region; nets through region: SPI_CS1, SPI_CS1_MCU; J10 (fixed) 0.068: nets through region: I2C_SDA, I2C_SCL; C1 (fixed) 0.062: body covers 13% of region; nets through region: +3V3; J8 (fixed) 0.061: nets through region: SPI_CS1

… 5 more issues in report.json

## Proposed rules (41; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-1418.5, 525.2, -1168.5, 725.2] ≥96 mil (8 nets); R2 [-168.5, 125.2, 181.5, 275.2] ≥168 mil (10 nets); R3 [-468.5, -374.8, -368.5, -174.8] ≥96 mil (8 nets); R4 [-468.5, -24.8, -368.5, 125.2] ≥60 mil (5 nets); R5 [-1718.5, 575.2, -1568.5, 675.2] ≥48 mil (4 nets)
- near (36): R6 C11→U1.6≤120, R7 C9→U1.36≤120, R8 C7→U1.37≤120, R9 C13→U3.5≤120, R10 C15→U2.6≤120, R11 C14→U2.7≤120, R12 C22→U6.6≤120, R13 C23→U6.6≤120, R14 C20→U6.2≤120, R15 C25→U7.6≤120, R16 C27→U8.5≤120, R17 C29→U9.7≤120, R18 C28→U9.7≤120, R19 Y1→U1.6≤250, R20 C1→Y1.*≤150, R21 C1→Y1.*≤150, R22 C11→Y1.*≤150, R23 C11→Y1.*≤150, R24 C17→Y1.*≤150, R25 C17→Y1.*≤150 …
