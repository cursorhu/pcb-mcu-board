# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2797.4 mm, **231 vias** (173 signal, 58 plane fan-out, 0 stitching), unrouted **19**, dangling 0, detour p50/p90 1.33/2.47, copper util peak 2.61
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 156.0 mm (critical 18.2), split crossings 0 (critical 0), slot crossings 130, layer changes without return path **5**/8, stubs 0 (0 mm), via stubs 4, diff layer mismatch 9.3 mm

## Issues (unrouted 19, congestion 3, crossing 4, pin_escape 6, detour 12, si_return_path 2, si_reference 46, decap_loop 6, plane_net_traces 1, si_diffpair 2, si_via_stub 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [63.2, 215.9, 163.2, 315.9]
- nets: USER_BTN
- detail: from=R8.2, to=U1.69, gap_mm=11.92
- blame: R8 0.5: R8.2 not connected; U1 0.5: U1.69 not connected

### UR2 unrouted · severity 1.0
- region [-417.1, 347.7, -317.1, 447.7]
- nets: USB_RST_N
- detail: from=R13.2, to=U2.9, gap_mm=6.86
- blame: R13 0.5: R13.2 not connected; U2 0.5: U2.9 not connected

### UR3 unrouted · severity 1.0
- region [-242.9, 169.0, -142.9, 269.0]
- nets: MCU_CON_TX
- detail: from=U4.5, to=U1.70, gap_mm=2.83
- blame: U4 0.5: U4.5 not connected; U1 0.5: U1.70 not connected

### UR4 unrouted · severity 1.0
- region [-371.9, 70.1, -271.9, 170.1]
- nets: SYS_FAULT_N
- detail: from=U5.4, to=U1.61, gap_mm=19.13
- blame: U5 0.5: U5.4 not connected; U1 0.5: U1.61 not connected

### UR5 unrouted · severity 1.0
- region [-257.0, -77.6, -157.0, 22.4]
- nets: SPI_SCK
- detail: from=R28.2, to=J13.1, gap_mm=36.08
- blame: R28 0.5: R28.2 not connected; J13 0.5: J13.1 not connected

### UR6 unrouted · severity 1.0
- region [-695.0, -385.8, -595.0, -285.8]
- nets: UART_RTS
- detail: from=R35.2, to=J13.9, gap_mm=14.01
- blame: R35 0.5: R35.2 not connected; J13 0.5: J13.9 not connected

### UR7 unrouted · severity 1.0
- region [-419.1, -212.4, -319.1, -112.4]
- nets: UART_RTS_MCU
- detail: from=R35.1, to=U1.86, gap_mm=7.04
- blame: R35 0.5: R35.1 not connected; U1 0.5: U1.86 not connected

### UR8 unrouted · severity 1.0
- region [-502.6, 291.2, -402.6, 391.2]
- nets: GPIO_PC12
- detail: from=U1.81, to=J11.28, gap_mm=16.17
- blame: U1 0.5: U1.81 not connected; J11 0.5: J11.28 not connected

### UR9 unrouted · severity 1.0
- region [-552.5, 351.0, -452.6, 451.0]
- nets: GPIO_PC11
- detail: from=U1.80, to=J11.29, gap_mm=19.2
- blame: U1 0.5: U1.80 not connected; J11 0.5: J11.29 not connected

### UR10 unrouted · severity 1.0
- region [-338.6, 424.8, -238.6, 524.8]
- nets: GPIO_PA11
- detail: from=U1.72, to=J11.23, gap_mm=13.83
- blame: U1 0.5: U1.72 not connected; J11 0.5: J11.23 not connected

### UR11 unrouted · severity 1.0
- region [-252.8, 156.2, -152.8, 256.2]
- nets: MCU_CON_RX
- detail: from=U1.71, to=U4.6, gap_mm=2.52
- blame: U1 0.5: U1.71 not connected; U4 0.5: U4.6 not connected

### UR12 unrouted · severity 1.0
- region [-179.6, 424.8, -79.6, 524.8]
- nets: GPIO_PC7
- detail: from=U1.66, to=J11.19, gap_mm=13.12
- blame: U1 0.5: U1.66 not connected; J11 0.5: J11.19 not connected

… 93 more issues in report.json

## Proposed rules (24; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-834.3, -687.4, 615.7, 212.6] ≥828 mil (10 nets); R3 [-834.3, 212.6, -584.3, 712.6] ≥180 mil (10 nets); R4 [-584.3, 112.6, -384.3, 362.6] ≥132 mil (10 nets)
- keepout: R5 J3:E band [-699.8, 228.8, -549.8, 503.6]; R6 U1:W band [-478.8, -324.8, -328.8, 167.3]; R7 U1:N band [-246.0, 250.1, 246.0, 400.1]; R8 U1:E band [328.8, -324.8, 478.8, 167.3]; R9 J11:S band [-650.0, 437.8, 650.0, 587.8]; R10 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R11 C13→U5.1≤120, R12 C19→U5.6≤120, R13 C18→U5.1≤120, R14 C16→U2.6≤120, R15 C17→U4.8≤120, R16 C22→U6.6≤120, R17 C20→U6.2≤120, R18 C23→U6.6≤120, R19 C25→U7.6≤120, R20 C24→U7.1≤120, R21 C29→U9.7≤120, R22 C28→U9.7≤120
- diff_pair: R23 CAN_H/CAN_L, R24 USB_DP/USB_DM
