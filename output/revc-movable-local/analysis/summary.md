# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 3003.7 mm, **222 vias** (162 signal, 60 plane fan-out, 0 stitching), unrouted **15**, dangling 0, detour p50/p90 1.41/2.47, copper util peak 2.46
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 157.3 mm (critical 39.9), split crossings 0 (critical 0), slot crossings 107, layer changes without return path **4**/8, stubs 0 (0 mm), via stubs 3, diff layer mismatch 9.6 mm

## Issues (unrouted 15, si_reference 40, congestion 6, crossing 4, pin_escape 6, detour 12, si_return_path 2, decap_loop 6, plane_net_traces 1, si_diffpair 2, si_via_stub 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR2 unrouted · severity 1.0
- region [-572.1, -128.8, -472.1, -28.8]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=R14.1, gap_mm=22.48
- blame: JP1 0.5: JP1.1 not connected; R14 0.5: R14.1 not connected

### UR3 unrouted · severity 1.0
- region [-584.9, -157.2, -484.9, -57.2]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=U2.11, gap_mm=20.89
- blame: JP1 0.5: JP1.1 not connected; U2 0.5: U2.11 not connected

### UR4 unrouted · severity 1.0
- region [-215.3, 317.1, -115.3, 417.1]
- nets: BOOT0
- detail: from=SW2.4, to=SW2.3, gap_mm=4.2
- blame: SW2 0.5: SW2.4 not connected; SW2 0.5: SW2.3 not connected

### UR5 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR6 unrouted · severity 1.0
- region [-242.9, 169.0, -142.9, 269.0]
- nets: MCU_CON_TX
- detail: from=U4.5, to=U1.70, gap_mm=2.83
- blame: U4 0.5: U4.5 not connected; U1 0.5: U1.70 not connected

### UR7 unrouted · severity 1.0
- region [324.0, -232.1, 424.0, -132.1]
- nets: SPI_SCK_MCU
- detail: from=R28.1, to=U1.27, gap_mm=6.73
- blame: R28 0.5: R28.1 not connected; U1 0.5: U1.27 not connected

### UR8 unrouted · severity 1.0
- region [-695.0, -385.8, -595.0, -285.8]
- nets: UART_RTS
- detail: from=R35.2, to=J13.9, gap_mm=14.01
- blame: R35 0.5: R35.2 not connected; J13 0.5: J13.9 not connected

### UR9 unrouted · severity 1.0
- region [-419.1, -212.4, -319.1, -112.4]
- nets: UART_RTS_MCU
- detail: from=R35.1, to=U1.86, gap_mm=7.04
- blame: R35 0.5: R35.1 not connected; U1 0.5: U1.86 not connected

### UR10 unrouted · severity 1.0
- region [-502.8, -266.5, -402.8, -166.5]
- nets: I2C_SCL
- detail: from=R37.2, to=U1.93, gap_mm=7.76
- blame: R37 0.5: R37.2 not connected; U1 0.5: U1.93 not connected

### UR11 unrouted · severity 1.0
- region [-338.6, 424.8, -238.6, 524.8]
- nets: GPIO_PA11
- detail: from=U1.72, to=J11.23, gap_mm=13.83
- blame: U1 0.5: U1.72 not connected; J11 0.5: J11.23 not connected

### UR12 unrouted · severity 1.0
- region [252.6, 351.0, 352.6, 451.0]
- nets: GPIO_PE15
- detail: from=U1.46, to=J11.9, gap_mm=16.37
- blame: U1 0.5: U1.46 not connected; J11 0.5: J11.9 not connected

… 86 more issues in report.json

## Proposed rules (27; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [15.7, -537.4, 465.7, 112.6] ≥444 mil (10 nets); R3 [-734.3, 12.6, 165.7, 662.6] ≥396 mil (10 nets); R4 [-534.3, -587.4, 15.7, -37.4] ≥252 mil (10 nets); R5 [-934.3, -387.4, -534.3, 312.6] ≥276 mil (10 nets); R6 [-584.3, -337.4, -234.3, 212.6] ≥444 mil (10 nets); R7 [115.7, -37.4, 465.7, 312.6] ≥348 mil (10 nets)
- keepout: R8 J3:E band [-699.8, 228.8, -549.8, 503.6]; R9 U1:W band [-478.8, -324.8, -328.8, 167.3]; R10 U1:N band [-246.0, 250.1, 246.0, 400.1]; R11 U1:E band [328.8, -324.8, 478.8, 167.3]; R12 J11:S band [-650.0, 437.8, 650.0, 587.8]; R13 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R14 C13→U5.1≤120, R15 C19→U5.6≤120, R16 C18→U5.1≤120, R17 C16→U2.6≤120, R18 C17→U4.8≤120, R19 C22→U6.6≤120, R20 C20→U6.2≤120, R21 C23→U6.6≤120, R22 C25→U7.6≤120, R23 C24→U7.1≤120, R24 C29→U9.7≤120, R25 C28→U9.7≤120
- diff_pair: R26 CAN_H/CAN_L, R27 USB_DP/USB_DM
