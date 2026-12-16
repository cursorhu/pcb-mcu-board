# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 102 parts, 76 routed nets, air-wire crossings **183**, MST 1689.0 mm, RUDY peak 0.91 / overflow 0.31
- global route (estimate): 2112.0 mm, **27 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- decaps: 14/28 beyond limit, median 3.05 mm, max 8.16 mm · crystal max 8.85 mm · diff pairs 2, worst skew 0.0 mm

## Issues (crossing 4, crystal 1, decap_loop 7, congestion 5)

### XB1 crossing · severity 1.0
- region [-952.9, -415.4, -59.1, 118.1]
- nets: JTDI, NRST, SWCLK_TCK, SWDIO_TMS, SWO_JTDO
- detail: twisted_pairs=9, bundle=['J1', 'U1']
- blame: J1 0.5: pin order vs U1: 9 twisted air-wire pairs; U1 0.5: pin order vs J1: 9 twisted air-wire pairs

### XB2 crossing · severity 1.0
- region [-177.2, -1378.0, 324.8, 179.1]
- nets: GPIO_PC6, GPIO_PC7, GPIO_PC8, GPIO_PC9
- detail: twisted_pairs=6, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 6 twisted air-wire pairs; U1 0.5: pin order vs J11: 6 twisted air-wire pairs

### XT1 crystal · severity 0.693
- region [-203.4, -805.0, -27.4, -655.3]
- nets: +3V3, +3V3
- detail: dist_mm=8.85, limit_mm=6.35
- blame: Y1 1.0: +3V3 8.8 mm to U1.6, +3V3 7.2 mm to U1.6

### DL1 decap_loop · severity 0.543
- region [-407.5, -467.9, 250.0, 210.6]
- nets: +3V3, VDDA_3V3, VREF_3V3
- detail: part=U1, caps_far=4, limit_mm=3.05, owner_sources={'pcb': 1, 'config': 3}, owner_guessed=['C11'], note=owner of these caps guessed from PCB proximity (several ICs share the rail); give a schematic snapshot (work/sch.json) or analysis.decap_owner to make it reliable
- blame: C11 0.423: 7.7 mm from U1.6 (+3V3); owner by pcb; C9 0.201: 5.3 mm from U1.36 (VREF_3V3); owner by config; C6 0.2: 5.3 mm from U1.75 (+3V3); owner by config; C7 0.176: 5.0 mm from U1.37 (VDDA_3V3); owner by config

### XB3 crossing · severity 0.5
- region [-376.0, -19.7, 1059.3, 968.5]
- nets: CAN_RX, CAN_STB, CAN_TX
- detail: twisted_pairs=3, bundle=['U1', 'U8']
- blame: U1 0.5: pin order vs U8: 3 twisted air-wire pairs; U8 0.5: pin order vs U1: 3 twisted air-wire pairs

### XB4 crossing · severity 0.333
- region [-1709.7, 535.4, -1529.6, 724.4]
- nets: USB_DM, USB_DP, VBUS_USB
- detail: twisted_pairs=2, bundle=['J3', 'U3']
- blame: J3 0.5: pin order vs U3: 2 twisted air-wire pairs; U3 0.5: pin order vs J3: 2 twisted air-wire pairs

### DL2 decap_loop · severity 0.288
- region [917.3, 54.1, 1207.9, 260.9]
- nets: LIN_VSUP
- detail: part=U9, caps_far=2, limit_mm=3.05, owner_sources={'config': 2}
- blame: C29 0.971: 8.2 mm from U9.7 (LIN_VSUP); owner by config; C28 0.029: 3.2 mm from U9.7 (LIN_VSUP); owner by config

### CG1 congestion · severity 0.278
- region [-168.5, 75.2, 181.5, 275.2]
- nets: GPIO_PC8, +3V3, GPIO_PC9, GPIO_PC6, STATUS_LED, DUT_FAULT_N, CAN_STB, GPIO_PC7 …
- detail: source=global, peak_util=1.0, mean_util=0.96, cells=16, overflow=0.96, nets_through=14
- blame: U1 (fixed) 0.556: body covers 68% of region; nets through region: GPIO_PC8, +3V3, GPIO_PC9, GPIO_PC6…; J11 (fixed) 0.14: nets through region: GPIO_PC8, GPIO_PC9, GPIO_PC6, GPIO_PC7; U7 (fixed) 0.031: nets through region: DUT_FAULT_N, DUT_EN; R7 (fixed) 0.028: nets through region: STATUS_LED; C3 (fixed) 0.026: body covers 5% of region; nets through region: +3V3

