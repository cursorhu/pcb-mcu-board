# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2810.6 mm, **207 vias** (150 signal, 57 plane fan-out, 0 stitching), unrouted **16**, dangling 0, detour p50/p90 1.29/2.53, copper util peak 1.84
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 121.0 mm (critical 6.0), split crossings 0 (critical 0), slot crossings 119, layer changes without return path **1**/6, stubs 0 (0 mm), via stubs 5, diff layer mismatch 10.0 mm

## Issues (unrouted 16, congestion 3, crossing 4, pin_escape 6, detour 12, decap_loop 6, si_return_path 1, si_reference 37, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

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
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR4 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR5 unrouted · severity 1.0
- region [-798.4, -257.0, -698.4, -157.0]
- nets: UART_TX
- detail: from=R33.2, to=J13.7, gap_mm=9.42
- blame: R33 0.5: R33.2 not connected; J13 0.5: J13.7 not connected

### UR6 unrouted · severity 1.0
- region [-689.4, -389.9, -589.4, -289.9]
- nets: UART_RX
- detail: from=R34.2, to=J13.8, gap_mm=9.38
- blame: R34 0.5: R34.2 not connected; J13 0.5: J13.8 not connected

### UR7 unrouted · severity 1.0
- region [-433.9, -315.8, -333.9, -215.8]
- nets: UART_RX_MCU
- detail: from=R34.1, to=U1.88, gap_mm=10.31
- blame: R34 0.5: R34.1 not connected; U1 0.5: U1.88 not connected

### UR8 unrouted · severity 1.0
- region [-695.0, -385.8, -595.0, -285.8]
- nets: UART_RTS
- detail: from=R35.2, to=J13.9, gap_mm=14.01
- blame: R35 0.5: R35.2 not connected; J13 0.5: J13.9 not connected

### UR9 unrouted · severity 1.0
- region [-468.3, -305.9, -368.3, -205.9]
- nets: I2C_SDA
- detail: from=R38.2, to=U1.94, gap_mm=6.48
- blame: R38 0.5: R38.2 not connected; U1 0.5: U1.94 not connected

### UR10 unrouted · severity 1.0
- region [-723.8, -450.5, -623.8, -350.5]
- nets: I2C_SDA
- detail: from=R38.2, to=J13.12, gap_mm=8.44
- blame: R38 0.5: R38.2 not connected; J13 0.5: J13.12 not connected

### UR11 unrouted · severity 1.0
- region [-452.6, 212.4, -352.6, 312.4]
- nets: GPIO_PD7
- detail: from=U1.89, to=J11.26, gap_mm=18.99
- blame: U1 0.5: U1.89 not connected; J11 0.5: J11.26 not connected

### UR12 unrouted · severity 1.0
- region [-402.6, 261.6, -302.6, 361.6]
- nets: GPIO_PD2
- detail: from=U1.84, to=J11.24, gap_mm=16.01
- blame: U1 0.5: U1.84 not connected; J11 0.5: J11.24 not connected

… 81 more issues in report.json

## Proposed rules (24; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-684.3, -537.4, 465.7, 562.6] ≥924 mil (10 nets); R3 [365.7, -287.4, 615.7, 62.6] ≥168 mil (10 nets); R4 [-884.3, -137.4, -534.3, 162.6] ≥144 mil (10 nets)
- keepout: R5 J3:E band [-699.8, 228.8, -549.8, 503.6]; R6 U1:W band [-478.8, -324.8, -328.8, 167.3]; R7 U1:N band [-246.0, 250.1, 246.0, 400.1]; R8 U1:E band [328.8, -324.8, 478.8, 167.3]; R9 J11:S band [-650.0, 437.8, 650.0, 587.8]; R10 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R11 C13→U5.1≤120, R12 C19→U5.6≤120, R13 C18→U5.1≤120, R14 C16→U2.6≤120, R15 C17→U4.8≤120, R16 C22→U6.6≤120, R17 C20→U6.2≤120, R18 C23→U6.6≤120, R19 C25→U7.6≤120, R20 C24→U7.1≤120, R21 C29→U9.7≤120, R22 C28→U9.7≤120
- diff_pair: R23 CAN_H/CAN_L, R24 USB_DP/USB_DM
