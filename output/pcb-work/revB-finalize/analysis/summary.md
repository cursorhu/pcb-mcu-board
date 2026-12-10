# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J12, J13, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 104 parts, 126 routed nets, air-wire crossings **623**, MST 2830.7 mm, RUDY peak 1.77 / overflow 15.55
- global route (estimate): 3699.5 mm, **37 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- routing: 4062.8 mm, **301 vias** (229 signal, 69 plane fan-out, 3 stitching), unrouted **0**, dangling 0, detour p50/p90 1.23/1.97, copper util peak 1.83
- decaps: 13/28 beyond limit, median 2.88 mm, max 8.16 mm · crystal max 8.65 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 0.0 mm (critical 0.0), split crossings 0 (critical 0), slot crossings 0, layer changes without return path **4**/10, stubs 0 (0 mm), via stubs 0, diff layer mismatch 11.4 mm

## Issues (congestion 8, crossing 5, detour 12, crystal 1, pin_escape 5, decap_loop 7, si_return_path 3, si_diffpair 2, diffpair 2)

### CG1 congestion · severity 1.0
- region [-568.5, -174.8, 31.5, 225.2]
- nets: GPIO_PB0, GPIO_PB2, GPIO_PB15, UART_RX_MCU, GPIO_PB14, GPIO_PE13, GPIO_PB10, GPIO_PB11 …
- detail: source=routed, peak_util=1.54, mean_util=0.89, cells=32, overflow=9.22, nets_through=41, vias_in_region=31
- blame: U1 (fixed) 0.622: body covers 70% of region; nets through region: GPIO_PB0, GPIO_PB2, GPIO_PB15, UART_RX_MCU…; J11 (fixed) 0.298: body covers 6% of region; nets through region: GPIO_PB0, GPIO_PB2, GPIO_PB15, GPIO_PB14…; R34 (fixed) 0.029: nets through region: UART_RX_MCU; U8 (fixed) 0.021: nets through region: CAN_RX; R35 (fixed) 0.012: body covers 3% of region

### CG2 congestion · severity 1.0
- region [-68.5, -674.8, 131.5, -324.8]
- nets: NRST, GPIO_PC3, GPIO_PA0, GPIO_PF2, GPIO_PC1, GPIO_PA1, GPIO_PC0, GPIO_PF1 …
- detail: source=routed, peak_util=1.8, mean_util=0.97, cells=11, overflow=4.12, nets_through=13, vias_in_region=12
- blame: U1 (fixed) 0.482: body covers 41% of region; nets through region: NRST, GPIO_PC3, GPIO_PA0, GPIO_PF2…; J13 (fixed) 0.253: nets through region: GPIO_PC3, GPIO_PA0, GPIO_PF2, GPIO_PC1…; C12 (fixed) 0.078: body covers 10% of region; nets through region: NRST, GND; J1 (fixed) 0.031: nets through region: NRST, GND; SW1 (fixed) 0.031: nets through region: NRST, GND

### XB1 crossing · severity 1.0
- region [-1288.0, -745.0, -118.1, 59.1]
- nets: GPIO_PB9, GPIO_PC10, GPIO_PC11, GPIO_PC12, GPIO_PC13, GPIO_PC14, GPIO_PC15, GPIO_PD2 …
- detail: twisted_pairs=56, bundle=['J12', 'U1']
- blame: J12 0.5: pin order vs U1: 56 twisted air-wire pairs; U1 0.5: pin order vs J12: 56 twisted air-wire pairs

### XB2 crossing · severity 1.0
- region [-1338.0, -255.9, 226.4, 205.0]
- nets: GPIO_PB0, GPIO_PB1, GPIO_PB10, GPIO_PB11, GPIO_PB14, GPIO_PB2, GPIO_PC5, GPIO_PE10 …
- detail: twisted_pairs=24, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 24 twisted air-wire pairs; U1 0.5: pin order vs J11: 24 twisted air-wire pairs

### XB3 crossing · severity 1.0
- region [-275.6, -795.0, 1112.0, 187.0]
- nets: GPIO_PA0, GPIO_PA1, GPIO_PA11, GPIO_PA12, GPIO_PA2, GPIO_PB12, GPIO_PB13, GPIO_PC0 …
- detail: twisted_pairs=23, bundle=['J13', 'U1']
- blame: J13 0.5: pin order vs U1: 23 twisted air-wire pairs; U1 0.5: pin order vs J13: 23 twisted air-wire pairs

### CG3 congestion · severity 0.951
- region [-468.5, -624.8, -68.5, -224.8]
- nets: GPIO_PC15, GPIO_PF10, GPIO_PC14, +3V3, GPIO_PE4, GPIO_PB9, GPIO_PD7, GPIO_PF9 …
- detail: source=routed, peak_util=1.32, mean_util=0.9, cells=21, overflow=6.24, nets_through=22, vias_in_region=22
- blame: U1 (fixed) 0.547: body covers 51% of region; nets through region: GPIO_PC15, GPIO_PF10, GPIO_PC14, +3V3…; J12 (fixed) 0.308: body covers 3% of region; nets through region: GPIO_PC15, GPIO_PF10, GPIO_PC14, +3V3…; C6 (fixed) 0.025: body covers 5% of region; nets through region: +3V3; R3 (fixed) 0.016: body covers 3% of region; R38 (fixed) 0.016: nets through region: +3V3, I2C_SDA

