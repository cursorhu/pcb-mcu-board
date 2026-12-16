# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2911.1 mm, **212 vias** (155 signal, 57 plane fan-out, 0 stitching), unrouted **10**, dangling 0, detour p50/p90 1.3/2.31, copper util peak 1.84
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 127.4 mm (critical 6.0), split crossings 0 (critical 0), slot crossings 125, layer changes without return path **1**/6, stubs 0 (0 mm), via stubs 5, diff layer mismatch 10.0 mm

## Issues (unrouted 10, congestion 3, crossing 4, pin_escape 6, detour 12, decap_loop 6, si_return_path 1, si_reference 37, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-649.4, 148.8, -549.4, 248.8]
- nets: USB_3V3
- detail: from=C15.1, to=C16.1, gap_mm=3.3
- blame: C15 0.5: C15.1 not connected; C16 0.5: C16.1 not connected

### UR2 unrouted · severity 1.0
- region [-474.3, 375.2, -374.3, 475.2]
- nets: USB_3V3
- detail: from=U2.6, to=R13.1, gap_mm=5.6
- blame: U2 0.5: U2.6 not connected; R13 0.5: R13.1 not connected

### UR3 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR4 unrouted · severity 1.0
- region [-492.9, -173.1, -392.9, -73.1]
- nets: UART_TX_MCU
- detail: from=R33.1, to=U1.87, gap_mm=7.72
- blame: R33 0.5: R33.1 not connected; U1 0.5: U1.87 not connected

### UR5 unrouted · severity 1.0
- region [-689.4, -389.9, -589.4, -289.9]
- nets: UART_RX
- detail: from=R34.2, to=J13.8, gap_mm=9.38
- blame: R34 0.5: R34.2 not connected; J13 0.5: J13.8 not connected

### UR6 unrouted · severity 1.0
- region [-402.6, 261.6, -302.6, 361.6]
- nets: GPIO_PD2
- detail: from=U1.84, to=J11.24, gap_mm=16.01
- blame: U1 0.5: U1.84 not connected; J11 0.5: J11.24 not connected

### UR7 unrouted · severity 1.0
- region [81.0, 158.7, 181.0, 258.7]
- nets: CAN_RX
- detail: from=U1.82, to=U8.4, gap_mm=23.76
- blame: U1 0.5: U1.82 not connected; U8 0.5: U8.4 not connected

### UR8 unrouted · severity 1.0
- region [-252.8, 156.2, -152.8, 256.2]
- nets: MCU_CON_RX
- detail: from=U1.71, to=U4.6, gap_mm=2.52
- blame: U1 0.5: U1.71 not connected; U4 0.5: U4.6 not connected

### UR9 unrouted · severity 1.0
- region [352.6, 251.8, 452.6, 351.8]
- nets: GPIO_PE10
- detail: from=U1.41, to=J11.6, gap_mm=17.06
- blame: U1 0.5: U1.41 not connected; J11 0.5: J11.6 not connected

### UR10 unrouted · severity 1.0
- region [402.6, -469.9, 502.6, -369.9]
- nets: GPIO_PC5
- detail: from=U1.31, to=J12.28, gap_mm=12.76
- blame: U1 0.5: U1.31 not connected; J12 0.5: J12.28 not connected

### CG1 congestion · severity 1.0
- region [-684.3, -537.4, 465.7, 562.6]
- nets: +3V3, GND, +5V_SYS, NRST, GPIO_PA11, DUT_FAULT_N, BOOT0, DUT_EN …
- detail: source=routed, peak_util=1.73, mean_util=0.88, cells=125, overflow=34.57, nets_through=78, vias_in_region=99
- blame: U1 (fixed) 0.268: body covers 35% of region; nets through region: +3V3, GND, NRST, GPIO_PA11…; J11 (fixed) 0.072: nets through region: +3V3, GND, GPIO_PA11, GPIO_PC10…; J1 (fixed) 0.039: body covers 6% of region; nets through region: +3V3, GND, NRST; U7 (fixed) 0.038: body covers 2% of region; nets through region: GND, +5V_SYS, DUT_FAULT_N, DUT_EN; SW2 (fixed) 0.024: body covers 2% of region; nets through region: +3V3, BOOT0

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

### PE1 pin_escape · severity 1.0
- region [-246.0, 250.1, 246.0, 400.1]
- detail: part=U1, side=N, pins=25, signal_escapes=23, plane_pins=2, blocked_frac=0.42, pressure=0.97
- blame: SW1 (fixed) 1.0: unrelated part inside U1 N escape band

### PE2 pin_escape · severity 1.0
- region [328.8, -324.8, 478.8, 167.3]
- detail: part=U1, side=E, pins=25, signal_escapes=23, plane_pins=2, blocked_frac=0.64, pressure=1.57
- blame: C29 (fixed) 0.333: unrelated part inside U1 E escape band; JP3 (fixed) 0.333: unrelated part inside U1 E escape band; R27 (fixed) 0.333: unrelated part inside U1 E escape band

… 72 more issues in report.json

## Proposed rules (24; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-684.3, -537.4, 465.7, 562.6] ≥936 mil (10 nets); R3 [365.7, -287.4, 615.7, 62.6] ≥168 mil (10 nets); R4 [-884.3, -137.4, -534.3, 162.6] ≥144 mil (10 nets)
- keepout: R5 J3:E band [-699.8, 228.8, -549.8, 503.6]; R6 U1:W band [-478.8, -324.8, -328.8, 167.3]; R7 U1:N band [-246.0, 250.1, 246.0, 400.1]; R8 U1:E band [328.8, -324.8, 478.8, 167.3]; R9 J11:S band [-650.0, 437.8, 650.0, 587.8]; R10 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R11 C13→U5.1≤120, R12 C19→U5.6≤120, R13 C18→U5.1≤120, R14 C16→U2.6≤120, R15 C17→U4.8≤120, R16 C22→U6.6≤120, R17 C20→U6.2≤120, R18 C23→U6.6≤120, R19 C25→U7.6≤120, R20 C24→U7.1≤120, R21 C29→U9.7≤120, R22 C28→U9.7≤120
- diff_pair: R23 CAN_H/CAN_L, R24 USB_DP/USB_DM