### DL3 decap_loop · severity 0.233
- region [-811.0, 1018.9, -700.4, 1116.0]
- nets: +3V3, +5V_SYS
- detail: part=U6, caps_far=3, limit_mm=3.05, owner_sources={'config': 3}
- blame: C22 0.5: 5.2 mm from U6.6 (+3V3); owner by config; C23 0.288: 4.3 mm from U6.6 (+3V3); owner by config; C21 0.212: 4.0 mm from U6.2 (+5V_SYS); owner by config

### DL4 decap_loop · severity 0.219
- region [-1389.0, 518.4, -1148.3, 741.4]
- nets: USB_3V3, VBUS_USB
- detail: part=U2, caps_far=2, limit_mm=3.05, owner_sources={'config': 2}
- blame: C15 0.663: 5.7 mm from U2.6 (USB_3V3); owner by config; C14 0.337: 4.4 mm from U2.7 (VBUS_USB); owner by config

### CG2 congestion · severity 0.161
- region [131.5, -474.8, 331.5, -274.8]
- nets: +3V3, SPI_MOSI_MCU, SPI_MISO_MCU, GPIO_PC8, SPI_SCK_MCU, SPI_CS0_MCU, GPIO_PC9
- detail: source=global, peak_util=1.0, mean_util=0.98, cells=7, overflow=0.56, nets_through=7
- blame: U1 (fixed) 0.503: body covers 57% of region; nets through region: +3V3, SPI_MOSI_MCU, SPI_MISO_MCU, GPIO_PC8…; J11 (fixed) 0.08: nets through region: GPIO_PC8, GPIO_PC9; R29 (fixed) 0.071: body covers 5% of region; nets through region: SPI_MOSI_MCU; R28 (fixed) 0.055: body covers 5% of region; nets through region: SPI_SCK_MCU; R30 (fixed) 0.048: nets through region: SPI_MISO_MCU

### CG3 congestion · severity 0.144
- region [-468.5, -374.8, -368.5, -174.8]
- nets: JNTRST, SPI_CS1, I2C_SDA, NRST, I2C_SCL, BOOT0, SPI_CS1_MCU, +3V3
- detail: source=global, peak_util=1.0, mean_util=1.0, cells=5, overflow=0.5, nets_through=8
- blame: U1 (fixed) 0.35: body covers 39% of region; nets through region: JNTRST, I2C_SDA, NRST, I2C_SCL…; R32 (fixed) 0.111: body covers 5% of region; nets through region: SPI_CS1, SPI_CS1_MCU; J10 (fixed) 0.072: nets through region: I2C_SDA, I2C_SCL; J8 (fixed) 0.065: nets through region: SPI_CS1; C1 (fixed) 0.06: body covers 13% of region; nets through region: +3V3

… 5 more issues in report.json

## Proposed rules (41; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-168.5, 75.2, 181.5, 275.2] ≥168 mil (10 nets); R2 [131.5, -474.8, 331.5, -274.8] ≥84 mil (7 nets); R3 [-468.5, -374.8, -368.5, -174.8] ≥96 mil (8 nets); R4 [-468.5, -24.8, -368.5, 125.2] ≥60 mil (5 nets)
- near (37): R5 C11→U1.6≤120, R6 C9→U1.36≤120, R7 C6→U1.75≤120, R8 C7→U1.37≤120, R9 C13→U3.5≤120, R10 C15→U2.6≤120, R11 C14→U2.7≤120, R12 C22→U6.6≤120, R13 C23→U6.6≤120, R14 C21→U6.2≤120, R15 C25→U7.6≤120, R16 C27→U8.5≤120, R17 C29→U9.7≤120, R18 C28→U9.7≤120, R19 Y1→U1.6≤250, R20 C1→Y1.*≤150, R21 C1→Y1.*≤150, R22 C11→Y1.*≤150, R23 C11→Y1.*≤150, R24 C17→Y1.*≤150 …
