# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 104 parts, 126 routed nets, air-wire crossings **1165**, MST 4328.2 mm, RUDY peak 1.69 / overflow 2.66
- global route (estimate): 5118.1 mm, **83 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- decaps: 13/28 beyond limit, median 2.88 mm, max 8.16 mm · crystal max 8.65 mm · diff pairs 2, worst skew 0.0 mm

## Issues (crossing 5, congestion 5, crystal 1, decap_loop 7)

### XB1 crossing · severity 1.0
- region [-1857.6, -1946.8, 226.4, 187.0]
- nets: GPIO_PB0, GPIO_PB1, GPIO_PB10, GPIO_PB11, GPIO_PB14, GPIO_PB15, GPIO_PB2, GPIO_PC4 …
- detail: twisted_pairs=141, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 141 twisted air-wire pairs; U1 0.5: pin order vs J11: 141 twisted air-wire pairs

### XB2 crossing · severity 1.0
- region [-828.0, -1946.8, -28.0, 59.1]
- nets: GPIO_PB9, GPIO_PC10, GPIO_PC11, GPIO_PC12, GPIO_PC13, GPIO_PC14, GPIO_PC15, GPIO_PD2 …
- detail: twisted_pairs=113, bundle=['J12', 'U1']
- blame: J12 0.5: pin order vs U1: 113 twisted air-wire pairs; U1 0.5: pin order vs J12: 113 twisted air-wire pairs

### XB3 crossing · severity 1.0
- region [-275.6, -1946.8, 1001.7, 187.0]
- nets: GPIO_PA0, GPIO_PA1, GPIO_PA11, GPIO_PA12, GPIO_PA2, GPIO_PA3, GPIO_PB12, GPIO_PB13 …
- detail: twisted_pairs=28, bundle=['J13', 'U1']
- blame: J13 0.5: pin order vs U1: 28 twisted air-wire pairs; U1 0.5: pin order vs J13: 28 twisted air-wire pairs

### CG1 congestion · severity 0.741
- region [81.5, -1574.8, 381.5, -224.8]
- nets: GPIO_PE11, GPIO_PE14, GPIO_PC0, GPIO_PF1, +3V3, GPIO_PC4, GPIO_PB0, SPI_CS1 …
- detail: source=global, peak_util=1.0, mean_util=0.96, cells=40, overflow=2.56, nets_through=24
- blame: U1 (fixed) 0.458: body covers 10% of region; nets through region: GPIO_PE11, GPIO_PE14, GPIO_PC0, GPIO_PF1…; J11 (fixed) 0.207: nets through region: GPIO_PE11, GPIO_PE14, +3V3, GPIO_PC4…; J13 0.193: nets through region: GPIO_PC0, GPIO_PF1, +3V3, GPIO_PA2…; J8 (fixed) 0.019: nets through region: SPI_CS1; R32 (fixed) 0.019: nets through region: SPI_CS1

### XT1 crystal · severity 0.662
- region [-203.4, -805.0, -27.4, -655.3]
- nets: +3V3, +3V3
- detail: dist_mm=8.65, limit_mm=6.35
- blame: Y1 1.0: +3V3 8.7 mm to U1.6, +3V3 7.0 mm to U1.6

### CG2 congestion · severity 0.642
- region [-668.5, -1174.8, -168.5, -374.8]
- nets: GPIO_PF10, UART_RX_MCU, UART_CTS_MCU, GPIO_PC11, +3V3, GPIO_PC15, GPIO_PE6, NRST …
- detail: source=global, peak_util=1.0, mean_util=0.97, cells=33, overflow=2.22, nets_through=24
- blame: U1 (fixed) 0.42: body covers 6% of region; nets through region: GPIO_PF10, UART_RX_MCU, UART_CTS_MCU, GPIO_PC11…; J12 0.267: nets through region: GPIO_PF10, GPIO_PC11, +3V3, GPIO_PC15…; R34 (fixed) 0.055: nets through region: UART_RX_MCU; R36 (fixed) 0.055: nets through region: UART_CTS_MCU; SW1 (fixed) 0.049: body covers 7% of region; nets through region: NRST

### XB4 crossing · severity 0.5
- region [-383.9, -19.7, 1059.3, 968.5]
- nets: CAN_RX, CAN_STB, CAN_TX
- detail: twisted_pairs=3, bundle=['U1', 'U8']
- blame: U1 0.5: pin order vs U8: 3 twisted air-wire pairs; U8 0.5: pin order vs U1: 3 twisted air-wire pairs

### CG3 congestion · severity 0.432
- region [-568.5, -324.8, -318.5, -24.8]
- nets: UART_CTS_MCU, GPIO_PC11, GPIO_PE7, UART_RX_MCU, GPIO_PE8, GPIO_PC10, SWO_JTDO, GPIO_PB1 …
- detail: source=global, peak_util=1.0, mean_util=0.99, cells=17, overflow=1.49, nets_through=25
- blame: U1 (fixed) 0.503: body covers 36% of region; nets through region: UART_CTS_MCU, GPIO_PC11, GPIO_PE7, UART_RX_MCU…; J11 (fixed) 0.142: nets through region: GPIO_PE7, GPIO_PE8, GPIO_PB1, GPIO_PE9…; J12 0.085: nets through region: GPIO_PC11, GPIO_PC10, GPIO_PD2; R5 (fixed) 0.041: body covers 9% of region; R32 (fixed) 0.041: body covers 9% of region

… 10 more issues in report.json

## Proposed rules (41; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [81.5, -1574.8, 381.5, -224.8] ≥288 mil (10 nets); R2 [-668.5, -1174.8, -168.5, -374.8] ≥288 mil (10 nets); R3 [-568.5, -324.8, -318.5, -24.8] ≥300 mil (10 nets); R4 [-1418.5, 525.2, -1168.5, 725.2] ≥96 mil (8 nets); R5 [-468.5, 25.2, -318.5, 175.2] ≥132 mil (10 nets)
- near (36): R6 C11→U1.6≤120, R7 C9→U1.36≤120, R8 C7→U1.37≤120, R9 C13→U3.5≤120, R10 C15→U2.6≤120, R11 C14→U2.7≤120, R12 C22→U6.6≤120, R13 C23→U6.6≤120, R14 C20→U6.2≤120, R15 C25→U7.6≤120, R16 C27→U8.5≤120, R17 C29→U9.7≤120, R18 C28→U9.7≤120, R19 Y1→U1.6≤250, R20 C1→Y1.*≤150, R21 C1→Y1.*≤150, R22 C11→Y1.*≤150, R23 C11→Y1.*≤150, R24 C17→Y1.*≤150, R25 C17→Y1.*≤150 …
