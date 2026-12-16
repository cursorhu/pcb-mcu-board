# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- routing: 2537.5 mm, **194 vias** (136 signal, 58 plane fan-out, 0 stitching), unrouted **16**, dangling 0, detour p50/p90 1.25/2.13, copper util peak 1.54
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 108.2 mm (critical 8.3), split crossings 0 (critical 0), slot crossings 91, layer changes without return path **1**/4, stubs 0 (0 mm), via stubs 5, diff layer mismatch 9.8 mm

## Issues (unrouted 16, congestion 7, crossing 4, pin_escape 6, detour 12, si_reference 39, decap_loop 6, si_return_path 1, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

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
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR4 unrouted · severity 1.0
- region [-379.8, 33.7, -279.8, 133.7]
- nets: SYS_FAULT_N
- detail: from=R18.1, to=U1.61, gap_mm=20.11
- blame: R18 0.5: R18.1 not connected; U1 0.5: U1.61 not connected

### UR5 unrouted · severity 1.0
- region [-741.0, -72.7, -641.0, 27.4]
- nets: SYS_FAULT_N
- detail: from=R18.1, to=U5.4, gap_mm=1.9
- blame: R18 0.5: R18.1 not connected; U5 0.5: U5.4 not connected

### UR6 unrouted · severity 1.0
- region [-492.9, -173.1, -392.9, -73.1]
- nets: UART_TX_MCU
- detail: from=R33.1, to=U1.87, gap_mm=7.72
- blame: R33 0.5: R33.1 not connected; U1 0.5: U1.87 not connected

### UR7 unrouted · severity 1.0
- region [-695.0, -385.8, -595.0, -285.8]
- nets: UART_RTS
- detail: from=R35.2, to=J13.9, gap_mm=14.01
- blame: R35 0.5: R35.2 not connected; J13 0.5: J13.9 not connected

### UR8 unrouted · severity 1.0
- region [-419.1, -212.4, -319.1, -112.4]
- nets: UART_RTS_MCU
- detail: from=R35.1, to=U1.86, gap_mm=7.04
- blame: R35 0.5: R35.1 not connected; U1 0.5: U1.86 not connected

### UR9 unrouted · severity 1.0
- region [-552.5, 143.5, -452.6, 243.5]
- nets: GPIO_PB9
- detail: from=U1.96, to=J11.30, gap_mm=24.02
- blame: U1 0.5: U1.96 not connected; J11 0.5: J11.30 not connected

### UR10 unrouted · severity 1.0
- region [6.0, 148.8, 106.0, 248.8]
- nets: CAN_TX
- detail: from=U1.83, to=U8.1, gap_mm=20.48
- blame: U1 0.5: U1.83 not connected; U8 0.5: U8.1 not connected

### UR11 unrouted · severity 1.0
- region [81.0, 158.7, 181.0, 258.7]
- nets: CAN_RX
- detail: from=U1.82, to=U8.4, gap_mm=23.76
- blame: U1 0.5: U1.82 not connected; U8 0.5: U8.4 not connected

### UR12 unrouted · severity 1.0
- region [-338.6, 424.8, -238.6, 524.8]
- nets: GPIO_PA11
- detail: from=U1.72, to=J11.23, gap_mm=13.83
- blame: U1 0.5: U1.72 not connected; J11 0.5: J11.23 not connected

… 87 more issues in report.json

## Proposed rules (28; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-134.3, -637.4, 565.7, 62.6] ≥504 mil (10 nets); R3 [-384.3, 12.6, 15.7, 512.6] ≥264 mil (10 nets); R4 [65.7, 12.6, 465.7, 462.6] ≥312 mil (10 nets); R5 [-734.3, 112.6, -384.3, 462.6] ≥156 mil (10 nets); R6 [-434.3, -537.4, -134.3, -337.4] ≥192 mil (10 nets); R7 [-484.3, -337.4, -284.3, 212.6] ≥492 mil (10 nets); R8 [-634.3, -387.4, -434.3, -287.4] ≥240 mil (10 nets)
- keepout: R9 J3:E band [-699.8, 228.8, -549.8, 503.6]; R10 U1:W band [-478.8, -324.8, -328.8, 167.3]; R11 U1:N band [-246.0, 250.1, 246.0, 400.1]; R12 U1:E band [328.8, -324.8, 478.8, 167.3]; R13 J11:S band [-650.0, 437.8, 650.0, 587.8]; R14 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R15 C13→U5.1≤120, R16 C19→U5.6≤120, R17 C18→U5.1≤120, R18 C16→U2.6≤120, R19 C17→U4.8≤120, R20 C22→U6.6≤120, R21 C20→U6.2≤120, R22 C23→U6.6≤120, R23 C25→U7.6≤120, R24 C24→U7.1≤120, R25 C29→U9.7≤120, R26 C28→U9.7≤120
- diff_pair: R27 CAN_H/CAN_L, R28 USB_DP/USB_DM