### CG4 congestion · severity 0.841
- region [-918.5, -624.8, -568.5, -374.8]
- nets: JNTRST, GPIO_PE1, GPIO_PE0, GPIO_PD7, UART_CTS_MCU, +3V3, I2C_SCL, BOOT0 …
- detail: source=routed, peak_util=1.35, mean_util=0.84, cells=11, overflow=2.62, nets_through=12, vias_in_region=10
- blame: U1 (fixed) 0.3: nets through region: JNTRST, GPIO_PE1, GPIO_PE0, GPIO_PD7…; J12 (fixed) 0.236: body covers 14% of region; nets through region: GPIO_PE1, GPIO_PE0, GPIO_PD7, +3V3…; J2 (fixed) 0.164: body covers 20% of region; nets through region: JNTRST; R6 (fixed) 0.067: body covers 1% of region; nets through region: JNTRST, +3V3; R38 (fixed) 0.037: body covers 5% of region; nets through region: +3V3, I2C_SDA

### CG5 congestion · severity 0.814
- region [181.5, -574.8, 331.5, -224.8]
- nets: SPI_CS0_MCU, +3V3, SPI_SCK_MCU, GPIO_PA3, GPIO_PF2, SPI_MOSI_MCU, GPIO_PA1, GPIO_PD2 …
- detail: source=routed, peak_util=1.0, mean_util=0.86, cells=11, overflow=2.81, nets_through=13, vias_in_region=11
- blame: U1 (fixed) 0.479: body covers 32% of region; nets through region: SPI_CS0_MCU, +3V3, SPI_SCK_MCU, GPIO_PA3…; J13 (fixed) 0.14: nets through region: +3V3, GPIO_PA3, GPIO_PF2, GPIO_PA1…; R31 (fixed) 0.074: body covers 4% of region; nets through region: SPI_CS0_MCU; R28 (fixed) 0.061: body covers 4% of region; nets through region: SPI_SCK_MCU; C10 (fixed) 0.049: body covers 10% of region

### DT1 detour · severity 0.7
- region [-1038.0, -98.4, 226.4, 105.0]
- nets: GPIO_PE8
- detail: source=routed, routed_mm=92.9, ideal_mm=32.5, ratio=2.86
- blame: J11 0.5: endpoint of GPIO_PE8; U1 0.5: endpoint of GPIO_PE8

### DT2 detour · severity 0.7
- region [-1088.0, -745.0, -383.9, -39.4]
- nets: GPIO_PD2
- detail: source=routed, routed_mm=81.5, ideal_mm=25.3, ratio=3.22
- blame: J12 0.5: endpoint of GPIO_PD2; U1 0.5: endpoint of GPIO_PD2

### DT3 detour · severity 0.7
- region [-1238.0, -216.5, 226.4, 205.0]
- nets: GPIO_PB1
- detail: source=routed, routed_mm=90.8, ideal_mm=38.7, ratio=2.34
- blame: J11 0.5: endpoint of GPIO_PB1; U1 0.5: endpoint of GPIO_PB1

### DT4 detour · severity 0.7
- region [-1338.0, -255.9, 226.4, 205.0]
- nets: GPIO_PC5
- detail: source=routed, routed_mm=88.7, ideal_mm=41.4, ratio=2.14
- blame: J11 0.5: endpoint of GPIO_PC5; U1 0.5: endpoint of GPIO_PC5

… 33 more issues in report.json

## Proposed rules (51; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-568.5, -174.8, 31.5, 225.2] ≥492 mil (10 nets); R2 [-468.5, -624.8, -68.5, -224.8] ≥264 mil (10 nets); R3 [-68.5, -674.8, 131.5, -324.8] ≥156 mil (10 nets); R4 [181.5, -574.8, 331.5, -224.8] ≥156 mil (10 nets); R5 [-918.5, -624.8, -568.5, -374.8] ≥144 mil (10 nets); R6 [31.5, 125.2, 881.5, 325.2] ≥168 mil (10 nets); R7 [-1418.5, 525.2, -1168.5, 725.2] ≥96 mil (8 nets); R8 [-968.5, 175.2, -468.5, 275.2] ≥72 mil (6 nets)
- keepout: R9 J11:N band [-1388.0, 238.5, -588.0, 388.5]; R10 J11:S band [-1388.0, -78.5, -588.0, 71.5]; R11 J12:S band [-1238.0, -928.5, -438.0, -778.5]; R12 J12:N band [-1238.0, -611.5, -438.0, -461.5]; R13 J13:N band [262.0, -661.5, 1062.0, -511.5]
- near (36): R14 C11→U1.6≤120, R15 C9→U1.36≤120, R16 C7→U1.37≤120, R17 C13→U3.5≤120, R18 C15→U2.6≤120, R19 C14→U2.7≤120, R20 C22→U6.6≤120, R21 C23→U6.6≤120, R22 C20→U6.2≤120, R23 C25→U7.6≤120, R24 C27→U8.5≤120, R25 C29→U9.7≤120, R26 C28→U9.7≤120, R27 Y1→U1.6≤250, R28 C1→Y1.*≤150, R29 C1→Y1.*≤150, R30 C11→Y1.*≤150, R31 C11→Y1.*≤150, R32 C17→Y1.*≤150, R33 C17→Y1.*≤150 …
- diff_pair: R50 CAN_H/CAN_L, R51 USB_DP/USB_DM
