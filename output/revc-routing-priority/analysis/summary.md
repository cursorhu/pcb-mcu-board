# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2875.1 mm, **211 vias** (154 signal, 57 plane fan-out, 0 stitching), unrouted **9**, dangling 0, detour p50/p90 1.32/2.33, copper util peak 1.84
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 126.7 mm (critical 6.1), split crossings 0 (critical 0), slot crossings 129, layer changes without return path **1**/6, stubs 0 (0 mm), via stubs 5, diff layer mismatch 10.0 mm

## Issues (unrouted 9, congestion 6, crossing 4, pin_escape 6, detour 12, si_reference 36, decap_loop 6, si_return_path 1, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-649.4, 148.8, -549.4, 248.8]
- nets: USB_3V3
- detail: from=C15.1, to=C16.1, gap_mm=3.3
- blame: C15 0.5: C15.1 not connected; C16 0.5: C16.1 not connected

### UR2 unrouted · severity 1.0
- region [-417.1, 347.7, -317.1, 447.7]
- nets: USB_RST_N
- detail: from=R13.2, to=U2.9, gap_mm=6.86
- blame: R13 0.5: R13.2 not connected; U2 0.5: U2.9 not connected

### UR3 unrouted · severity 1.0
- region [-371.9, 70.1, -271.9, 170.1]
- nets: SYS_FAULT_N
- detail: from=U5.4, to=U1.61, gap_mm=19.13
- blame: U5 0.5: U5.4 not connected; U1 0.5: U1.61 not connected

### UR4 unrouted · severity 1.0
- region [-433.9, -315.8, -333.9, -215.8]
- nets: UART_RX_MCU
- detail: from=R34.1, to=U1.88, gap_mm=10.31
- blame: R34 0.5: R34.1 not connected; U1 0.5: U1.88 not connected

### UR5 unrouted · severity 1.0
- region [-695.0, -385.8, -595.0, -285.8]
- nets: UART_RTS
- detail: from=R35.2, to=J13.9, gap_mm=14.01
- blame: R35 0.5: R35.2 not connected; J13 0.5: J13.9 not connected

### UR6 unrouted · severity 1.0
- region [-452.6, 212.4, -352.6, 312.4]
- nets: GPIO_PD7
- detail: from=U1.89, to=J11.26, gap_mm=18.99
- blame: U1 0.5: U1.89 not connected; J11 0.5: J11.26 not connected

### UR7 unrouted · severity 1.0
- region [6.0, 148.8, 106.0, 248.8]
- nets: CAN_TX
- detail: from=U1.83, to=U8.1, gap_mm=20.48
- blame: U1 0.5: U1.83 not connected; U8 0.5: U8.1 not connected

### UR8 unrouted · severity 1.0
- region [352.6, 251.8, 452.6, 351.8]
- nets: GPIO_PE10
- detail: from=U1.41, to=J11.6, gap_mm=17.06
- blame: U1 0.5: U1.41 not connected; J11 0.5: J11.6 not connected

### UR9 unrouted · severity 1.0
- region [402.6, -469.9, 502.6, -369.9]
- nets: GPIO_PC5
- detail: from=U1.31, to=J12.28, gap_mm=12.76
- blame: U1 0.5: U1.31 not connected; J12 0.5: J12.28 not connected

### CG1 congestion · severity 1.0
- region [-384.3, -537.4, 465.7, 512.6]
- nets: +3V3, GND, NRST, MCU_CON_RX, +5V_SYS, DUT_FAULT_N, GPIO_PA11, BOOT0 …
- detail: source=routed, peak_util=1.8, mean_util=0.89, cells=105, overflow=30.16, nets_through=70, vias_in_region=80
- blame: U1 (fixed) 0.321: body covers 50% of region; nets through region: +3V3, GND, NRST, MCU_CON_RX…; U4 (fixed) 0.049: body covers 2% of region; nets through region: +3V3, GND, MCU_CON_RX, MCU_CON_TX; U7 (fixed) 0.039: body covers 2% of region; nets through region: GND, +5V_SYS, DUT_FAULT_N, DUT_EN; J11 (fixed) 0.038: nets through region: +3V3, GND, GPIO_PA11, GPIO_PE7; SW2 (fixed) 0.028: body covers 3% of region; nets through region: +3V3, BOOT0

### XB1 crossing · severity 1.0
- region [-700.0, -157.5, 600.0, 723.2]
- nets: GPIO_PA12, GPIO_PB10, GPIO_PB11, GPIO_PB14, GPIO_PB15, GPIO_PB2, GPIO_PC10, GPIO_PC11 …
- detail: twisted_pairs=22, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 22 twisted air-wire pairs; U1 0.5: pin order vs J11: 22 twisted air-wire pairs

### XB2 crossing · severity 1.0
- region [-400.0, -723.2, 700.0, -137.8]
- nets: GPIO_PA0, GPIO_PA1, GPIO_PA2, GPIO_PA3, GPIO_PB0, GPIO_PB1, GPIO_PC14, GPIO_PC15 …
- detail: twisted_pairs=18, bundle=['J12', 'U1']
- blame: J12 0.5: pin order vs U1: 18 twisted air-wire pairs; U1 0.5: pin order vs J12: 18 twisted air-wire pairs

… 76 more issues in report.json

## Proposed rules (27; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-384.3, -537.4, 465.7, 512.6] ≥840 mil (10 nets); R3 [365.7, -287.4, 615.7, 62.6] ≥168 mil (10 nets); R4 [-684.3, 62.6, -384.3, 462.6] ≥156 mil (10 nets); R5 [-884.3, -137.4, -534.3, 162.6] ≥132 mil (10 nets); R6 [-734.3, -537.4, -334.3, -187.4] ≥204 mil (10 nets); R7 [-584.3, -337.4, -234.3, 212.6] ≥444 mil (10 nets)
- keepout: R8 J3:E band [-699.8, 228.8, -549.8, 503.6]; R9 U1:W band [-478.8, -324.8, -328.8, 167.3]; R10 U1:N band [-246.0, 250.1, 246.0, 400.1]; R11 U1:E band [328.8, -324.8, 478.8, 167.3]; R12 J11:S band [-650.0, 437.8, 650.0, 587.8]; R13 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R14 C13→U5.1≤120, R15 C19→U5.6≤120, R16 C18→U5.1≤120, R17 C16→U2.6≤120, R18 C17→U4.8≤120, R19 C22→U6.6≤120, R20 C20→U6.2≤120, R21 C23→U6.6≤120, R22 C25→U7.6≤120, R23 C24→U7.1≤120, R24 C29→U9.7≤120, R25 C28→U9.7≤120
- diff_pair: R26 CAN_H/CAN_L, R27 USB_DP/USB_DM
