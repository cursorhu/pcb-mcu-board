# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2982.4 mm, **210 vias** (157 signal, 53 plane fan-out, 0 stitching), unrouted **12**, dangling 0, detour p50/p90 1.47/2.43, copper util peak 1.99
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 155.6 mm (critical 40.3), split crossings 0 (critical 0), slot crossings 110, layer changes without return path **5**/11, stubs 0 (0 mm), via stubs 10, diff layer mismatch 9.4 mm

## Issues (unrouted 12, si_reference 36, congestion 8, crossing 4, pin_escape 6, detour 12, si_return_path 4, decap_loop 6, si_via_stub 3, plane_net_traces 1, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR2 unrouted · severity 1.0
- region [-417.1, 347.7, -317.1, 447.7]
- nets: USB_RST_N
- detail: from=R13.2, to=U2.9, gap_mm=6.86
- blame: R13 0.5: R13.2 not connected; U2 0.5: U2.9 not connected

### UR3 unrouted · severity 1.0
- region [-492.9, -173.1, -392.9, -73.1]
- nets: UART_TX_MCU
- detail: from=R33.1, to=U1.87, gap_mm=7.72
- blame: R33 0.5: R33.1 not connected; U1 0.5: U1.87 not connected

### UR4 unrouted · severity 1.0
- region [-419.1, -212.4, -319.1, -112.4]
- nets: UART_RTS_MCU
- detail: from=R35.1, to=U1.86, gap_mm=7.04
- blame: R35 0.5: R35.1 not connected; U1 0.5: U1.86 not connected

### UR5 unrouted · severity 1.0
- region [-502.8, -266.5, -402.8, -166.5]
- nets: I2C_SCL
- detail: from=R37.2, to=U1.93, gap_mm=7.76
- blame: R37 0.5: R37.2 not connected; U1 0.5: U1.93 not connected

### UR6 unrouted · severity 1.0
- region [-468.3, -305.9, -368.3, -205.9]
- nets: I2C_SDA
- detail: from=R38.2, to=U1.94, gap_mm=6.48
- blame: R38 0.5: R38.2 not connected; U1 0.5: U1.94 not connected

### UR7 unrouted · severity 1.0
- region [-338.6, 424.8, -238.6, 524.8]
- nets: GPIO_PA11
- detail: from=U1.72, to=J11.23, gap_mm=13.83
- blame: U1 0.5: U1.72 not connected; J11 0.5: J11.23 not connected

### UR8 unrouted · severity 1.0
- region [-179.6, 424.8, -79.6, 524.8]
- nets: GPIO_PC7
- detail: from=U1.66, to=J11.19, gap_mm=13.12
- blame: U1 0.5: U1.66 not connected; J11 0.5: J11.19 not connected

### UR9 unrouted · severity 1.0
- region [302.6, 341.2, 402.6, 441.2]
- nets: GPIO_PE14
- detail: from=U1.45, to=J11.7, gap_mm=17.04
- blame: U1 0.5: U1.45 not connected; J11 0.5: J11.7 not connected

### UR10 unrouted · severity 1.0
- region [352.6, 251.8, 452.6, 351.8]
- nets: GPIO_PE10
- detail: from=U1.41, to=J11.6, gap_mm=17.06
- blame: U1 0.5: U1.41 not connected; J11 0.5: J11.6 not connected

### UR11 unrouted · severity 1.0
- region [202.6, 182.9, 302.6, 282.9]
- nets: GPIO_PB2
- detail: from=U1.34, to=J11.12, gap_mm=20.01
- blame: U1 0.5: U1.34 not connected; J11 0.5: J11.12 not connected

### UR12 unrouted · severity 1.0
- region [302.6, -460.1, 402.6, -360.1]
- nets: GPIO_PB0
- detail: from=U1.32, to=J12.24, gap_mm=11.09
- blame: U1 0.5: U1.32 not connected; J12 0.5: J12.24 not connected

… 84 more issues in report.json

## Proposed rules (29; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-734.3, -187.4, -34.3, 562.6] ≥480 mil (10 nets); R3 [-784.3, -687.4, -184.3, -187.4] ≥252 mil (10 nets); R4 [15.7, -587.4, 465.7, -237.4] ≥336 mil (10 nets); R5 [365.7, -587.4, 615.7, -337.4] ≥156 mil (10 nets); R6 [365.7, -237.4, 565.7, 162.6] ≥180 mil (10 nets); R7 [115.7, -37.4, 465.7, 312.6] ≥348 mil (10 nets); R8 [165.7, -337.4, 515.7, -87.4] ≥228 mil (10 nets); R9 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R10 J3:E band [-699.8, 228.8, -549.8, 503.6]; R11 U1:W band [-478.8, -324.8, -328.8, 167.3]; R12 U1:N band [-246.0, 250.1, 246.0, 400.1]; R13 U1:E band [328.8, -324.8, 478.8, 167.3]; R14 J11:S band [-650.0, 437.8, 650.0, 587.8]; R15 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R16 C13→U5.1≤120, R17 C19→U5.6≤120, R18 C18→U5.1≤120, R19 C16→U2.6≤120, R20 C17→U4.8≤120, R21 C22→U6.6≤120, R22 C20→U6.2≤120, R23 C23→U6.6≤120, R24 C25→U7.6≤120, R25 C24→U7.1≤120, R26 C29→U9.7≤120, R27 C28→U9.7≤120
- diff_pair: R28 CAN_H/CAN_L, R29 USB_DP/USB_DM
